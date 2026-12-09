"""Qualifica redes, SQLite, reinício e troca de equipamento no Compose de ensaio."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

RAIZ = Path(__file__).resolve().parents[2]
OUT = RAIZ / "docs/aceite/integracao"
API = os.getenv("TQ_TEST_API", "http://127.0.0.1:19300")
COMPOSE = ["docker", "compose", "-f", "Infrastructure/compose.yaml", "-f", "Tests/Integracao/substituto.yaml"]


def executar(args, ambiente=None):
    """Executa um subcomando e verifica o código de saída."""
    return subprocess.run(args, cwd=RAIZ, env=ambiente, text=True, encoding="utf-8",
                          errors="replace", capture_output=True, check=True, timeout=160).stdout.strip()


def http(rota, dados=None, chave=None):
    """Consulta a API ou envia uma única intenção identificada."""
    headers = {"Content-Type": "application/json"}
    if chave:
        headers.update({"X-Intencao": chave, "X-Origem": "operador"})
    corpo = None if dados is None else json.dumps(dados).encode()
    with urlopen(Request(API + rota, data=corpo, headers=headers), timeout=8) as resposta:
        raw = resposta.read()
        return json.loads(raw) if raw else None


def interno(servico, *args):
    """Executa um observador de bancada no contêiner indicado."""
    return executar([*COMPOSE, "exec", "-T", servico, *args])


def salvar(nome, resultado):
    """Escreve evidência somente depois de todas as asserções da fase."""
    OUT.mkdir(parents=True, exist_ok=True)
    resultado["utc"] = datetime.now(timezone.utc).isoformat()
    (OUT / nome).write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def isolamento():
    """Inspeciona os namespaces de rede, montagens, portas e acesso TCP efetivo."""
    servicos = {}
    for nome in ("campo", "backend", "streamlit", "scadabr"):
        cid = executar([*COMPOSE, "ps", "-q", nome])
        detalhe = json.loads(executar(["docker", "inspect", cid]))[0]
        servicos[nome] = {
            "imagem": detalhe["Image"], "prontidao": detalhe["State"]["Health"]["Status"],
            "redes": {r: d["IPAddress"] for r, d in detalhe["NetworkSettings"]["Networks"].items()},
            "montagens": [{"destino": m["Destination"], "gravavel": m["RW"]} for m in detalhe["Mounts"]],
            "portas": detalhe["NetworkSettings"]["Ports"],
        }
    campo, web, api = (set(servicos[n]["redes"]) for n in ("campo", "streamlit", "backend"))
    assert not campo & web and api == campo | web and web == set(servicos["scadabr"]["redes"])
    ip = next(iter(servicos["campo"]["redes"].values()))
    assert all(s["prontidao"] == "healthy" for s in servicos.values())
    assert all(not binding for binding in servicos["campo"]["portas"].values())
    for nome in ("streamlit", "scadabr"):
        assert not any(m["destino"] in ("/dados", "/origem/planta_nivel.db") for m in servicos[nome]["montagens"])
    # Um único destino conhecido e a porta da própria bancada. A prova por IP
    # complementa a ausência de resolução DNS do nome do equipamento nas IHMs.
    teste = "import socket,sys; s=socket.socket();s.settimeout(2);print(s.connect_ex((sys.argv[1],1502)))"
    stream = interno("streamlit", "python", "-c", teste, ip)
    scada = interno("scadabr", "bash", "-c",
        'timeout 2 bash -c "exec 3<>/dev/tcp/$1/1502" >/dev/null 2>&1; echo $?', "ensaio", ip)
    assert stream != "0" and scada != "0"
    autorizado = interno("backend", "python", "-c", teste, ip)
    assert autorizado == "0"
    salvar("isolamento.json", {"servicos": servicos, "tcp_backend_para_campo": autorizado,
        "tcp_streamlit_para_campo": stream, "tcp_scadabr_para_campo": scada})


def tabela():
    """Lê passivamente contagem e fronteiras de ID por SQL independente."""
    consulta = "import sqlite3,json; c=sqlite3.connect('file:/dados/planta_nivel.db?mode=ro',uri=True);print(json.dumps(c.execute('select count(*),min(id),max(id) from medicoes').fetchone()))"
    return json.loads(interno("backend", "python", "-c", consulta))


def dados():
    """Qualifica migração, reinício e substituição real por configuração."""
    oraculo = json.loads((RAIZ / "Tests/Contratos/Legado/linhas-v0.json").read_text(encoding="utf8"))
    antigas = oraculo["medicoes"]
    atuais = http("/planta/medicoes/historico?quantidade=5000")
    por_id = {linha["id"]: linha for linha in atuais}
    for antiga in antigas:
        for k, valor in antiga.items():
            if k != "hora_simulada":
                assert valor == por_id[antiga["id"]][k], (antiga["id"], k)
        assert "hora_simulada" not in por_id[antiga["id"]]
    linha = http("/planta/medicoes/atual?origem=operador")
    antes = tabela()
    executar([*COMPOSE, "restart", "backend"])
    for _ in range(60):
        try:
            if http("/saude")["estado"] == "pronto":
                break
        except OSError:
            pass
        time.sleep(0.5)
    apos = tabela()
    assert apos[0] >= antes[0]
    historico = http("/planta/medicoes/historico?quantidade=5000")
    assert next(m for m in historico if m["id"] == linha["id"]) == linha
    executar([*COMPOSE, "up", "-d", "alternativo"])
    env = dict(os.environ, TQ_HOST_EQUIPAMENTO="alternativo")
    try:
        executar([*COMPOSE, "up", "-d", "--no-deps", "--wait", "backend"], env)
        alt = http("/planta/medicoes/atual?origem=operador")
        assert (alt["vazao_entrada"], alt["vazao_saida"], alt["pressao_recalque"]) == (12,6,2.5)
        chave = str(uuid4())
        retorno = http("/planta/comandos/setpoint", {"valor": 66.4}, chave)
        assert retorno["confirmado"] == 66.4 and retorno["intencao"] == chave
        assert http("/planta/comandos/intencoes/" + chave)["resultado"] == "confirmado"
    finally:
        executar([*COMPOSE, "up", "-d", "--no-deps", "--wait", "backend"])
        executar([*COMPOSE, "stop", "alternativo"])
    recuperada = http("/planta/medicoes/atual?origem=operador")
    assert recuperada["id"] > alt["id"]
    fonte = hashlib.sha256((RAIZ / "api/planta_nivel.db").read_bytes()).hexdigest()
    assert fonte == "e9ac7fd2b5e27e882ff98c8174bd55265473541c8eee181dbaa54cfc92ca3fac"
    salvar("dados-e-reinicio.json", {"medicoes_legadas":len(antigas),"sha256_origem":fonte,
        "amostra_preservada":linha,"sqlite_antes":antes,"sqlite_apos":apos,
        "equipamento_alternativo":alt,"comando_alternativo":retorno,"equipamento_restaurado":recuperada})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fase", choices=("isolamento","dados"))
    args = parser.parse_args()
    if os.environ.get("COMPOSE_PROJECT_NAME") != "tq100-w003":
        sys.exit("Use a bancada isolada COMPOSE_PROJECT_NAME=tq100-w003.")
    (isolamento if args.fase == "isolamento" else dados)()

"""Qualifica redes, SQLite, reinício e troca de equipamento no Compose de ensaio."""

import argparse
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

RAIZ = Path(__file__).resolve().parents[3]
OUT = RAIZ / "dist/verificacao/aceite/integracao"
API = os.getenv("TQ_TEST_API", "http://127.0.0.1:19300")
COMPOSE = ["docker", "compose", "-f", "src/Docker/compose.yaml", "-f", "src/Tests/Integracao/substituto.yaml"]


def executar(args, ambiente=None):
    """Executa um subcomando e verifica o código de saída.

    Args:
        args: Comando e argumentos separados.
        ambiente: Ambiente opcional do processo filho.

    Returns:
        Saída textual do processo sem espaços externos.
    """
    return subprocess.run(args, cwd=RAIZ, env=ambiente, text=True, encoding="utf-8",
                          errors="replace", capture_output=True, check=True, timeout=160).stdout.strip()


def http(rota, dados=None, chave=None):
    """Consulta a API ou envia uma única intenção identificada.

    Args:
        rota: Caminho da operação REST.
        dados: Conteúdo serializável em JSON.
        chave: UUID da intenção ou None para gerar um identificador.

    Returns:
        Resposta JSON da API ou None para corpo vazio.
    """
    headers = {"Content-Type": "application/json"}
    if chave:
        headers.update({"X-Intencao": chave, "X-Origem": "operador"})
    corpo = None if dados is None else json.dumps(dados).encode()
    with urlopen(Request(API + rota, data=corpo, headers=headers), timeout=8) as resposta:
        raw = resposta.read()
        return json.loads(raw) if raw else None


def interno(servico, *args):
    """Executa um observador de bancada no contêiner indicado.

    Args:
        servico: Nome do serviço no projeto Compose isolado.
        *args: Argumentos posicionais recebidos pela operação.

    Returns:
        Saída do observador dentro do contêiner.
    """
    return executar([*COMPOSE, "exec", "-T", servico, *args])


def salvar(nome, resultado):
    """Escreve evidência somente depois de todas as asserções da fase.

    Args:
        nome: Nome da evidência sem extensão.
        resultado: Dados das verificações aprovadas.
    """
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
            "montagens": [{"tipo": m["Type"], "destino": m["Destination"], "gravavel": m["RW"]}
                          for m in detalhe["Mounts"]],
            "portas": detalhe["NetworkSettings"]["Ports"],
        }
    campo, web, api = (set(servicos[n]["redes"]) for n in ("campo", "streamlit", "backend"))
    scada_rede = set(servicos["scadabr"]["redes"])
    assert not campo & (web | scada_rede) and not web & scada_rede
    assert api == campo | web | scada_rede and len(api) == 3
    ip = next(iter(servicos["campo"]["redes"].values()))
    assert all(s["prontidao"] == "healthy" for s in servicos.values())
    assert all(not binding for binding in servicos["campo"]["portas"].values())
    assert {"tipo": "bind", "destino": "/Data", "gravavel": True} in servicos["backend"]["montagens"]
    for nome in ("streamlit", "scadabr", "campo"):
        assert not any(m["destino"] == "/Data" for m in servicos[nome]["montagens"])
    assert all(not any(m["destino"].startswith("/origem") for m in s["montagens"])
               for s in servicos.values())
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
    """Lê passivamente contagem e fronteiras de ID por SQL independente.

    Returns:
        Quantidade de registros e IDs mínimo e máximo.
    """
    consulta = "import sqlite3,json; c=sqlite3.connect('file:/Data/database.db?mode=ro',uri=True);print(json.dumps(c.execute('select count(*),min(id),max(id) from medicoes').fetchone()))"
    return json.loads(interno("backend", "python", "-c", consulta))


def dados():
    """Confere o SQLite local, a recriação do backend e a troca de equipamento."""
    arquivo = RAIZ / ".operacao" / os.environ["COMPOSE_PROJECT_NAME"] / "Data/database.db"
    assert arquivo.is_file(), "Inicie a bancada de teste pelo script start com seu projeto isolado."
    atuais = http("/planta/medicoes/historico?quantidade=5000")
    assert atuais and all("hora_simulada" not in linha for linha in atuais)
    linha = http("/planta/medicoes/atual?origem=operador")
    antes = tabela()
    # Ler pelo host com o escritor parado evita disputar bloqueios entre Windows e Linux.
    executar([*COMPOSE, "stop", "backend"])
    try:
        with closing(sqlite3.connect(arquivo.as_uri() + "?mode=ro", uri=True)) as banco:
            banco.row_factory = sqlite3.Row
            assert banco.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            local = banco.execute("SELECT * FROM medicoes WHERE id = ?", (linha["id"],)).fetchone()
            assert local and dict(local) == linha
    finally:
        executar([*COMPOSE, "up", "-d", "--no-deps", "--force-recreate", "--wait", "backend"])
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
    salvar("dados-e-reinicio.json", {"medicoes_antes":antes[0],"amostra_preservada":linha,
        "arquivo_externo": arquivo.relative_to(RAIZ).as_posix(), "integridade": "ok",
        "sqlite_antes":antes,"sqlite_apos":apos,"equipamento_alternativo":alt,
        "comando_alternativo":retorno,"equipamento_restaurado":recuperada})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fase", choices=("isolamento","dados"))
    args = parser.parse_args()
    if not os.environ.get("COMPOSE_PROJECT_NAME", "").startswith(("tq100-w003", "tq100-ensaio-", "tq100-aud")):
        sys.exit("Use um projeto de ensaio com prefixo tq100-ensaio-, tq100-aud ou tq100-w003.")
    (isolamento if args.fase == "isolamento" else dados)()

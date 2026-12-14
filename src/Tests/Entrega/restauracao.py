"""Confere a exportação, as aquisições e a persistência da instalação restaurada."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[3]
DB = """import json,sqlite3
with sqlite3.connect('file:/Data/database.db?mode=ro',uri=True) as db:
    db.row_factory=sqlite3.Row
    db.execute("BEGIN")
    snapshot={nome:[dict(r) for r in db.execute("select * from "+nome+" order by id")]
              for nome in ("medicoes","eventos")}
    print(json.dumps(snapshot))
"""


def _compose(*args):
    """Executa Docker Compose no projeto de ensaio selecionado explicitamente.

    Args:
        *args: Argumentos posicionais recebidos pela operação.

    Returns:
        Saída textual do comando Compose.
    """
    return subprocess.run(
        ["docker", "compose", "-f", str(RAIZ / "src/Docker/compose.yaml"), *args],
        cwd=RAIZ, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=150,
    ).stdout


def _ler(path):
    """Decodifica uma evidência JSON em UTF-8, inclusive com BOM.

    Args:
        path: Caminho do arquivo JSON de evidência.

    Returns:
        Conteúdo JSON decodificado.
    """
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _gravar(path, dados):
    """Grava uma evidência externa à árvore de fontes.

    Args:
        path: Caminho do arquivo JSON de evidência.
        dados: Conteúdo serializável em JSON.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _parametrizar(valor, api_publica):
    """Ajusta a URL e o período padrão das vistas à instalação de ensaio.

    Args:
        valor: Estrutura JSON lida de `Config/projeto.json`.
        api_publica: URL que o instalador grava nas vistas deste ambiente.

    Returns:
        Cópia da estrutura com os textos substituídos.
    """
    if isinstance(valor, dict):
        return {chave: _parametrizar(item, api_publica) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_parametrizar(item, api_publica) for item in valor]
    if isinstance(valor, str):
        return valor.replace("http://127.0.0.1:8000&periodo=5", api_publica + "&periodo=" + os.getenv("TQ_PERIODO_SCADA", "5"))
    return valor


def _exportacao(arquivo):
    """Confronta todos os atributos nativos depois da parametrização do instalador.

    A expectativa é derivada de `Config/projeto.json`, fonte única do ScadaBR.
    Defaults acrescentados pelo runtime são normalizados antes da comparação.

    Args:
        arquivo: Reexportação obtida da instalação restaurada.

    Returns:
        Contagens, período de aquisição, detectores, fundos e hashes da fonte e
        da reexportação.

    Raises:
        ValueError: O conteúdo efetivo diverge do projeto entregue.
    """
    origem = RAIZ / "src/Apps/IhmScadaBR/Config/projeto.json"
    api_publica = os.getenv("TQ_TEST_API", "http://127.0.0.1:8000").rstrip("/")
    esperado = _parametrizar(_ler(origem), api_publica)
    obtido = _ler(arquivo)
    periodo = int(os.getenv("TQ_PERIODO_SCADA", "5"))
    for fonte in esperado["dataSources"]:
        if fonte["type"] == "HTTP_RETRIEVER":
            fonte["updatePeriods"] = periodo
    for vista in esperado["graphicalViews"]:
        vista.setdefault("backgroundFilename", None)
        for componente in vista.get("viewComponents", []):
            if componente.get("type") == "SCRIPT":
                componente.setdefault("bkgdColorOverride", None)
                componente.setdefault("nameOverride", None)
    # O servidor pode devolver as coleções de topo em outra ordem após a importação.
    for grupo, objetos in esperado.items():
        por_xid = lambda valores: {item["xid"]: item for item in valores}
        if por_xid(objetos) != por_xid(obtido.get(grupo, [])) or len(objetos) != len(obtido[grupo]):
            raise ValueError(f"A reexportação difere no grupo {grupo}.")
    if esperado.keys() != obtido.keys():
        raise ValueError("Conjunto de grupos nativos divergente.")
    return {"sha256_origem": hashlib.sha256(origem.read_bytes()).hexdigest(),
            "sha256_reexportacao": hashlib.sha256(arquivo.read_bytes()).hexdigest(),
            "colecoes": {g: len(v) for g, v in obtido.items()}, "periodo_s": periodo,
            "detectores": [d["xid"] for p in obtido["dataPoints"] for d in p.get("eventDetectors", [])],
            "fundos": {v["xid"]: v.get("backgroundFilename") for v in obtido["graphicalViews"]}}


def _medir():
    """Correlaciona a história completa do volume novo, logs de acesso e leituras FC04.

    Returns:
        Contadores por origem e instantâneo transacional do SQLite.

    Raises:
        ValueError: As três observações independentes divergem depois das tentativas.
    """
    for _ in range(12):
        banco = json.loads(_compose("exec", "-T", "backend", "python", "-c", DB))
        logs = _compose("logs", "--no-color", "--no-log-prefix", "backend", "campo")
        origens = Counter(re.findall(r'GET /planta/medicoes/atual\?origem=(\w+) HTTP/1\.1" 200', logs))
        leituras = len(re.findall(r"tq100\.campo leitura=\d+", logs))
        total = len(banco["medicoes"])
        # Leitura passiva de confirmação de comando também usa FC04 e não cria linha.
        if total == sum(origens.values()) and leituras >= total:
            return {"aquisicoes": dict(origens), "leituras_modbus": leituras,
                    "novas_linhas": total}, banco
        time.sleep(0.25)
    raise ValueError(f"SQLite {total}, HTTP {origens}, leituras de campo {leituras}")


def _validar_persistencia(antes, depois, base_api):
    """Verifica cada amostra e evento anteriores ao reinício em SQL e REST.

    Args:
        antes: Fotografia do banco ao término da demonstração.
        depois: Fotografia do mesmo volume após o reinício.
        base_api: URL HTTP pública do backend restaurado.

    Returns:
        Quantidades persistentes e eventos confirmados de cada canal.

    Raises:
        ValueError: Uma linha mudou, desapareceu ou falta uma das origens.
    """
    rotas = {"medicoes": "/planta/medicoes/historico?quantidade=5000",
             "eventos": "/planta/eventos?quantidade=500"}
    resultados = {}
    for grupo, rota in rotas.items():
        with urlopen(base_api + rota, timeout=10) as resp:
            rest = {item["id"]: item for item in json.load(resp)}
        sql = {item["id"]: item for item in depois[grupo]}
        for esperado in antes[grupo]:
            chave = esperado["id"]
            if sql.get(chave) != esperado or rest.get(chave) != esperado:
                raise ValueError(f"Divergência em {grupo} ID {chave} após reinício.")
        resultados[grupo] = len(antes[grupo])
    confirmados = {origem: [e["id"] for e in antes["eventos"]
                           if e["origem"] == origem and e["resultado"] == "confirmado"]
                   for origem in ("streamlit", "scadabr")}
    if not all(confirmados.values()):
        raise ValueError("Falta um comando confirmado de uma das IHMs no SQLite.")
    return {"preservados_sql_e_rest": resultados, "confirmados_por_origem": confirmados}


def main():
    """Executa uma fase, conservando as provas do ensaio no diretório solicitado.

    Raises:
        ValueError: Entrada ou condição da bancada incompatível com o ensaio.
    """
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fase", choices=["inicio", "antes-reinicio", "depois-reinicio"])
    p.add_argument("--saida", type=Path, required=True)
    p.add_argument("--exportacao", type=Path, default=RAIZ / ".operacao/exportacoes/scadabr.json")
    args = p.parse_args()
    if not os.environ.get("COMPOSE_PROJECT_NAME") or not os.environ.get("TQ_TEST_API"):
        p.error("Informe COMPOSE_PROJECT_NAME e TQ_TEST_API da instalação de teste.")
    contagem, banco = _medir()
    recibo = {"utc": datetime.now(timezone.utc).isoformat(), "projeto": os.environ["COMPOSE_PROJECT_NAME"],
              "raiz": str(RAIZ), "contagem": contagem, "nativo": _exportacao(args.exportacao)}
    snapshot = args.saida / "sqlite-antes-reinicio.json"
    if args.fase == "antes-reinicio":
        if not all(contagem["aquisicoes"].get(origem, 0) for origem in ("streamlit", "scadabr")):
            raise ValueError("Falta aquisição de uma das IHMs.")
        _gravar(snapshot, banco)
    if args.fase == "depois-reinicio":
        recibo.update(_validar_persistencia(_ler(snapshot), banco, os.environ["TQ_TEST_API"]))
    _gravar(args.saida / (args.fase + ".json"), recibo)
    print(json.dumps(recibo, ensure_ascii=True))


if __name__ == "__main__":
    main()

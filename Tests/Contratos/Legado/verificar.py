"""Confere a cópia histórica do TQ-100 e ensaia sua recuperação em pasta temporária."""

import argparse
import hashlib
import json
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path


FIXTURES = Path(__file__).resolve().parent
EVIDENCIAS = FIXTURES.parents[2] / "docs/aceite/contratos/baseline"
BANCO = "api/planta_nivel.db"


def carregar(caminho):
    """Lê um documento JSON UTF-8 usado como referência de ensaio.

    Args:
        caminho: Arquivo de referência.

    Returns:
        Conteúdo decodificado.
    """
    return json.loads(caminho.read_text(encoding="utf-8"))


def conferir(origem, obtido, esperado):
    """Exige igualdade entre a observação e a referência.

    Args:
        origem: Identificação da verificação.
        obtido: Valor observado.
        esperado: Resultado de referência.

    Raises:
        ValueError: Há divergência nos artefatos ou nos dados.
    """
    if obtido != esperado:
        raise ValueError(f"Divergência em {origem}")


def verificar_banco(caminho, registros, metadados):
    """Compara estrutura, versão, posições do autoincremento e todas as células.

    Args:
        caminho: Banco legado restaurado, aberto apenas para leitura.
        registros: Linhas esperadas em ordem crescente de ID.
        metadados: Evidência do esquema e dos valores de controle.

    Raises:
        ValueError: O conteúdo diverge da evidência de origem.
        sqlite3.DatabaseError: O SQLite não consegue consultar o arquivo.
    """
    with closing(sqlite3.connect(caminho.as_uri() + "?mode=ro", uri=True)) as conexao:
        conexao.row_factory = sqlite3.Row
        conferir("integridade", [r[0] for r in conexao.execute("PRAGMA integrity_check")], ["ok"])
        conferir("versão", conexao.execute("PRAGMA user_version").fetchone()[0], metadados["user_version"])
        sequencias = conexao.execute("SELECT name, seq FROM sqlite_sequence ORDER BY name")
        conferir("autoincremento", list(map(dict, sequencias)), metadados["sqlite_sequence"])
        for tabela in ("medicoes", "eventos"):
            esquema = conexao.execute(f"PRAGMA table_info({tabela})")
            conferir(f"esquema de {tabela}", list(map(dict, esquema)), metadados["schema"][tabela])
            linhas = conexao.execute(f"SELECT * FROM {tabela} ORDER BY id")
            conferir(f"linhas de {tabela}", list(map(dict, linhas)), registros[tabela])


def verificar(acervo):
    """Confere o acervo e recupera o banco em um diretório vazio.

    Args:
        acervo: ZIP da captura anterior à refatoração.

    Raises:
        ValueError: Falhou uma comparação com as referências fixas.
    """
    inventario = carregar(EVIDENCIAS / "inventario.json")
    metadados = carregar(EVIDENCIAS / "sqlite-v0.json")
    registros = carregar(FIXTURES / "linhas-v0.json")
    esperados = {a["caminho"]: a for a in inventario["arquivos"] if a["acervo"]}
    conferir("hash do ZIP", hashlib.sha256(acervo.read_bytes()).hexdigest(), inventario["originais_zip_sha256"])

    with zipfile.ZipFile(acervo) as pacote, tempfile.TemporaryDirectory() as temporario:
        conferir("membros do arquivo", sorted(pacote.namelist()), sorted(esperados))
        for nome, arquivo in esperados.items():
            dados = pacote.read(nome)
            conferir(f"tamanho de {nome}", len(dados), arquivo["bytes"])
            conferir(f"hash de {nome}", hashlib.sha256(dados).hexdigest(), arquivo["sha256"])
        # O caminho de restauração é decidido aqui, sem extrair caminhos arbitrários do ZIP.
        restaurado = Path(temporario).resolve() / "planta_nivel_v0.db"
        restaurado.write_bytes(pacote.read(BANCO))
        conferir("cópia de trabalho", restaurado.read_bytes(), (FIXTURES / restaurado.name).read_bytes())
        verificar_banco(restaurado, registros, metadados)
    print(f"{len(esperados)} arquivos íntegros; banco restaurado; "
          f"{len(registros['medicoes'])} medições e {len(registros['eventos'])} eventos conferidos.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acervo", type=Path, default=EVIDENCIAS / "originais.zip")
    verificar(parser.parse_args().acervo)

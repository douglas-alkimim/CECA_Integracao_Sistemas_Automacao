"""Gera e verifica a distribuição acadêmica reprodutível do TQ-100."""

import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "dist"
NOME = "Integracao_Douglas"
ZIP = SAIDA / (NOME + ".zip")
MANIFESTO = SAIDA / "MANIFESTO.sha256"
SOMA = SAIDA / (ZIP.name + ".sha256")
PASTAS = ("Apps", "Infrastructure", "Tests", "docs", "Entrega", "api")
ARQUIVOS = (
    "0_instalar_bibliotecas.bat", "1_servidor_modbus.bat", "2_api_fastapi.bat",
    "3_ihm_streamlit.bat", "4_scadabr.bat", "README.md", "AGENTS.md",
    "CLAUDE.md", "trabalho.pdf", "Guia_Planta_de_Nivel.pdf",
)
IGNORADOS = {"__pycache__", ".pytest_cache", ".git", ".venv", ".wop", ".operacao",
             "node_modules", ".mypy_cache", ".ruff_cache"}


def _hash(conteudo: bytes) -> str:
    """Calcula o SHA-256 usado para conferir integrantes e o arquivo completo.

    Args:
        conteudo: Bytes do arquivo ou do ZIP a conferir.

    Returns:
        Resumo SHA-256 em hexadecimal minúsculo.
    """
    return hashlib.sha256(conteudo).hexdigest()


def _fontes() -> list[Path]:
    """Seleciona as entradas autorais e as evidências distribuídas.

    Returns:
        Caminhos relativos à raiz, ordenados pelo nome que receberão no ZIP.

    Raises:
        FileNotFoundError: Falta um arquivo de entrada obrigatório.
        ValueError: Existe um link ou material de sessão na árvore selecionada.
    """
    fontes = [Path(nome) for nome in ARQUIVOS]
    for esperado in [*fontes, *map(Path, PASTAS), Path("Entrega/scadabr.json")]:
        if not (RAIZ / esperado).exists():
            raise FileNotFoundError(esperado)
    for pasta in PASTAS:
        for entrada in (RAIZ / pasta).rglob("*"):
            relativo = entrada.relative_to(RAIZ)
            if IGNORADOS.intersection(relativo.parts) or entrada.suffix in {".pyc", ".pyo"}:
                continue
            if entrada.is_symlink() or entrada.name == ".env" or entrada.suffix in {".pem", ".key"}:
                raise ValueError(f"Entrada local fora da distribuição: {relativo}")
            if entrada.is_file():
                fontes.append(relativo)
    return sorted(fontes, key=Path.as_posix)


def gerar() -> None:
    """Empacota apenas a árvore selecionada e grava os dois manifestos SHA-256."""
    entradas = _fontes()
    SAIDA.mkdir(exist_ok=True)
    somas = []
    temporario = ZIP.with_suffix(".zip.tmp")
    with ZipFile(temporario, "w", compression=ZIP_DEFLATED) as pacote:
        for relativo in entradas:
            nome = NOME + "/" + relativo.as_posix()
            dados = (RAIZ / relativo).read_bytes()
            # Fixar metadados permite reproduzir os bytes a partir da mesma árvore.
            item = ZipInfo(nome, date_time=(2026, 12, 7, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            pacote.writestr(item, dados, compress_type=ZIP_DEFLATED, compresslevel=9)
            somas.append(f"{_hash(dados)}  {nome}")
    temporario.replace(ZIP)
    MANIFESTO.write_text("\n".join(somas) + "\n", encoding="utf-8", newline="\n")
    SOMA.write_text(f"{_hash(ZIP.read_bytes())}  {ZIP.name}\n", encoding="ascii", newline="\n")


def verificar() -> int:
    """Compara estrutura, CRC e SHA do ZIP e de todos os arquivos ao manifesto.

    Returns:
        Quantidade de arquivos verificados.

    Raises:
        ValueError: O conteúdo, a raiz, a ordem ou um hash divergem da distribuição.
    """
    if SOMA.read_text(encoding="ascii").strip() != f"{_hash(ZIP.read_bytes())}  {ZIP.name}":
        raise ValueError("O hash do ZIP diverge do recibo.")
    with ZipFile(ZIP) as pacote:
        nomes = pacote.namelist()
        if pacote.testzip() or nomes != sorted(set(nomes)):
            raise ValueError("O ZIP contém erros, duplicatas ou ordem divergente.")
        if any(not n.startswith(NOME + "/") or ".." in n.split("/") or "\\" in n for n in nomes):
            raise ValueError("A estrutura do ZIP não usa uma única raiz válida.")
        obtido = [f"{_hash(pacote.read(n))}  {n}" for n in nomes]
    if obtido != MANIFESTO.read_text(encoding="utf-8").splitlines():
        raise ValueError("Um integrante difere do manifesto.")
    return len(nomes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true", help="Verificar o pacote já gerado.")
    if not parser.parse_args().verificar:
        gerar()
    print(f"{verificar()} arquivos verificados em {ZIP}.")

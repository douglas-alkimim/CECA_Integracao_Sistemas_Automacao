"""Audita inventários, docstrings Google e instruções de entrada do TQ-100."""
import argparse
import ast
import json
import os
import re
from pathlib import Path


IGNORAR = {".git", ".wop", ".opencode", ".venv", ".operacao", "dist", "__pycache__", ".mypy_cache",
           ".ruff_cache", ".pytest_cache", "node_modules"}
RAIZ = Path(__file__).resolve().parents[3]


def blocos(funcao):
    """Percorre instruções de uma função sem atribuir-lhe o retorno de funções aninhadas.

    Args:
        funcao: Nó da função Python a analisar.

    Yields:
        Instruções que pertencem diretamente à função.
    """
    def percorrer(no):
        """Percorre instruções sem entrar em novas funções ou classes.

        Args:
            no: Nó da árvore sintática em análise.

        Yields:
            Nó atual e seus descendentes no escopo.
        """
        yield no
        for filho in ast.iter_child_nodes(no):
            if not isinstance(filho, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                yield from percorrer(filho)
    for item in funcao.body:
        if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield from percorrer(item)


def parametros(funcao):
    """Retorna os nomes dos parâmetros públicos de uma assinatura.

    Args:
        funcao: Nó da função Python a analisar.

    Returns:
        Nomes que precisam aparecer na seção Args da docstring.
    """
    args = funcao.args
    nomes = [a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]]
    if args.vararg:
        nomes.append("*" + args.vararg.arg)
    if args.kwarg:
        nomes.append("**" + args.kwarg.arg)
    return [nome for nome in nomes if nome not in {"cls", "self"}]


def resultados(funcao):
    """Identifica fluxo gerador e retorno de valor, inclusive em interfaces abstratas.

    Args:
        funcao: Nó da função Python a analisar.

    Returns:
        Nome da seção exigida ou None para funções sem resultado.
    """
    nos = list(blocos(funcao))
    gera = any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in nos)
    devolve = any(isinstance(n, ast.Return) and n.value is not None and ast.unparse(n.value) != "None" for n in nos)
    if funcao.returns and ast.unparse(funcao.returns) != "None":
        devolve = True
    return ("Yields:" if gera else "Returns:") if gera or devolve else None


def erros_explicitos(funcao):
    """Encontra exceções nomeadas que podem escapar de blocos try/except locais.

    Args:
        funcao: Nó da função Python a analisar.

    Returns:
        Conjunto de nomes das exceções não capturadas.
    """
    erros = set()
    def visitar(no, capturados):
        """Acumula as exceções que escapam dos blocos examinados.

        Args:
            no: Nó da árvore sintática em análise.
            capturados: Exceções já tratadas pelo bloco envolvente.
        """
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            return
        if isinstance(no, ast.Try):
            trata = set()
            for h in no.handlers:
                if h.type is None:
                    trata.add("Exception")
                else:
                    tipos = h.type.elts if isinstance(h.type, ast.Tuple) else [h.type]
                    trata.update(ast.unparse(t).split(".")[-1] for t in tipos)
                for sub in h.body:
                    visitar(sub, capturados)
            for sub in no.body:
                visitar(sub, capturados | trata)
            for sub in [*no.orelse, *no.finalbody]:
                visitar(sub, capturados)
            return
        if isinstance(no, ast.Raise) and no.exc:
            expressao = no.exc.func if isinstance(no.exc, ast.Call) else no.exc
            tipo = ast.unparse(expressao).split(".")[-1]
            if tipo[0].isupper() and tipo not in capturados and "Exception" not in capturados:
                erros.add(tipo)
        for sub in ast.iter_child_nodes(no):
            visitar(sub, capturados)
    for no in funcao.body:
        visitar(no, set())
    return erros


def inventario(raiz):
    """Compara filhos imediatos da árvore distribuída com os nomes documentados.

    Args:
        raiz: Diretório raiz da cópia do projeto.

    Returns:
        Quantidade de pastas, entradas e lista de divergências.
    """
    pastas = arquivos = 0
    falhas = []
    for atual, destinos, nomes in os.walk(raiz):
        pasta = Path(atual)
        # O README é versionado. O SQLite e seus diários são gerados em operação.
        if pasta == raiz / "src/Data":
            nomes = [n for n in nomes if n != "database.db" and not n.startswith("database.db-")]
        destinos[:] = sorted(d for d in destinos if d not in IGNORAR)
        filhos = sorted([*destinos, *(n for n in nomes if Path(n).suffix not in {".pyc", ".pyo"} and n != "README.md")])
        relativo = pasta.relative_to(raiz)
        pastas += 1
        documentos = pasta / "README.md"
        if not documentos.is_file():
            falhas.append(f"{relativo}: falta README.md")
            continue
        arquivo = documentos.read_text(encoding="utf-8-sig")
        for nome in filhos:
            arquivos += 1
            # Fronteiras lexicais evitam que o nome de um arquivo valide outro, como
            # referencia.png e referencia.png.sha256; a pasta api/ pode aparecer como URL.
            if not re.search(r"(?<![\w.\-])" + re.escape(nome) + r"(?![\w.\-])", arquivo):
                falhas.append(f"{relativo}: falta no README.md: {nome}")
    return pastas, arquivos, falhas


def auditar(raiz):
    """Avalia os inventários e os fontes Python autorais na árvore informada.

    Args:
        raiz: Diretório raiz da cópia do projeto.

    Returns:
        Contagens e divergências do inventário e da documentação Python.
    """
    pastas, entradas, falhas = inventario(raiz)
    definicoes = modulos = 0
    for pasta in ("src/Apps", "src/Scripts", "src/Tests"):
        for arquivo in sorted((raiz / pasta).rglob("*.py")):
            if IGNORAR.intersection(arquivo.relative_to(raiz).parts):
                continue
            arvore = ast.parse(arquivo.read_text(encoding="utf-8-sig"), filename=str(arquivo))
            modulos += 1
            if not ast.get_docstring(arvore):
                falhas.append(f"{arquivo.relative_to(raiz)}: módulo sem introdução")
            for no in ast.walk(arvore):
                if not isinstance(no, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                definicoes += 1
                onde = f"{arquivo.relative_to(raiz)}:{no.lineno} {no.name}"
                doc = ast.get_docstring(no) or ""
                if not doc:
                    falhas.append(f"{onde}: sem docstring")
                if isinstance(no, ast.ClassDef):
                    continue
                for nome in parametros(no):
                    if not re.search(r"(?m)^\s*" + re.escape(nome) + r"\s*(?:\([^\n]*\))?\s*:\s*\S", doc) or "Args:" not in doc:
                        falhas.append(f"{onde}: falta Args para {nome}")
                secao = resultados(no)
                if secao and secao not in doc:
                    falhas.append(f"{onde}: falta {secao}")
                for tipo in erros_explicitos(no):
                    if "Raises:" not in doc or not re.search(r"(?m)^\s*" + tipo + r"\s*:\s*\S", doc):
                        falhas.append(f"{onde}: falta Raises para {tipo}")
    if not (raiz / "AGENTS.md").is_file() or not (raiz / "CLAUDE.md").is_file() or (
            (raiz / "CLAUDE.md").read_text(encoding="utf-8-sig").strip() != "[AGENTS.md](AGENTS.md)"):
        falhas.append("Raiz: instruções de agente ausentes ou apontamento CLAUDE incorreto")
    return {"pastas": pastas, "filhos_inventariados": entradas, "modulos_python": modulos,
            "definicoes_python": definicoes, "divergencias": falhas}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ)
    resultado = auditar(parser.parse_args().raiz.resolve())
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    raise SystemExit(bool(resultado["divergencias"]))

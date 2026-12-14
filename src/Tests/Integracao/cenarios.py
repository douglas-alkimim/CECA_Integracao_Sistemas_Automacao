"""Aplica condições privadas de campo ao roteiro integrado de tarefas de operador."""

import argparse
import os
import time
from pathlib import Path

from dados import COMPOSE, executar

ETAPAS = {
    "01-alto": "alto-estavel",
    "02-baixo": "baixo-estavel",
    "03-pressao": "pressao-persistente",
    "03b-retida": "retida",
    "04-falha": None,
    "04b-api": None,
    "05-retorno": "normal",
}


def aplicar(controle: Path) -> None:
    """Espera as telas antes de cada perturbação e repõe o serviço no fim.

    Args:
        controle: Diretório novo compartilhado com o processo operador.py.

    Raises:
        TimeoutError: O cliente de teste não solicitou a etapa no prazo.
        ValueError: Entrada ou condição da bancada incompatível com o ensaio.
    """
    controle.mkdir(parents=True, exist_ok=True)
    if any(controle.glob("*.ok")):
        raise ValueError("Escolha um diretório novo para a sincronização.")
    try:
        for chave, perfil in ETAPAS.items():
            pedido = controle / (chave + ".pronto")
            limite = time.monotonic() + 300
            while not pedido.is_file():
                if time.monotonic() >= limite:
                    raise TimeoutError(chave)
                time.sleep(0.4)
            if chave in ("04-falha", "04b-api"):
                executar([*COMPOSE, "stop", "campo" if chave == "04-falha" else "backend"])
            else:
                env = dict(os.environ, TQ_CENARIO=perfil)
                executar([*COMPOSE, "up", "-d", "--no-deps", "--wait", "campo"], env)
                if chave == "05-retorno":
                    executar([*COMPOSE, "up", "-d", "--no-deps", "--wait", "backend"])
            (controle / (chave + ".ok")).write_text("aplicado\n", encoding="utf-8")
            print(chave, "aplicado", flush=True)
    finally:
        executar([*COMPOSE, "up", "-d", "--no-deps", "--wait", "campo", "backend"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controle", type=Path)
    if not os.environ.get("COMPOSE_PROJECT_NAME", "").startswith(("tq100-w003", "tq100-ensaio-", "tq100-aud")):
        parser.error("Use um projeto de ensaio com prefixo tq100-ensaio-, tq100-aud ou tq100-w003.")
    aplicar(parser.parse_args().controle)

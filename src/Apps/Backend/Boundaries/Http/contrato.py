"""Definições do contrato REST compartilhadas pelos adaptadores HTTP."""

import json
import re
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, Header


CONTRATO = json.loads((Path(__file__).resolve().parents[2] / "Contracts/openapi.json").read_text(encoding="utf-8"))
FORM = CONTRATO["paths"]["/planta/comandos/scadabr"]["post"]["requestBody"]["content"]["application/x-www-form-urlencoded"]
PADRAO_FORM = re.compile(FORM["schema"]["properties"]["intencao"]["oneOf"][0]["pattern"])
Origem = Literal["streamlit", "scadabr", "operador"]


def cabecalhos(x_intencao: Annotated[UUID, Header()], x_origem: Annotated[Literal["streamlit", "operador"], Header()] = "operador"):
    """Normaliza UUID e origem dos comandos JSON.

    Args:
        x_intencao: UUID enviado no cabeçalho X-Intencao.
        x_origem: Canal declarado no cabeçalho X-Origem.

    Returns:
        Par com o UUID normalizado e a origem operacional.
    """
    return str(x_intencao), x_origem


Identidade = Annotated[tuple, Depends(cabecalhos)]

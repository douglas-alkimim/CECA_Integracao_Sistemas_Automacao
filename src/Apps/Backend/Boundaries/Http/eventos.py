"""Consulta da auditoria e do resultado das intenções de comando."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response
from fastapi.responses import JSONResponse

from Boundaries.Http.contrato import Origem
from Boundaries.Http.erros import falha
from Composition.Composition_Supervision import Composition_Supervision


router = APIRouter(prefix="/planta", tags=["Eventos"])


@router.get("/eventos")
def eventos(quantidade: Annotated[int, Query(ge=1, le=500)] = 15):
    """Entrega a auditoria em ordem decrescente de ID.

    Args:
        quantidade: Número solicitado de registros ou amostras.

    Returns:
        Eventos de auditoria em ordem decrescente de ID.
    """
    return Composition_Supervision().consultar.eventos(quantidade)


@router.get("/comandos/ultimo")
def ultimo_evento(origem: Origem):
    """Localiza a última intenção do canal informado.

    Args:
        origem: Canal de operação usado pela IHM.

    Returns:
        Último evento associado ao canal, ou indicação de ausência.
    """
    evento = Composition_Supervision().consultar.ultimo_evento(origem)
    return evento if evento else Response(status_code=204)


@router.get("/comandos/intencoes/{intencao}")
def evento(intencao: UUID):
    """Consulta o estado durável de uma solicitação sem atuar novamente.

    Args:
        intencao: Identificação da intenção de comando.

    Returns:
        Evento associado ao UUID, ou indicação de que a chave é desconhecida.
    """
    resposta = Composition_Supervision().comandar.reconciliar(str(intencao))
    if resposta:
        return resposta
    return JSONResponse(falha("desconhecida", "Intenção desconhecida."), status_code=404)

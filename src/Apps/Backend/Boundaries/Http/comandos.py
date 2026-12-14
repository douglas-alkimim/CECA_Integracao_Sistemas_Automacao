"""Comandos JSON e execução das intenções recebidas pelos dois canais."""

from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat

from Boundaries.Http.contrato import Identidade
from Boundaries.Http.erros import falha
from Composition.Composition_Supervision import Composition_Supervision
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent
from Exceptions.Exception_IntentConflict import Exception_IntentConflict
from Exceptions.Exception_StorageFailure import Exception_StorageFailure


router = APIRouter(prefix="/planta/comandos", tags=["Comandos"])


class CorpoComando(BaseModel):
    """Rejeita campos não declarados em qualquer comando."""
    model_config = ConfigDict(extra="forbid")


class Rearme(CorpoComando):
    """O pulso de rearme admite apenas um corpo vazio."""


class Modo(CorpoComando):
    """Modo industrial desejado."""
    automatico: StrictBool


class Equipamento(CorpoComando):
    """Atuador selecionado e estado pedido."""
    equipamento: Literal["bomba_1", "bomba_2", "valvula_saida"]
    ligar: StrictBool


class Setpoint(CorpoComando):
    """Referência percentual em décimos."""
    valor: Annotated[StrictFloat, Field(ge=20, le=90, multiple_of=0.1)]


def executar_pedido(pedido):
    """Traduz um resultado industrial para um par de status e corpo HTTP.

    Args:
        pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

    Returns:
        Par com o status HTTP e o corpo de resultado dessa intenção.
    """
    try:
        evento = Composition_Supervision().comandar.executar(pedido)
    except Exception_IntentConflict as erro:
        return 409, falha("conflito", str(erro), pedido.chave)
    except Exception_StorageFailure as erro:
        return 503, falha("indisponivel", str(erro), pedido.chave)
    if evento.resultado == "recusado":
        return 409, falha("conflito", evento.descricao, pedido.chave)
    if evento.resultado == "indisponivel":
        return 503, falha("indisponivel", evento.descricao, pedido.chave)
    return (200 if evento.resultado == "confirmado" else 202), asdict(evento)


def atuar(identidade, alvo, valor):
    """Adaptador compartilhado para uma atuação JSON.

    Args:
        identidade: Par formado pelo UUID e pelo canal de origem.
        alvo: Chave operacional do equipamento ou referência solicitada.
        valor: Valor solicitado para a operação.

    Returns:
        Resposta HTTP com confirmação, incerteza, recusa ou indisponibilidade.
    """
    status, corpo = executar_pedido(DTO_Intent(*identidade, alvo, valor))
    return JSONResponse(corpo, status_code=status)


@router.post("/modo")
def modo(corpo: Modo, identidade: Identidade):
    """Solicita a transferência para o modo de operação informado.

    Args:
        corpo: Dados do pedido já validados para esta operação.
        identidade: Par formado pelo UUID e pelo canal de origem.

    Returns:
        Resultado HTTP do pedido de mudança de modo.
    """
    return atuar(identidade, "modo_automatico", int(corpo.automatico))


@router.post("/equipamento")
def equipamento(corpo: Equipamento, identidade: Identidade):
    """Solicita atuação manual com confirmação pelo estado efetivo.

    Args:
        corpo: Dados do pedido já validados para esta operação.
        identidade: Par formado pelo UUID e pelo canal de origem.

    Returns:
        Resultado HTTP da atuação sobre o equipamento selecionado.
    """
    return atuar(identidade, corpo.equipamento, int(corpo.ligar))


@router.post("/setpoint")
def setpoint(corpo: Setpoint, identidade: Identidade):
    """Solicita uma nova referência de nível.

    Args:
        corpo: Dados do pedido já validados para esta operação.
        identidade: Par formado pelo UUID e pelo canal de origem.

    Returns:
        Resultado HTTP da alteração da referência de nível.
    """
    return atuar(identidade, "setpoint_nivel", round(corpo.valor, 1))


@router.post("/rearme")
def rearme(identidade: Identidade, corpo: Rearme | None = None):
    """Solicita o pulso de rearme da proteção de pressão.

    Args:
        identidade: Par formado pelo UUID e pelo canal de origem.
        corpo: Dados do pedido já validados para esta operação.

    Returns:
        Resultado HTTP da solicitação de rearme e sua confirmação.
    """
    return atuar(identidade, "rearme", 1)

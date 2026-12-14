"""Aquisição de campo, última medição e histórico da planta."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from Boundaries.Http.contrato import Origem
from Composition.Composition_Supervision import Composition_Supervision


router = APIRouter(prefix="/planta/medicoes", tags=["Medições"])


@router.get("/atual")
def adquirir(origem: Origem = "operador"):
    """Obtém uma fotografia, persiste a linha e a entrega com data e hora reais.

    Args:
        origem: Canal de operação usado pela IHM.

    Returns:
        Medição persistida, com identificador, data e hora.

    Raises:
        Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
    """
    return Composition_Supervision().adquirir.executar(origem)


@router.get("/ultima")
def ultima(origem: Origem | None = None):
    """Obtém a aquisição mais recente sem solicitar nova leitura.

    Args:
        origem: Estação consultada ou histórico global quando omitida.

    Returns:
        Última medição persistida, ou indicação de ausência de amostra.
    """
    supervisao = Composition_Supervision()
    medicao = supervisao.adquirir.ultima(origem) if origem else supervisao.consultar.ultima()
    return medicao if medicao else Response(status_code=204)


@router.get("/historico")
def historico(quantidade: Annotated[int, Query(ge=1, le=5000)] = 120):
    """Entrega as últimas aquisições ordenadas por ID crescente.

    Args:
        quantidade: Número solicitado de registros ou amostras.

    Returns:
        Últimas medições ordenadas por aquisição, da mais antiga à recente.
    """
    return Composition_Supervision().consultar.medicoes(quantidade)

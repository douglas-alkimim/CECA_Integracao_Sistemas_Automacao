"""Prontidão, catálogo de variáveis e ciclo de vida da supervisão."""

from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from Composition.Composition_Supervision import Composition_Supervision


router = APIRouter(tags=["Sistema"])


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Verifica o SQLite na inicialização e encerra a supervisão ao sair.

    Args:
        app: Instância FastAPI cujo ciclo de vida está iniciando.

    Yields:
        Controle para o servidor HTTP após preparar o banco da aplicação.
    """
    consulta = Composition_Supervision().consultar
    try:
        consulta.iniciar()
        yield
    finally:
        consulta.encerrar()


@router.get("/saude")
def saude():
    """Sondagem passiva de prontidão da supervisão.

    Returns:
        Objeto de prontidão da supervisão após verificar o armazenamento.
    """
    return Composition_Supervision().consultar.saude()


@router.get("/planta/variaveis")
def variaveis():
    """Devolve o catálogo de tags operacionais.

    Returns:
        Catálogo de dados com tags, unidades, limites e tipos.
    """
    return Composition_Supervision().consultar.variaveis()

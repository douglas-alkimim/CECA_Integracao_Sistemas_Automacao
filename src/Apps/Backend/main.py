"""Entrada da API de supervisão do TQ-100, executada pelo Uvicorn."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from Boundaries.Http import comandos, eventos, medicoes, scadabr, sistema
from Boundaries.Http.contrato import CONTRATO
from Boundaries.Http.erros import registrar_excecoes


async def cache(request, proximo):
    """Impede que aquisições e feedback sejam reutilizados pelo cache de transporte.

    Args:
        request: Requisição HTTP recebida pelo FastAPI.
        proximo: Próximo componente da cadeia de atendimento ASGI.

    Returns:
        Resposta do atendimento com a instrução de cache no-store.
    """
    resposta = await proximo(request)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


def configurar_middleware(app: FastAPI) -> None:
    """Configura as origens do navegador e impede o reaproveitamento das leituras.

    Args:
        app: Instância FastAPI que atenderá as estações de operação.
    """
    origens = [item.strip() for item in os.getenv("TQ_CORS_ORIGINS", "").split(",") if item.strip()]
    if origens:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origens,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type", "X-Origem", "X-Intencao"],
        )
    app.middleware("http")(cache)


def criar_app() -> FastAPI:
    """Monta os componentes HTTP sem iniciar o servidor ou acessar o equipamento.

    Returns:
        Aplicação com as rotas e o contrato público da supervisão.
    """
    info = CONTRATO["info"]
    app = FastAPI(title=info["title"], version=info["version"], lifespan=sistema.ciclo_de_vida)
    # Os exemplos e os formatos do publicador fazem parte do contrato publicado.
    app.openapi = lambda: CONTRATO
    configurar_middleware(app)
    registrar_excecoes(app)

    app.include_router(sistema.router)
    app.include_router(medicoes.router)
    app.include_router(eventos.router)
    app.include_router(comandos.router)
    app.include_router(scadabr.router)
    return app


app = criar_app()

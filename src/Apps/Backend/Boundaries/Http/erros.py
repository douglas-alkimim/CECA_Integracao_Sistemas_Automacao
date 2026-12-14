"""Tradução de falhas do domínio e de parâmetros em respostas da API."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from Exceptions.Exception_FieldFailure import Exception_FieldFailure
from Exceptions.Exception_StorageFailure import Exception_StorageFailure


def falha(codigo, descricao, chave=None):
    """Monta o corpo operacional padronizado de erro.

    Args:
        codigo: Identificador de falha enviado ao consumidor.
        descricao: Explicação operacional da falha.
        chave: UUID da intenção a localizar ou correlacionar.

    Returns:
        Objeto JSON com código, descrição e intenção relacionada.
    """
    return {"codigo": codigo, "descricao": descricao, "intencao": chave}


async def validacao(request, erro):
    """Aponta o campo de entrada que não atende ao contrato.

    Args:
        request: Requisição HTTP recebida pelo FastAPI.
        erro: Exceção gerada durante o atendimento.

    Returns:
        Resposta 422 com a localização da entrada inválida.
    """
    primeiro = erro.errors()[0]
    local = ".".join(str(parte) for parte in primeiro["loc"])
    return JSONResponse(falha("invalido", f"Entrada inválida em {local}."), status_code=422)


async def indisponivel(request, erro):
    """Preserva o diagnóstico operacional sem divulgar detalhes do driver.

    Args:
        request: Requisição HTTP recebida pelo FastAPI.
        erro: Exceção gerada durante o atendimento.

    Returns:
        Resposta 503 com o diagnóstico operacional da indisponibilidade.
    """
    return JSONResponse(falha("indisponivel", str(erro)), status_code=503)


def registrar_excecoes(app: FastAPI) -> None:
    """Associa as falhas conhecidas aos tratadores da supervisão.

    Args:
        app: Aplicação que receberá os tratadores HTTP.
    """
    app.add_exception_handler(RequestValidationError, validacao)
    app.add_exception_handler(Exception_StorageFailure, indisponivel)
    app.add_exception_handler(Exception_FieldFailure, indisponivel)

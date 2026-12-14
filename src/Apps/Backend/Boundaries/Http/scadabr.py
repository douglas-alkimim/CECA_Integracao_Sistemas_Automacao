"""Recepção de intenções em formulário pelo HTTP Sender do ScadaBR."""

from urllib.parse import parse_qsl
from uuid import UUID

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from Boundaries.Http.comandos import executar_pedido
from Boundaries.Http.contrato import PADRAO_FORM
from Boundaries.Http.erros import falha
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent


router = APIRouter(prefix="/planta/comandos", tags=["ScadaBR"])


def processar_lote(pedidos):
    """Executa o lote previamente validado e mantém a ordem do publicador.

    Args:
        pedidos: Intenções validadas na ordem em que chegaram no formulário.

    Returns:
        Resposta de uma intenção ou lista ordenada de status e corpos para o lote.
    """
    resultados = [executar_pedido(pedido) for pedido in pedidos]
    if len(resultados) == 1:
        status, corpo = resultados[0]
        return JSONResponse(corpo, status_code=status)
    return JSONResponse([{"status": status, "corpo": corpo} for status, corpo in resultados], status_code=207)


@router.post("/scadabr")
async def scadabr(request: Request):
    """Decodifica todos os pares antes de permitir qualquer escrita de campo.

    Args:
        request: Requisição HTTP recebida pelo FastAPI.

    Returns:
        Resposta HTTP do formulário, com resultado por intenção em lotes.
    """
    if request.headers.get("content-type", "").split(";")[0].lower() != "application/x-www-form-urlencoded":
        return JSONResponse(falha("invalido", "Esperado formulário do publicador."), status_code=422)
    try:
        corpo = (await request.body()).decode("ascii")
        pares = parse_qsl(corpo, keep_blank_values=True, strict_parsing=True, errors="strict")
        if not pares:
            raise ValueError
        pedidos = []
        for nome, valor in pares:
            if nome != "intencao":
                raise ValueError
            if valor == "":
                continue
            if not PADRAO_FORM.fullmatch(valor):
                raise ValueError
            chave, alvo, numero = valor.split("|")
            pedidos.append(DTO_Intent(str(UUID(chave)), "scadabr", alvo, float(numero)))
    except (ValueError, UnicodeError):
        return JSONResponse(falha("invalido", "Campo intencao fora do formato, alvo ou faixa."), status_code=422)
    if not pedidos:
        return Response(status_code=204)
    return await run_in_threadpool(processar_lote, pedidos)

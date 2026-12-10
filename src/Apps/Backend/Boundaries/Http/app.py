"""Adaptação entre as operações do FastAPI e os casos públicos de Supervision."""
import json
import os
import re
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import parse_qsl
from uuid import UUID

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat
from starlette.concurrency import run_in_threadpool

from Composition.Composition_Supervision import Composition_Supervision
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent
from Exceptions.Exception_IntentConflict import Exception_IntentConflict
from Exceptions.Exception_StorageFailure import Exception_StorageFailure
from Exceptions.Exception_FieldFailure import Exception_FieldFailure


CONTRATO = json.loads((Path(__file__).resolve().parents[2] / "Contracts/openapi.json").read_text(encoding="utf-8"))
FORM = CONTRATO["paths"]["/planta/comandos/scadabr"]["post"]["requestBody"]["content"]["application/x-www-form-urlencoded"]
PADRAO_FORM = re.compile(FORM["schema"]["properties"]["intencao"]["oneOf"][0]["pattern"])
Origem = Literal["streamlit", "scadabr", "operador"]


class Rearme(BaseModel):
    """Corpo vazio de rearme. Campos adicionais são rejeitados."""
    model_config = ConfigDict(extra="forbid")


class Modo(Rearme):
    """Modo industrial desejado."""
    automatico: StrictBool


class Equipamento(Rearme):
    """Atuador selecionado e estado pedido."""
    equipamento: Literal["bomba_1", "bomba_2", "valvula_saida"]
    ligar: StrictBool


class Setpoint(Rearme):
    """Referência percentual em décimos."""
    valor: Annotated[StrictFloat, Field(ge=20, le=90, multiple_of=0.1)]


def cabecalhos(x_intencao: Annotated[UUID, Header()], x_origem: Annotated[Literal["streamlit", "operador"], Header()] = "operador"):
    """Normaliza UUID e origem dos comandos JSON.

    Args:
        x_intencao: UUID enviado no cabeçalho X-DTO_Intent.
        x_origem: Canal declarado no cabeçalho X-Origem.

    Returns:
        Par com o UUID normalizado e a origem operacional.
    """
    return str(x_intencao), x_origem


Identidade = Annotated[tuple, Depends(cabecalhos)]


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


@asynccontextmanager
async def ciclo(app):
    """Prepara o banco antes de aceitar requisições e libera seu pool ao encerrar.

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


app = FastAPI(title=CONTRATO["info"]["title"], version=CONTRATO["info"]["version"], lifespan=ciclo)
app.openapi = lambda: CONTRATO
origens = [valor.strip() for valor in os.getenv("TQ_CORS_ORIGINS", "").split(",") if valor.strip()]
if origens:
    app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type", "X-Origem", "X-DTO_Intent"])


@app.middleware("http")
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


@app.exception_handler(RequestValidationError)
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


@app.exception_handler(Exception_StorageFailure)
@app.exception_handler(Exception_FieldFailure)
async def indisponivel(request, erro):
    """Preserva o diagnóstico operacional sem divulgar detalhes do driver.

    Args:
        request: Requisição HTTP recebida pelo FastAPI.
        erro: Exceção gerada durante o atendimento.

    Returns:
        Resposta 503 com o diagnóstico operacional da indisponibilidade.
    """
    return JSONResponse(falha("indisponivel", str(erro)), status_code=503)


@app.get("/saude")
def saude():
    """Sondagem passiva de prontidão da supervisão.

    Returns:
        Objeto de prontidão da supervisão após verificar o armazenamento.
    """
    return Composition_Supervision().consultar.saude()


@app.get("/planta/variaveis")
def variaveis():
    """Devolve o catálogo de tags operacionais.

    Returns:
        Catálogo de dados com tags, unidades, limites e tipos.
    """
    return Composition_Supervision().consultar.variaveis()


@app.get("/planta/medicoes/atual")
def adquirir(origem: Origem = "operador"):
    """Obtém uma fotografia, persiste a linha e a entrega com data e hora reais.

    Args:
        origem: Canal de operação usado pela IHM.

    Returns:
        DTO_FieldImage industrial válida da aquisição solicitada.

    Raises:
        Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
    """
    return Composition_Supervision().adquirir.executar()


@app.get("/planta/medicoes/ultima")
def ultima():
    """Obtém a aquisição mais recente sem solicitar nova leitura.

    Returns:
        Última medição persistida, ou indicação de ausência de amostra.
    """
    medicao = Composition_Supervision().consultar.ultima()
    return medicao if medicao else Response(status_code=204)


@app.get("/planta/medicoes/historico")
def historico(quantidade: Annotated[int, Query(ge=1, le=5000)] = 120):
    """Entrega as últimas aquisições ordenadas por ID crescente.

    Args:
        quantidade: Número solicitado de registros ou amostras.

    Returns:
        Últimas medições ordenadas por aquisição, da mais antiga à recente.
    """
    return Composition_Supervision().consultar.medicoes(quantidade)


@app.get("/planta/eventos")
def eventos(quantidade: Annotated[int, Query(ge=1, le=500)] = 15):
    """Entrega a auditoria em ordem decrescente de ID.

    Args:
        quantidade: Número solicitado de registros ou amostras.

    Returns:
        Eventos de auditoria em ordem decrescente de ID.
    """
    return Composition_Supervision().consultar.eventos(quantidade)


@app.get("/planta/comandos/ultimo")
def ultimo_evento(origem: Origem):
    """Localiza a última intenção do canal informado.

    Args:
        origem: Canal de operação usado pela IHM.

    Returns:
        Último evento associado ao canal, ou indicação de ausência.
    """
    evento = Composition_Supervision().consultar.ultimo_evento(origem)
    return evento if evento else Response(status_code=204)


@app.get("/planta/comandos/intencoes/{intencao}")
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


@app.post("/planta/comandos/modo")
def modo(corpo: Modo, identidade: Identidade):
    """Solicita a transferência para o modo de operação informado.

    Args:
        corpo: Dados do pedido já validados para esta operação.
        identidade: Par formado pelo UUID e pelo canal de origem.

    Returns:
        Resultado HTTP do pedido de mudança de modo.
    """
    return atuar(identidade, "modo_automatico", int(corpo.automatico))


@app.post("/planta/comandos/equipamento")
def equipamento(corpo: Equipamento, identidade: Identidade):
    """Solicita atuação manual com confirmação pelo estado efetivo.

    Args:
        corpo: Dados do pedido já validados para esta operação.
        identidade: Par formado pelo UUID e pelo canal de origem.

    Returns:
        Resultado HTTP da atuação sobre o equipamento selecionado.
    """
    return atuar(identidade, corpo.equipamento, int(corpo.ligar))


@app.post("/planta/comandos/setpoint")
def setpoint(corpo: Setpoint, identidade: Identidade):
    """Solicita uma nova referência de nível.

    Args:
        corpo: Dados do pedido já validados para esta operação.
        identidade: Par formado pelo UUID e pelo canal de origem.

    Returns:
        Resultado HTTP da alteração da referência de nível.
    """
    return atuar(identidade, "setpoint_nivel", corpo.valor)


@app.post("/planta/comandos/rearme")
def rearme(identidade: Identidade, corpo: Rearme | None = None):
    """Solicita o pulso de rearme da proteção de pressão.

    Args:
        identidade: Par formado pelo UUID e pelo canal de origem.
        corpo: Dados do pedido já validados para esta operação.

    Returns:
        Resultado HTTP da solicitação de rearme e sua confirmação.
    """
    return atuar(identidade, "rearme", 1)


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


@app.post("/planta/comandos/scadabr")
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

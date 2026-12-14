"""Trabalhos REST de uma sessão, sem chamadas Streamlit na thread de rede."""

from concurrent.futures import Future
from datetime import datetime, timezone
from Domains.Operation.DTOs.DTO_Result import DTO_Result
from functools import partial
from threading import Thread
from typing import Callable, TypeVar

from Exceptions.Exception_Unavailable import Exception_Unavailable, Exception_InvalidMeasurement

T = TypeVar("T")


def iniciar(operacao: Callable[[], T]) -> Future[T]:
    """Executa uma chamada única ao caso público fora do render.

    Args:
        operacao: Chamada sem argumentos com timeout definido no adaptador REST.

    Returns:
        Future da sessão. Somente a thread da interface consome o resultado.
    """
    futuro = Future()

    def obter():
        """Completa o Future da sessão com o retorno ou a exceção da chamada REST."""
        try:
            futuro.set_result(operacao())
        except Exception as erro:
            futuro.set_exception(erro)

    Thread(target=obter, name="tq100-ihm-rest", daemon=True).start()
    return futuro


def recolher(estado):
    """Integra um resultado concluído no render da própria sessão.

    Args:
        estado: Projeção e agenda da sessão atual do operador.
    """
    futuro = estado.trabalho
    if futuro is None or not futuro.done():
        return
    tipo = estado.tipo_trabalho
    estado.trabalho = None
    estado.tipo_trabalho = ""
    try:
        valor = futuro.result()
        if tipo == "aquisicao":
            if estado.falha_desde is not None:
                estado.lacunas.append((estado.falha_desde, valor.instante))
                estado.lacunas = estado.lacunas[-120:]
                estado.falha_desde = None
            estado.ultima = valor
            estado.falha_atual = False
            estado.dado_invalido = False
        elif tipo == "historico":
            estado.historico = valor
            estado.falha_historico = False
        else:
            estado.retorno = valor
            estado.aviso_consulta = ""
    except Exception_Unavailable as erro:
        if tipo == "aquisicao":
            if estado.ultima and estado.falha_desde is None:
                estado.falha_desde = estado.ultima.instante
            estado.falha_atual = True
            estado.dado_invalido = isinstance(erro, Exception_InvalidMeasurement)
        elif tipo == "historico":
            estado.falha_historico = True
        elif tipo == "conciliacao":
            estado.aviso_consulta = str(erro)
    if tipo == "aquisicao":
        # O histórico é uma consulta passiva independente da qualidade do campo.
        estado.consultar_historico = True


def agendar(estado, operacao, disparo, agora):
    """Inicia no máximo um trabalho por sessão. Somente o render agenda outro.

    Um clique tem precedência sobre histórico e coleta. O relógio reserva um
    período apenas quando há capacidade para adquiri-lo. O worker é finito,
    possui timeout REST e não referencia o runtime Streamlit.

    Args:
        estado: Projeção e agenda da sessão atual do operador.
        operacao: Caso público da IHM usado para as chamadas da sessão.
        disparo: Indica um ciclo de tempo apto a iniciar aquisição.
        agora: Tempo monotônico em segundos no render atual.
    """
    if estado.trabalho is not None:
        return
    if estado.enviar_pedido:
        estado.enviar_pedido = False
        # A aquisição que ocupava a sessão pode ter falhado ou mudado o modo
        # entre o clique e a liberação da fila. Valide a fotografia mais recente.
        pedido = estado.pedido
        motivo = operacao.bloqueio(
            estado.qualidade(datetime.now(timezone.utc)), estado.ultima, pedido.alvo, pedido.valor
        )
        if motivo:
            estado.retorno = DTO_Result(
                pedido.intencao, pedido.alvo, pedido.valor, "recusado", None, "Pedido não enviado. " + motivo
            )
            return
        tipo, chamada = "envio", partial(operacao.comandar, pedido)
    elif estado.consultar_pedido:
        estado.consultar_pedido = False
        tipo, chamada = "conciliacao", partial(operacao.reconciliar, estado.pedido)
    elif estado.consultar_historico:
        estado.consultar_historico = False
        tipo, chamada = "historico", operacao.historico
    elif disparo and estado.venceu(agora):
        tipo, chamada = "aquisicao", operacao.adquirir
    else:
        return
    estado.tipo_trabalho = tipo
    estado.trabalho = iniciar(chamada)

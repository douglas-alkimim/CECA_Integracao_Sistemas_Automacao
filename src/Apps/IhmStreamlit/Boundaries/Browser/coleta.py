"""Trabalhos REST de uma sessão, sem chamadas Streamlit na thread de rede."""
from concurrent.futures import Future
from functools import partial
from threading import Thread
from typing import Callable, TypeVar

from Domains.Operation.DTOs.DTO_Unavailable import DTO_Unavailable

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
        elif tipo == "historico":
            estado.historico = valor
            estado.falha_historico = False
        else:
            estado.retorno = valor
            estado.aviso_consulta = ""
    except DTO_Unavailable as erro:
        if tipo == "aquisicao":
            if estado.ultima and estado.falha_desde is None:
                estado.falha_desde = estado.ultima.instante
            estado.falha_atual = True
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
        tipo, chamada = "envio", partial(operacao.comandar, estado.pedido)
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

"""Boundary Modbus TCP para as seis operações públicas do TQ-100."""

import socket
import socketserver
import struct

from Compositions.planta import ComposicaoPlanta
from excecoes import ErroCampo


def empacotar(funcao: int, valores: tuple[int, ...]) -> bytes:
    """Converte a resposta de leitura ou escrita em uma PDU Modbus.

    Args:
        funcao: Função solicitada pelo cliente.
        valores: Bits, palavras ou eco de escrita retornados pelo caso público.

    Returns:
        PDU em ordem de rede, sem o cabeçalho MBAP.
    """
    if funcao in (5, 6):
        return struct.pack(">BHH", funcao, *valores)
    if funcao in (1, 2):
        nbytes = (len(valores) + 7) // 8
        bits = sum(bit << i for i, bit in enumerate(valores))
        dados = bits.to_bytes(nbytes, "little")
    else:
        dados = struct.pack(f">{len(valores)}H", *valores)
    return bytes([funcao, len(dados)]) + dados


class Atendimento(socketserver.StreamRequestHandler):
    """Atende múltiplas transações na mesma conexão TCP."""

    def handle(self) -> None:
        """Lê MBAP/PDU, despacha a operação e devolve o identificador recebido."""
        operar = ComposicaoPlanta().operar
        self.connection.settimeout(15)
        try:
            while True:
                cabecalho = self.rfile.read(7)
                if len(cabecalho) != 7:
                    return
                transacao, protocolo, tamanho, unidade = struct.unpack(">HHHB", cabecalho)
                if protocolo != 0 or not 2 <= tamanho <= 254 or unidade != 1:
                    return
                pdu = self.rfile.read(tamanho - 1)
                if len(pdu) != tamanho - 1:
                    return
                funcao = pdu[0]
                try:
                    if funcao not in (1, 2, 3, 4, 5, 6):
                        raise ErroCampo(1)
                    if len(pdu) != 5:
                        raise ErroCampo(3)
                    endereco, valor = struct.unpack(">HH", pdu[1:])
                    resposta = empacotar(funcao, operar.executar(funcao, endereco, valor))
                except ErroCampo as erro:
                    resposta = bytes([funcao | 0x80, erro.codigo])
                self.wfile.write(struct.pack(">HHHB", transacao, 0, len(resposta) + 1, unidade) + resposta)
        except (ConnectionError, socket.timeout):
            return


class ServidorTCP(socketserver.ThreadingTCPServer):
    """Listener concorrente com compartilhamento exclusivo da imagem por processo."""

    allow_reuse_address = True
    daemon_threads = True

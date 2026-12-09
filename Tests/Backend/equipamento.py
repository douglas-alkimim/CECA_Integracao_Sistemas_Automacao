"""Equipamento alternativo de ensaio construído apenas com a biblioteca padrão."""
import socketserver
import struct
import threading


def receber(conexao, restante):
    """Obtém um segmento TCP completo para o cliente de testes."""
    dados = bytearray()
    while restante > 0:
        trecho = conexao.recv(restante)
        if not trecho:
            raise EOFError
        dados.extend(trecho)
        restante -= len(trecho)
    return bytes(dados)


class Mensagem(socketserver.BaseRequestHandler):
    """Decodifica MBAP e devolve a resposta do dispositivo alternativo."""

    def handle(self):
        """Atende uma transação isolada e conserva o identificador recebido."""
        try:
            transacao, protocolo, quantidade, unidade = struct.unpack(">HHHB", receber(self.request, 7))
            operacao = struct.unpack(">BHH", receber(self.request, quantidade - 1))
        except EOFError:
            return
        with self.server.guarda:
            resposta = self.server.processar(*operacao)
        if resposta:
            self.request.sendall(struct.pack(">HHHB", transacao, protocolo, 1 + len(resposta), unidade) + resposta)


class Equipamento(socketserver.ThreadingTCPServer):
    """Fonte determinística de medidas e confirmações, sem código importado do produto."""

    daemon_threads = True

    def __init__(self, endereco=("127.0.0.1", 0)):
        super().__init__(endereco, Mensagem)
        self.guarda = threading.Lock()
        self.leituras = 0
        self.passivas = 0
        self.escritas = 0
        self.pulsos = 0
        self.bits = 8
        self.sp = 600
        self.perder_escrita = False
        self.perder_passiva = False
        self.invalido = False

    def processar(self, fc, endereco, valor):
        """Produz ou recusa a operação, com falhas configuráveis pelo ensaio."""
        if (fc, endereco, valor) == (4, 0, 10):
            self.leituras += 1
            nivel = float("nan") if self.invalido else 50 + self.leituras / 2
            return struct.pack(">BBffffHH", 4, 20, nivel, 12, 6, 2.5, self.sp, self.bits)
        if (fc, endereco, valor) == (4, 8, 2):
            self.passivas += 1
            return None if self.perder_passiva else struct.pack(">BBHH", 4, 4, self.sp, self.bits)
        self.escritas += 1
        if fc == 6:
            self.sp = valor
        elif endereco == 11:
            self.pulsos += 1
            self.bits &= ~32
        elif endereco in (0, 1, 2) and (self.bits & 8 or (valor and self.bits & 48)):
            return bytes([0x85, 6])
        else:
            bit = 3 if endereco == 10 else endereco
            self.bits = self.bits | (1 << bit) if valor else self.bits & ~(1 << bit)
        if self.perder_escrita:
            self.perder_escrita = False
            return None
        return struct.pack(">BHH", fc, endereco, valor)


if __name__ == "__main__":
    with Equipamento(("0.0.0.0", 1502)) as servidor:
        servidor.serve_forever()

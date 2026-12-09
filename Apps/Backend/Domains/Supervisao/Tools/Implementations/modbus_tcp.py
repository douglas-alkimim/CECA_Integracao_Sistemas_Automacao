"""Cliente do perfil Modbus TCP v2 do TQ-100, com uma tentativa por transação."""
import math
import socket
import struct
from contextlib import closing

from Domains.Supervisao.DTOs.registros import Fotografia
from Domains.Supervisao.Tools.campo import Campo
from Exceptions.falhas import FalhaCampo


BITS = ("bomba_1", "bomba_2", "valvula_saida", "modo_automatico", "trip_nivel", "trip_pressao")
COILS = {"bomba_1": 0, "bomba_2": 1, "valvula_saida": 2, "modo_automatico": 10, "rearme": 11}


def receber(conexao, quantidade):
    """Lê exatamente a quantidade pedida mesmo com fragmentação TCP.

    Args:
        conexao: Socket conectado.
        quantidade: Número de octetos esperados.

    Returns:
        Conteúdo completo da leitura.

    Raises:
        OSError: Encerramento ou perda da conexão antes do último octeto.
    """
    dados = bytearray()
    while len(dados) < quantidade:
        trecho = conexao.recv(quantidade - len(dados))
        if not trecho:
            raise OSError("Fim do fluxo de campo.")
        dados.extend(trecho)
    return bytes(dados)


class ClienteModbus(Campo):
    """Traduz FC04 e FC05/06 em dados de engenharia neutros."""

    def __init__(self, host, porta, timeout, catalogo):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            host: Endereço do servidor Modbus TCP.
            porta: Porta TCP do equipamento.
            timeout: Tempo máximo de espera de uma operação de socket, em segundos.
            catalogo: Tags e limites de engenharia publicados pela supervisão.
        """
        self.endereco = (host, porta)
        self.timeout = timeout
        self.catalogo = catalogo

    def _transmitir(self, pdu, escrita=False):
        """Executa uma transação e distingue conexão recusada de perda após envio.

        Args:
            pdu: Unidade de dados Modbus sem o cabeçalho MBAP.
            escrita: Indica se perder a resposta deixa o efeito da atuação incerto.

        Returns:
            PDU de resposta da transação Modbus solicitada.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """
        try:
            conexao = socket.create_connection(self.endereco, self.timeout)
        except OSError as erro:
            raise FalhaCampo("indisponivel", "Equipamento inacessível antes do envio.") from erro
        with closing(conexao):
            try:
                # Cada conexão é exclusiva de uma transação. Não há reenvio no transporte.
                conexao.sendall(struct.pack(">HHHB", 1, 0, len(pdu) + 1, 1) + pdu)
                tid, pid, tamanho, unidade = struct.unpack(">HHHB", receber(conexao, 7))
                if (tid, pid, unidade) != (1, 0, 1) or not 2 <= tamanho <= 254:
                    raise OSError("Cabeçalho MBAP inválido.")
                resposta = receber(conexao, tamanho - 1)
                if resposta[0] == pdu[0] | 0x80 and len(resposta) == 2:
                    if escrita and resposta[1] in (2, 3, 6):
                        raise FalhaCampo("recusado", "Escrita recusada pelo equipamento. Verifique modo, valor e proteções.")
                    raise OSError("Equipamento devolveu uma exceção de protocolo.")
                if resposta[0] != pdu[0] or (escrita and resposta != pdu):
                    raise OSError("Resposta incompatível com a requisição.")
                return resposta
            except OSError as erro:
                situacao = "incerto" if escrita else "indisponivel"
                raise FalhaCampo(situacao, "Resposta válida do equipamento não recebida.") from erro

    def _registros(self, inicio, quantidade):
        """Lê um bloco FC04 e exige a contagem de bytes especificada.

        Args:
            inicio: Primeiro endereço do intervalo, relativo a zero.
            quantidade: Número de palavras de 16 bits no bloco FC04.

        Returns:
            Bytes de todas as palavras solicitadas, em ordem de rede.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """
        resposta = self._transmitir(struct.pack(">BHH", 4, inicio, quantidade))
        if len(resposta) != 2 + 2 * quantidade or resposta[1] != 2 * quantidade:
            raise FalhaCampo("indisponivel", "Comprimento da fotografia inválido.")
        return resposta[2:]

    def _estados(self, bruto):
        """Decodifica os bits efetivos e rejeita campos reservados ocupados.

        Args:
            bruto: Quatro bytes contendo o setpoint escalado e os bits de estado.

        Returns:
            Setpoint de engenharia e seis estados de operação e proteção.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """
        setpoint, mascara = struct.unpack(">HH", bruto)
        if mascara >> 6 or not 200 <= setpoint <= 900:
            raise FalhaCampo("indisponivel", "Confirmação fora do perfil de campo.")
        return {"setpoint_nivel": setpoint / 10, **{chave: (mascara >> indice) & 1 for indice, chave in enumerate(BITS)}}

    def adquirir(self):
        """Obtém as nove variáveis e ambas as proteções de uma única fotografia.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """
        quadro = self._registros(0, 10)
        analogicos = struct.unpack_from(">ffff", quadro)
        campos = dict(zip(("nivel", "vazao_entrada", "vazao_saida", "pressao_recalque"), analogicos, strict=True))
        for nome, valor in campos.items():
            limites = self.catalogo[nome]
            if not math.isfinite(valor) or not limites["min"] <= valor <= limites["max"]:
                raise FalhaCampo("indisponivel", f"Valor fora da faixa de {nome}.")
        return Fotografia(**campos, **self._estados(quadro[16:]))

    def escrever(self, intencao):
        """Emite uma única escrita de valor normalizado e confere o eco.

        Args:
            intencao: Pedido normalizado com o alvo e o valor de atuação.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """
        if intencao.alvo == "setpoint_nivel":
            pdu = struct.pack(">BHH", 6, 0, round(intencao.valor * 10))
        else:
            pdu = struct.pack(">BHH", 5, COILS[intencao.alvo], 0xFF00 if intencao.valor else 0)
        try:
            self._transmitir(pdu, escrita=True)
        except FalhaCampo as erro:
            if erro.resultado != "recusado":
                raise
            if intencao.alvo == "rearme":
                raise FalhaCampo("recusado", "Rearme recusado pelo equipamento. Confira a condição de pressão.") from erro
            if intencao.alvo in ("bomba_1", "bomba_2", "valvula_saida"):
                try:
                    estados = self._estados(self._registros(8, 2))
                except FalhaCampo:
                    raise erro
                if estados["modo_automatico"]:
                    raise FalhaCampo("recusado", "Comando recusado. Modo automático observado no equipamento.") from erro
                if estados["trip_nivel"] or estados["trip_pressao"]:
                    raise FalhaCampo("recusado", "Comando recusado. Intertravamento ativo no equipamento.") from erro
            raise

    def observar(self, alvo):
        """Confere o efeito sem provocar uma nova medição.

        Args:
            alvo: Chave operacional do equipamento ou referência solicitada.

        Returns:
            Valor efetivo observado por leitura passiva no equipamento.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """
        estados = self._estados(self._registros(8, 2))
        return estados["trip_pressao" if alvo == "rearme" else alvo]

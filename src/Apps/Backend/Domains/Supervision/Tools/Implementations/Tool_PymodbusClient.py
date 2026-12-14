"""Cliente Modbus TCP do backend, baseado em `pymodbus`."""

import math

from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ConnectionException, ModbusException, ModbusIOException
from pymodbus.pdu import ExceptionResponse

from Domains.Supervision.DTOs.DTO_FieldImage import DTO_FieldImage
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent
from Domains.Supervision.Tools.InterTool_Field import InterTool_Field
from Exceptions.Exception_FieldFailure import Exception_FieldFailure


ERROS_RECUSA = {2, 3, 6}


class Tool_PymodbusClient(InterTool_Field):
    """Traduz FC04 e FC05/06 do mapa v2 em dados de engenharia neutros."""

    def __init__(
        self, host: str, porta: int, timeout: float, catalogo: dict, mapa: dict, unidade: int
    ) -> None:
        """Inicializa o cliente com o destino e o catálogo publicado.

        Args:
            host: Endereço do servidor Modbus TCP.
            porta: Porta TCP do equipamento.
            timeout: Tempo máximo de espera de uma operação, em segundos.
            mapa: Contrato público v2 do equipamento.
            unidade: Identificador da unidade Modbus.
            catalogo: Tags e limites de engenharia publicados pela supervisão.
        """
        self.endereco = host
        self.porta = porta
        self.timeout = timeout
        self.catalogo = catalogo
        self.unidade = unidade
        self.aquisicao = mapa["aquisicao"]
        self.campos = mapa["campos_input"]
        self.bits = self.campos[-1]["bits"]
        self.bobinas = {nome: int(endereco) for endereco, nome in mapa["coils"].items()}
        endereco, self.referencia = next(iter(mapa["holding_registers"].items()))
        self.endereco_referencia = int(endereco)

    def _cliente(self) -> ModbusTcpClient:
        """Cria um cliente sem repetição automática de transação.

        Returns:
            Cliente Modbus TCP ainda não conectado.
        """
        return ModbusTcpClient(self.endereco, port=self.porta, timeout=self.timeout, retries=0)

    def _conectar(self, cliente: ModbusTcpClient) -> None:
        """Confirma a conexão antes de enviar a primeira PDU.

        Args:
            cliente: Cliente Modbus TCP recém-criado.

        Raises:
            Exception_FieldFailure: O equipamento está inacessível antes do envio.
        """
        try:
            if not cliente.connect():
                raise ConnectionException("conexão recusada")
        except (ConnectionException, ModbusException, OSError) as erro:
            raise Exception_FieldFailure("indisponivel", "Equipamento inacessível antes do envio.") from erro

    def _registros(self, cliente: ModbusTcpClient, inicio: int, quantidade: int) -> list[int]:
        """Lê um bloco FC04 e devolve as palavras recebidas.

        Args:
            cliente: Cliente conectado.
            inicio: Primeiro endereço do intervalo.
            quantidade: Número de palavras de 16 bits.

        Returns:
            Palavras do bloco na ordem de rede.

        Raises:
            Exception_FieldFailure: A resposta não é uma leitura válida.
        """
        try:
            resposta = cliente.read_input_registers(inicio, count=quantidade, slave=self.unidade)
        except (ConnectionException, ModbusException, ModbusIOException, OSError, TimeoutError) as erro:
            raise Exception_FieldFailure("indisponivel", "Resposta de leitura não recebida.") from erro
        if isinstance(resposta, ExceptionResponse) or resposta.isError():
            raise Exception_FieldFailure("indisponivel", "Equipamento recusou a leitura passiva.")
        if (
            resposta.function_code != 4
            or not hasattr(resposta, "registers")
            or len(resposta.registers) != quantidade
        ):
            raise Exception_FieldFailure("indisponivel", "Comprimento da fotografia inválido.")
        return list(resposta.registers)

    def _estados(self, palavras: list[int]) -> dict[str, float | int]:
        """Decodifica setpoint e bits de estado de duas palavras.

        Args:
            palavras: Duas palavras contendo setpoint escalado e máscara de bits.

        Returns:
            Setpoint de engenharia e seis estados operacionais.

        Raises:
            Exception_FieldFailure: A confirmação está fora do perfil de campo.
        """
        setpoint, mascara = palavras
        if mascara >> len(self.bits) or not self.referencia["min"] <= setpoint <= self.referencia["max"]:
            raise Exception_FieldFailure("indisponivel", "Confirmação fora do perfil de campo.")
        return {
            "setpoint_nivel": setpoint / self.referencia["divisor"],
            **{chave: (mascara >> indice) & 1 for indice, chave in enumerate(self.bits)},
        }

    def adquirir(self) -> DTO_FieldImage:
        """Obtém as nove variáveis e ambas as proteções de uma única fotografia.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega.
        """
        cliente = self._cliente()
        try:
            self._conectar(cliente)
            palavras = self._registros(cliente, self.aquisicao["endereco"], self.aquisicao["quantidade"])
        finally:
            cliente.close()
        campos = {}
        for campo in self.campos:
            if campo["tipo"] != "float32":
                continue
            nome = campo["nome"]
            inicio = campo["endereco"]
            valor = ModbusTcpClient.convert_from_registers(
                palavras[inicio : inicio + 2], ModbusTcpClient.DATATYPE.FLOAT32
            )
            campos[nome] = valor
            limites = self.catalogo[nome]
            if not math.isfinite(valor) or not limites["min"] <= valor <= limites["max"]:
                raise Exception_FieldFailure("indisponivel", f"Valor fora da faixa de {nome}.")
        return DTO_FieldImage(**campos, **self._estados(palavras[self.campos[-2]["endereco"] :]))

    def escrever(self, intencao: DTO_Intent) -> None:
        """Emite uma única escrita normalizada e confere a resposta.

        Args:
            intencao: Pedido normalizado com o alvo e o valor de atuação.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou perdeu a resposta.
        """
        cliente = self._cliente()
        resposta = None
        try:
            self._conectar(cliente)
            if intencao.alvo == "setpoint_nivel":
                funcao = 6
                endereco = self.endereco_referencia
                valor = round(intencao.valor * self.referencia["divisor"])
                resposta = cliente.write_register(endereco, valor, slave=self.unidade)
            else:
                funcao = 5
                endereco = self.bobinas[intencao.alvo]
                valor = bool(intencao.valor)
                resposta = cliente.write_coil(endereco, valor, slave=self.unidade)
        except (ConnectionException, ModbusException, ModbusIOException, OSError, TimeoutError) as erro:
            raise Exception_FieldFailure("incerto", "Resposta de escrita não recebida.") from erro
        finally:
            cliente.close()
        if resposta is None:
            raise Exception_FieldFailure("incerto", "Resposta de escrita não recebida.")
        if isinstance(resposta, ExceptionResponse) or resposta.isError():
            codigo = getattr(resposta, "exception_code", None)
            self._recusa(intencao, codigo)
        # Ler um estado já atingido não comprova a recepção de um pulso.
        eco = resposta.registers if funcao == 6 else resposta.bits
        if resposta.function_code != funcao or resposta.address != endereco or eco != [valor]:
            raise Exception_FieldFailure("incerto", "Eco Modbus divergente da escrita enviada.")

    def _recusa(self, intencao: DTO_Intent, codigo: int | None) -> None:
        """Traduz uma exceção Modbus em recusa operacional ou incerteza.

        Args:
            intencao: Pedido normalizado que sofreu a recusa.
            codigo: Código de exceção Modbus, quando disponível.

        Raises:
            Exception_FieldFailure: Recusa ou falha de protocolo sem confirmação.
        """
        if codigo not in ERROS_RECUSA:
            raise Exception_FieldFailure("incerto", "Falha de protocolo sem confirmação de escrita.")
        if intencao.alvo == "rearme":
            raise Exception_FieldFailure(
                "recusado", "Rearme recusado pelo equipamento. Confira a condição de pressão."
            )
        if intencao.alvo in ("bomba_1", "bomba_2", "valvula_saida"):
            try:
                estados = self.observar_estados()
            except Exception_FieldFailure:
                raise Exception_FieldFailure("recusado", "Comando recusado pelo equipamento.")
            if estados["modo_automatico"]:
                raise Exception_FieldFailure(
                    "recusado", "Comando recusado. Modo automático observado no equipamento."
                )
            if estados["trip_nivel"] or estados["trip_pressao"]:
                raise Exception_FieldFailure(
                    "recusado", "Comando recusado. Intertravamento ativo no equipamento."
                )
        raise Exception_FieldFailure(
            "recusado", "Escrita recusada pelo equipamento. Verifique modo, valor e proteções."
        )

    def observar_estados(self) -> dict[str, float | int]:
        """Lê passivamente setpoint e estados efetivos.

        Returns:
            Setpoint e bits efetivos do equipamento.

        Raises:
            Exception_FieldFailure: A leitura passiva não foi concluída.
        """
        cliente = self._cliente()
        try:
            self._conectar(cliente)
            palavras = self._registros(cliente, self.campos[-2]["endereco"], 2)
        finally:
            cliente.close()
        return self._estados(palavras)

    def observar(self, alvo: str) -> float:
        """Confere o efeito sem provocar uma nova medição.

        Args:
            alvo: Chave operacional do equipamento ou referência solicitada.

        Returns:
            Valor efetivo observado por leitura passiva.

        Raises:
            Exception_FieldFailure: O equipamento recusou a leitura passiva.
        """
        estados = self.observar_estados()
        return estados["trip_pressao" if alvo == "rearme" else alvo]

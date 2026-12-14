"""Equipamento alternativo de ensaio construído com `pymodbus`."""

import asyncio
import struct
import threading
import time

from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
    ModbusSlaveContext,
)
from pymodbus.exceptions import ModbusException
from pymodbus.server import ModbusTcpServer


class _Holding(ModbusSequentialDataBlock):
    """Bloco de registradores que simula a fotografia do tanque."""

    def __init__(self, equipamento):
        """Inicializa o bloco vazio associado ao equipamento de ensaio.

        Args:
            equipamento: Instância que mantém os contadores e falhas injetadas.
        """
        super().__init__(0, [0] * 20)
        self.equipamento = equipamento

    def getValues(self, address, count=1):
        """Responde FC04 e atualiza os contadores do ensaio.

        Args:
            address: Endereço já convertido para a base interna de 1.
            count: Número de registradores solicitados.

        Returns:
            Palavras de 16 bits da fotografia ou do bloco passivo.

        Raises:
            ModbusException: A leitura foi configurada para falhar.
        """
        if address == 1 and count == 1:
            return [0 if self.equipamento.eco_invalido else self.equipamento.sp]
        if address == 1 and count == 10:
            self.equipamento.leituras += 1
            nivel = float("nan") if self.equipamento.invalido else 50 + (self.equipamento.leituras % 50) / 2
            palavras = struct.unpack(">8H", struct.pack(">ffff", nivel, 12, 6, 2.5))
            return [*palavras, self.equipamento.sp, self.equipamento.bits]
        if address == 9 and count == 2:
            self.equipamento.passivas += 1
            if self.equipamento.perder_passiva:
                return [self.equipamento.sp, 0xFFFF]
            return [self.equipamento.sp, self.equipamento.bits]
        return super().getValues(address, count)

    def setValues(self, address, values):
        """Aceita uma escrita FC06 de setpoint.

        Args:
            address: Endereço já convertido para a base interna de 1.
            values: Palavras solicitadas.

        Raises:
            ModbusException: A resposta foi configurada para se perder.
        """
        if address == 1 and values:
            self.equipamento.sp = int(values[0])
        if self.equipamento.perder_escrita:
            self.equipamento.perder_escrita = False
            raise ModbusException("perda de eco")


class _Coils(ModbusSequentialDataBlock):
    """Bloco de bobinas com os estados e os comandos do tanque."""

    def __init__(self, equipamento):
        """Inicializa o bloco de bobinas associado ao ensaio.

        Args:
            equipamento: Instância que mantém os bits e os contadores.
        """
        super().__init__(0, [0] * 20)
        self.equipamento = equipamento

    def getValues(self, address, count=1):
        """Devolve os bits efetivos na ordem do mapa v2.

        Args:
            address: Endereço já convertido para a base interna de 1.
            count: Número de bobinas solicitadas.

        Returns:
            Lista de bits efetivos.
        """
        if address == 12:
            return [self.equipamento.ultimo_pulso]
        inicio = 3 if address == 11 else address - 1
        return [self.equipamento.bits >> (inicio + indice) & 1 for indice in range(count)]

    def setValues(self, address, values):
        """Aplica uma escrita FC05 e registra pulsos e recusas.

        Args:
            address: Endereço já convertido para a base interna de 1.
            values: Bits solicitados.

        Raises:
            ModbusException: A resposta foi configurada para se perder.
        """
        for indice, valor in enumerate(values):
            zero = address - 1 + indice
            if zero == 10:
                bit = 3
            elif zero == 11:
                self.equipamento.ultimo_pulso = bool(valor)
                if valor:
                    self.equipamento.pulsos += 1
                    self.equipamento.bits &= ~(1 << 5)
                continue
            else:
                bit = zero
            if valor:
                self.equipamento.bits |= 1 << bit
            else:
                self.equipamento.bits &= ~(1 << bit)
        if self.equipamento.perder_escrita:
            self.equipamento.perder_escrita = False
            raise ModbusException("perda de eco")


class _Slave(ModbusSlaveContext):
    """Contexto que traduz recusas do ensaio em exceções Modbus."""

    def __init__(self, equipamento):
        """Monta os blocos de registradores e bobinas do equipamento.

        Args:
            equipamento: Instância que mantém o estado simulado.
        """
        self.equipamento = equipamento
        super().__init__(
            co=_Coils(equipamento),
            hr=_Holding(equipamento),
            ir=_Holding(equipamento),
        )

    def validate(self, fc_as_hex, address, count=1):
        """Valida o intervalo e recusa comandos em modo automático.

        Args:
            fc_as_hex: Código da função Modbus.
            address: Endereço solicitado, na base do protocolo.
            count: Quantidade de elementos.

        Returns:
            Verdadeiro quando a operação pode ser executada.
        """
        if fc_as_hex in (5, 6):
            self.equipamento.escritas += 1
        if not super().validate(fc_as_hex, address, count):
            return False
        if fc_as_hex == 5 and address in (0, 1, 2) and self.equipamento.bits & 0x08:
            return False
        return True


class Equipamento:
    """Fonte determinística de medidas e confirmações, sem código do produto."""

    def __init__(self, endereco=("127.0.0.1", 0)):
        """Inicia o servidor `pymodbus` em uma porta efêmera de loopback.

        Args:
            endereco: Host e porta TCP. Zero escolhe uma porta efêmera.
        """
        self.endereco = endereco
        self.guarda = threading.Lock()
        self.leituras = 0
        self.passivas = 0
        self.escritas = 0
        self.pulsos = 0
        self.ultimo_pulso = False
        self.bits = 8
        self.sp = 600
        self.perder_escrita = False
        self.perder_passiva = False
        self.invalido = False
        self.eco_invalido = False
        self.server = None
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._servir, daemon=True)
        self.thread.start()
        self._esperar_porta()

    def _servir(self):
        """Executa o laço asyncio do servidor na thread privada."""
        asyncio.set_event_loop(self.loop)

        async def executar():
            """Cria o servidor dentro do laço e o mantém em execução."""
            self.server = ModbusTcpServer(
                ModbusServerContext(slaves=_Slave(self), single=True),
                address=self.endereco,
            )
            await self.server.serve_forever()

        self.loop.run_until_complete(executar())

    def _esperar_porta(self):
        """Aguarda o transporte do servidor ficar disponível.

        Raises:
            RuntimeError: O servidor não abriu a porta dentro do prazo.
        """
        for _ in range(200):
            transporte = getattr(self.server, "transport", None)
            if transporte is not None and getattr(transporte, "sockets", None):
                self.port = transporte.sockets[0].getsockname()[1]
                return
            time.sleep(0.01)
        raise RuntimeError("Servidor de ensaio não iniciou.")

    @property
    def server_address(self):
        """Expõe o endereço no formato usado pelos testes legados.

        Returns:
            Par com host e porta efêmera.
        """
        return ("127.0.0.1", self.port)

    def close(self):
        """Encerra o servidor de ensaio e sua thread."""
        if self.thread.is_alive():
            futuro = asyncio.run_coroutine_threadsafe(self.server.shutdown(), self.loop)
            futuro.result(timeout=5)
            self.loop.call_soon_threadsafe(self.loop.stop)
            self.thread.join(timeout=5)
            if not self.loop.is_running():
                self.loop.close()

    def server_close(self):
        """Alias de compatibilidade para o encerramento do ensaio."""
        self.close()

if __name__ == "__main__":
    equipamento = Equipamento(("0.0.0.0", 1502))
    equipamento.thread.join()

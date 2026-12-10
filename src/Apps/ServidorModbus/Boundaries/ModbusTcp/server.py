"""Boundary Modbus TCP do TQ-100 baseada em `pymodbus`."""

import asyncio
import logging
import os

from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
    ModbusSlaveContext,
)
from pymodbus.exceptions import ModbusException
from pymodbus.server import ModbusTcpServer

from Composition.Composition_Plant import Composition_Plant
from Exceptions.Exception_FieldError import Exception_FieldError


class _Coils(ModbusSequentialDataBlock):
    """Bobinas de comando e estados do mapa v2."""

    def __init__(self, operar):
        """Inicializa o bloco com o caso público de campo.

        Args:
            operar: Caso que lê e escreve a imagem atômica.
        """
        super().__init__(0, [0] * 20)
        self.operar = operar

    def getValues(self, address, count=1):
        """Lê bobinas sem alterar a planta.

        Args:
            address: Endereço já convertido para a base interna de 1.
            count: Quantidade de bobinas.

        Returns:
            Bits efetivos do intervalo.
        """
        return list(self.operar.read(1, address - 1, count))

    def setValues(self, address, values):
        """Aplica uma escrita FC05.

        Args:
            address: Endereço já convertido para a base interna de 1.
            values: Bits solicitados.

        Raises:
            ModbusException: A imagem recusou a operação.
        """
        for indice, valor in enumerate(values):
            try:
                self.operar.write(5, address - 1 + indice, 0xFF00 if valor else 0)
            except Exception_FieldError as erro:
                raise ModbusException(str(erro)) from erro


class _Discrete(ModbusSequentialDataBlock):
    """Entradas discretas de proteção."""

    def __init__(self, operar):
        """Inicializa o bloco de entradas discretas.

        Args:
            operar: Caso que lê a imagem atômica.
        """
        super().__init__(0, [0] * 20)
        self.operar = operar

    def getValues(self, address, count=1):
        """Lê as entradas discretas.

        Args:
            address: Endereço já convertido para a base interna de 1.
            count: Quantidade de bits.

        Returns:
            Bits de proteção do intervalo.
        """
        return list(self.operar.read(2, address - 1, count))


class _Holding(ModbusSequentialDataBlock):
    """Registradores de entrada ou de saída do mapa v2."""

    def __init__(self, operar, funcao):
        """Inicializa o bloco para FC03 ou FC04.

        Args:
            operar: Caso que lê e escreve a imagem atômica.
            funcao: Código da função de leitura associada ao bloco.
        """
        super().__init__(0, [0] * 20)
        self.operar = operar
        self.funcao = funcao

    def getValues(self, address, count=1):
        """Lê palavras sem evoluir a planta.

        Args:
            address: Endereço já convertido para a base interna de 1.
            count: Quantidade de palavras.

        Returns:
            Palavras do intervalo.
        """
        return list(self.operar.read(self.funcao, address - 1, count))

    def setValues(self, address, values):
        """Aplica uma escrita FC06 de referência.

        Args:
            address: Endereço já convertido para a base interna de 1.
            values: Palavras solicitadas.

        Raises:
            ModbusException: A imagem recusou a operação.
        """
        if self.funcao != 3 or not values:
            raise ModbusException("holding somente leitura")
        try:
            self.operar.write(6, address - 1, int(values[0]))
        except Exception_FieldError as erro:
            raise ModbusException(str(erro)) from erro


class _Slave(ModbusSlaveContext):
    """Contexto que valida os comandos antes de alterar a planta."""

    def __init__(self, operar):
        """Monta os quatro blocos do mapa.

        Args:
            operar: Caso público de campo.
        """
        self.operar = operar
        super().__init__(
            co=_Coils(operar),
            di=_Discrete(operar),
            hr=_Holding(operar, 3),
            ir=_Holding(operar, 4),
        )

    def validate(self, fc_as_hex, address, count=1):
        """Valida o intervalo e antecipa recusas operacionais.

        Args:
            fc_as_hex: Código da função Modbus.
            address: Endereço na base do protocolo.
            count: Quantidade de elementos.

        Returns:
            Verdadeiro quando a operação pode ser executada.
        """
        if not super().validate(fc_as_hex, address, count):
            return False
        if fc_as_hex in (5, 6):
            return self.operar.pode_escrever(fc_as_hex, address)
        return True


async def _servir():
    """Inicia a planta, o relógio autônomo e o listener Modbus."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    host = os.getenv("TQ_MODBUS_HOST", "127.0.0.1")
    porta = int(os.getenv("TQ_MODBUS_PORT", "1502"))
    composition = Composition_Plant()
    composition.relogio.start()
    contexto = ModbusServerContext(slaves=_Slave(composition.operar), single=True)
    servidor = ModbusTcpServer(contexto, address=(host, porta))
    logging.info("Servidor TQ-100 pronto em %s:%s", host, porta)
    try:
        await servidor.serve_forever()
    finally:
        composition.relogio.stop()


if __name__ == "__main__":
    asyncio.run(_servir())

"""Servidor Modbus TCP do mapa v2. O pymodbus cuida do transporte e das respostas."""

import logging
import os
from struct import unpack

from pymodbus.datastore import ModbusServerContext
from pymodbus.pdu import ExceptionResponse, ModbusPDU
from pymodbus.pdu.bit_message import ReadCoilsResponse, ReadDiscreteInputsResponse, WriteSingleCoilResponse
from pymodbus.pdu.register_message import (
    ReadHoldingRegistersResponse,
    ReadInputRegistersResponse,
    WriteSingleRegisterResponse,
)
from pymodbus.server import ModbusTcpServer

from Composition.Composition_Plant import Composition_Plant
from Exceptions.Exception_FieldError import Exception_FieldError


class Pedido(ModbusPDU):
    """Adapta o formato comum de FC01 a FC06 ao caso público do equipamento."""

    def decode(self, data: bytes) -> None:
        """Conserva o valor bruto de FC05 para rejeitar codificações inválidas.

        Args:
            data: Endereço e argumento em ordem de rede, sem o código da função.
        """
        self.dados = data

    async def update_datastore(self, context):
        """Executa uma única operação na memória e traduz as recusas do mapa.

        Args:
            context: Caso de uso da unidade endereçada pelo cliente.

        Returns:
            Resposta Modbus da função solicitada ou exceção correspondente.
        """
        funcao = self.function_code
        if funcao not in (1, 2, 3, 4, 5, 6):
            return ExceptionResponse(funcao, 1)
        if len(self.dados) != 4:
            return ExceptionResponse(funcao, 3)
        endereco, argumento = unpack(">HH", self.dados)
        try:
            if funcao <= 4:
                valores = list(context.read(funcao, endereco, argumento))
                if funcao == 1:
                    return ReadCoilsResponse(bits=valores)
                if funcao == 2:
                    return ReadDiscreteInputsResponse(bits=valores)
                if funcao == 3:
                    return ReadHoldingRegistersResponse(registers=valores)
                return ReadInputRegistersResponse(registers=valores)
            # O eco FC05 reproduz a ordem aceita, inclusive no pulso momentâneo.
            endereco, valor = context.write(funcao, endereco, argumento)
            if funcao == 5:
                return WriteSingleCoilResponse(address=endereco, bits=[bool(valor)])
            return WriteSingleRegisterResponse(address=endereco, registers=[valor])
        except Exception_FieldError as erro:
            return ExceptionResponse(funcao, erro.codigo)


async def servir() -> None:
    """Atende somente a unidade 1, sem tarefas periódicas de simulação."""
    host = os.getenv("TQ_MODBUS_HOST", "127.0.0.1")
    porta = int(os.getenv("TQ_MODBUS_PORT", "1502"))
    contexto = ModbusServerContext(slaves={1: Composition_Plant().operar}, single=False)
    # A biblioteca registra uma classe por código. O adaptador comum também
    # recusa funções extras do driver que permitiriam escrever fora do mapa.
    pedidos = [type(f"FC{codigo:02}", (Pedido,), {"function_code": codigo}) for codigo in range(1, 128)]
    servidor = ModbusTcpServer(
        contexto, address=(host, porta), custom_pdu=pedidos, ignore_missing_slaves=True
    )
    logging.info("Servidor TQ-100 pronto em %s:%s", host, porta)
    await servidor.serve_forever()

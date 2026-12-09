# /// script
# requires-python = ">=3.11"
# dependencies = ["pyModbusTCP==0.3.0"]
# ///
"""Interoperabilidade do protocolo v2 com um cliente Modbus de terceiros."""

import argparse
import struct

from pyModbusTCP.client import ModbusClient


def verificar(host: str, porta: int) -> None:
    """Exercita operações somente de leitura na instância especificada.

    Args:
        host: Host de uma bancada já iniciada.
        porta: Porta TCP do equipamento.

    Raises:
        AssertionError: A biblioteca de cliente rejeitou uma resposta ou a
            fotografia divergiu das leituras passivas sem outro usuário ativo.
    """
    cliente = ModbusClient(host=host, port=porta, unit_id=1, timeout=3, auto_open=True)
    try:
        palavras = cliente.read_input_registers(0, 10)
        assert palavras is not None and len(palavras) == 10
        nivel, entrada, saida, pressao = struct.unpack(">4f", struct.pack(">8H", *palavras[:8]))
        assert 0 <= nivel <= 100 and 0 <= entrada <= 25 and 0 <= saida <= 25 and 0 <= pressao <= 8
        assert cliente.read_input_registers(8, 2) == palavras[-2:]
        assert cliente.read_holding_registers(0, 1) == [palavras[8]]
        mascara = palavras[9]
        assert cliente.read_discrete_inputs(0, 5) == [bool(mascara & (1 << i)) for i in (0, 1, 2, 4, 5)]
        assert cliente.read_coils(10, 2) == [bool(mascara & 8), False]
        print("FC01/02/03/04 validadas por pyModbusTCP 0.3.0.", "IR =", palavras)
    finally:
        cliente.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--porta", type=int, default=1502)
    args = parser.parse_args()
    verificar(args.host, args.porta)

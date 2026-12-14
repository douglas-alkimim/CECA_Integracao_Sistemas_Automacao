"""Interoperabilidade do mapa v2 com o cliente `pymodbus`."""

import argparse

from pymodbus.client import ModbusTcpClient


def verificar(host: str, porta: int) -> None:
    """Exercita operações somente de leitura na instância especificada.

    Args:
        host: Host de uma bancada já iniciada.
        porta: Porta TCP do equipamento.

    Raises:
        AssertionError: O cliente rejeitou uma resposta ou a fotografia divergiu.
    """
    cliente = ModbusTcpClient(host, port=porta, timeout=3, retries=0)
    try:
        assert cliente.connect()
        palavras = cliente.read_input_registers(0, count=10, slave=1)
        assert not palavras.isError() and len(palavras.registers) == 10
        assert cliente.read_input_registers(8, count=2, slave=1).registers == palavras.registers[-2:]
        assert cliente.read_holding_registers(0, count=1, slave=1).registers == [palavras.registers[8]]
        mascara = palavras.registers[9]
        assert cliente.read_discrete_inputs(0, count=5, slave=1).bits[:5] == [
            bool(mascara & (1 << i)) for i in (0, 1, 2, 4, 5)
        ]
        assert cliente.read_coils(10, count=2, slave=1).bits[:2] == [bool(mascara & 8), False]
        print("FC01/02/03/04 validadas por pymodbus.", "IR =", palavras.registers)
    finally:
        cliente.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--porta", type=int, default=1502)
    args = parser.parse_args()
    verificar(args.host, args.porta)

"""Entrada do equipamento TQ-100 pelo protocolo Modbus TCP."""

import asyncio
import logging

from Boundaries.ModbusTcp.server import servir


def main() -> None:
    """Configura os registros e inicia a interface de campo."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    asyncio.run(servir())


if __name__ == "__main__":
    main()

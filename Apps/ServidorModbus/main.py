"""Entrada do servidor Modbus TCP do TQ-100."""

import logging
import os
import signal

from Boundaries.tcp import Atendimento, ServidorTCP
from Compositions.planta import ComposicaoPlanta


def _encerrar(sinal, quadro) -> None:
    """Interrompe o listener também quando o runtime envia SIGTERM ao PID 1.

    Args:
        sinal: Número do sinal de encerramento recebido.
        quadro: Quadro de execução fornecido pelo interpretador ao receber o sinal.

    Raises:
        KeyboardInterrupt: O recebimento do sinal solicita a interrupção do listener.
    """
    raise KeyboardInterrupt


def main() -> None:
    """Inicializa o grafo, vincula a porta e serve até o encerramento."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    host = os.getenv("TQ_MODBUS_HOST", "127.0.0.1")
    porta = int(os.getenv("TQ_MODBUS_PORT", "1502"))
    ComposicaoPlanta()
    signal.signal(signal.SIGTERM, _encerrar)
    with ServidorTCP((host, porta), Atendimento) as servidor:
        logging.info("Servidor TQ-100 pronto em %s:%s", host, porta)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

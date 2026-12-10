"""Relógio autônomo em thread para a simulação do TQ-100."""

import logging
import threading

from Domains.LevelPlant.Tools.InterTool_SimulationClock import InterTool_SimulationClock
from typing import Callable


class Tool_ThreadSimulationClock(InterTool_SimulationClock):
    """Executa `UseCase_AdvancePlant` no intervalo real configurado."""

    def __init__(self, intervalo: float, avancar: Callable[[], None]) -> None:
        """Inicializa o relógio com o intervalo e o caso de avanço.

        Args:
            intervalo: Tempo real entre passos simulados, em segundos.
            avancar: Caso privado que aplica um passo de cinco minutos.
        """
        self.intervalo = float(intervalo)
        self._avancar = avancar
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Inicia a thread da simulação uma única vez."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._parar.clear()
        self._thread = threading.Thread(target=self._executar, name="tq100-sim", daemon=True)
        self._thread.start()

    def _executar(self) -> None:
        """Executa passos até receber a solicitação de parada."""
        while not self._parar.wait(self.intervalo):
            try:
                self._avancar()
            except Exception:
                logging.getLogger("tq100.campo").exception("falha no passo de simulação")

    def stop(self) -> None:
        """Solicita a parada e aguarda o fim da thread."""
        self._parar.set()
        if self._thread is not None:
            self._thread.join(timeout=max(2.0, self.intervalo * 2))
            self._thread = None

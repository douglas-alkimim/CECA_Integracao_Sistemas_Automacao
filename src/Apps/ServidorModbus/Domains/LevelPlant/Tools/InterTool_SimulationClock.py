"""Interface do relógio de simulação autônoma."""

from abc import ABC, abstractmethod


class InterTool_SimulationClock(ABC):
    """Contrato de início e parada do laço de passos simulados."""

    @abstractmethod
    def start(self) -> None:
        """Inicia o laço autônomo uma única vez."""

    @abstractmethod
    def stop(self) -> None:
        """Solicita a parada e aguarda o término do laço."""

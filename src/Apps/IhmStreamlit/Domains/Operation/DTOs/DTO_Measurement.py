"""Fotografia de processo usada pela sessão do operador."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DTO_Measurement:
    """Fotografia íntegra adquirida pelo backend, com instante de origem."""

    id: int
    instante: datetime
    nivel: float
    vazao_entrada: float
    vazao_saida: float
    pressao_recalque: float
    setpoint_nivel: float
    bomba_1: int
    bomba_2: int
    valvula_saida: int
    modo_automatico: int
    trip_nivel: int
    trip_pressao: int

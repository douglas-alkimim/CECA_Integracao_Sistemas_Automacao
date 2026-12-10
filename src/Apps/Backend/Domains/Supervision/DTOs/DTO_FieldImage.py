"""Fotografia completa adquirida do equipamento."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DTO_FieldImage:
    """Valores de engenharia de uma única aquisição Modbus."""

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

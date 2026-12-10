"""Fotografia persistida com identidade e carimbo temporal."""

from dataclasses import dataclass

from Domains.Supervision.DTOs.DTO_FieldImage import DTO_FieldImage


@dataclass(frozen=True)
class DTO_Measurement(DTO_FieldImage):
    """Aquisição gravada no histórico da supervisão."""

    id: int
    instante: str
    data: str
    hora: str
    qualidade: str

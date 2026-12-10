"""Resultado auditado de um pedido."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DTO_Result:
    """DTO_Result do backend com estado durável e confirmação de campo."""

    intencao: str
    alvo: str
    solicitado: float
    resultado: str
    confirmado: float | None
    descricao: str
    instante: str = ""

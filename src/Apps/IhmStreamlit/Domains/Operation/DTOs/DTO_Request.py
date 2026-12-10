"""DTO_Request explícito do operador."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DTO_Request:
    """Intenção de um clique com correlação interna preservada."""

    intencao: str
    alvo: str
    valor: float

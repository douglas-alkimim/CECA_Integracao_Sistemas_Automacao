"""Estado durável de uma intenção de comando."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DTO_Event:
    """Resultado auditável de uma solicitação, inclusive quando incerto."""

    id: int
    intencao: str | None
    instante: str
    origem: str
    alvo: str
    solicitado: float | None
    confirmado: float | None
    resultado: str
    descricao: str

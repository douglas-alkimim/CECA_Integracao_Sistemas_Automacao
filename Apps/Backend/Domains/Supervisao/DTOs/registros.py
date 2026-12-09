"""Tipos públicos e neutros do domínio de supervisão."""
from dataclasses import dataclass


Catalogo = dict[str, dict[str, str | int | float]]


@dataclass(frozen=True)
class Intencao:
    """Pedido normalizado de um operador com chave estável de deduplicação."""

    chave: str
    origem: str
    alvo: str
    valor: float


@dataclass(frozen=True)
class Evento:
    """Estado durável da solicitação, inclusive quando o efeito ainda é incerto."""

    id: int
    intencao: str | None
    instante: str
    origem: str
    alvo: str
    solicitado: float | None
    confirmado: float | None
    resultado: str
    descricao: str


@dataclass(frozen=True)
class Fotografia:
    """Valores de engenharia provenientes de uma única aquisição de campo."""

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


@dataclass(frozen=True)
class Medicao(Fotografia):
    """Fotografia persistida, com identidade e instante de aquisição do backend."""

    id: int
    instante: str
    data: str
    hora: str
    qualidade: str

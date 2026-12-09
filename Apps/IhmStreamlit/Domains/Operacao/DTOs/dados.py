"""Dados de operação com representação independente de transporte e tela."""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Medicao:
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


@dataclass(frozen=True)
class Pedido:
    """Intenção de um clique explícito com UUID para consulta passiva."""

    intencao: str
    alvo: str
    valor: float


@dataclass(frozen=True)
class Retorno:
    """Resultado auditado ou incerteza detectada no transporte."""

    intencao: str
    alvo: str
    solicitado: float
    resultado: str
    confirmado: float | None
    descricao: str
    instante: str = ""


class Indisponivel(Exception):
    """O canal de operação não forneceu informação válida."""



@dataclass(frozen=True)
class Alarme:
    """Uma ocorrência local e sua posição no ciclo de reconhecimento."""

    texto: str
    prioridade: int
    inicio: datetime
    ativo: bool = True
    reconhecido: bool = False



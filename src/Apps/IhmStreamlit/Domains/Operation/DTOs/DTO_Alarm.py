"""Ocorrência de alarme com dados de apresentação ao operador."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DTO_Alarm:
    """DTO_Alarm local com condição, valor, limite, horário e ação recomendada."""

    chave: str
    texto: str
    prioridade: int
    inicio: datetime
    tag: str
    condicao: str
    valor: str
    limite: str
    unidade: str
    acao: str
    ativo: bool = True
    reconhecido: bool = False

"""Pedido normalizado de um operador."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DTO_Intent:
    """Intenção com chave estável de deduplicação."""

    chave: str
    origem: str
    alvo: str
    valor: float

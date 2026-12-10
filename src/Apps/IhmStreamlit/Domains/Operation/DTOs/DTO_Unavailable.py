"""Falha local de disponibilidade de dados."""


class DTO_Unavailable(Exception):
    """O canal de operação não forneceu informação válida."""

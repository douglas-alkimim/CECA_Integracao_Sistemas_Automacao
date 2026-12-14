"""Falha local de disponibilidade de dados."""


class Exception_Unavailable(Exception):
    """O canal de operação não forneceu informação válida."""


class Exception_InvalidMeasurement(Exception_Unavailable):
    """A resposta contém uma fotografia inválida ou incompleta."""

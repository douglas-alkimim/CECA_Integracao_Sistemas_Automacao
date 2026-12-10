"""Falha neutra de comunicação ou recusa do equipamento."""


class Exception_FieldFailure(Exception):
    """Informa recusa, indisponibilidade anterior ao envio ou resultado incerto."""

    def __init__(self, resultado: str, descricao: str) -> None:
        """Inicializa a falha com a situação operacional observada.

        Args:
            resultado: Situação operacional atribuída à tentativa.
            descricao: Explicação operacional da falha.
        """
        super().__init__(descricao)
        self.resultado = resultado

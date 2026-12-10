"""Erro de protocolo com código Modbus publicado."""


class Exception_FieldError(Exception):
    """Recusa de operação com o código de exceção Modbus correspondente."""

    def __init__(self, codigo: int) -> None:
        """Inicializa a falha com o código que deve ser devolvido no fio.

        Args:
            codigo: Código de exceção Modbus.
        """
        super().__init__(codigo)
        self.codigo = codigo

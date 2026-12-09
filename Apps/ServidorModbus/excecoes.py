"""Falhas neutras que o transporte traduz para o contrato do equipamento."""


class PedidoRecusado(Exception):
    """O modo ou uma proteção impede uma atuação solicitada."""


class ErroCampo(Exception):
    """Recusa de operação com o código de exceção Modbus publicado."""

    def __init__(self, codigo: int):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            codigo: Código de exceção a devolver na resposta Modbus.
        """
        super().__init__(codigo)
        self.codigo = codigo

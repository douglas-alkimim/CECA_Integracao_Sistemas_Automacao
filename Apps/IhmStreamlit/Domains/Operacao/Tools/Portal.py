"""Capacidades públicas que Operacao consome da supervisão."""
from abc import ABC, abstractmethod
from Domains.Operacao.DTOs.dados import Medicao, Pedido, Retorno


class Portal(ABC):
    """Interface do fornecedor de dados e confirmações da experiência."""

    @abstractmethod
    def adquirir(self) -> Medicao:
        """Obtém uma aquisição nova e persistida.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            Indisponivel: A resposta REST está ausente, incompleta ou fora do contrato.
        """

    @abstractmethod
    def historico(self) -> tuple[Medicao, ...]:
        """Consulta passivamente os registros em ordem de aquisição.

        Returns:
            Últimas medições ordenadas por aquisição, da mais antiga à recente.

        Raises:
            Indisponivel: A resposta REST está ausente, incompleta ou fora do contrato.
        """

    @abstractmethod
    def enviar(self, pedido: Pedido) -> Retorno:
        """Entrega uma intenção explícita uma única vez.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Retorno observado ou resultado incerto quando se perde a resposta.
        """

    @abstractmethod
    def consultar(self, pedido: Pedido) -> Retorno:
        """Consulta o resultado auditado da intenção sem atuar no campo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Estado auditado da intenção específica.

        Raises:
            Indisponivel: A resposta REST está ausente, incompleta ou fora do contrato.
        """


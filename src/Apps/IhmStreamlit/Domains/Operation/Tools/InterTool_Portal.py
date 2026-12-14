"""Capacidades públicas que Operacao consome da supervisão."""
from abc import ABC, abstractmethod
from Domains.Operation.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Operation.DTOs.DTO_Request import DTO_Request
from Domains.Operation.DTOs.DTO_Result import DTO_Result


class InterTool_Portal(ABC):
    """Interface do fornecedor de dados e confirmações da experiência."""

    @abstractmethod
    def adquirir(self) -> DTO_Measurement:
        """Obtém uma aquisição nova e persistida.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """

    @abstractmethod
    def historico(self) -> tuple[DTO_Measurement, ...]:
        """Consulta passivamente os registros em ordem de aquisição.

        Returns:
            Últimas medições ordenadas por aquisição, da mais antiga à recente.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """

    @abstractmethod
    def enviar(self, pedido: DTO_Request) -> DTO_Result:
        """Entrega uma intenção explícita uma única vez.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            DTO_Result observado ou resultado incerto quando se perde a resposta.
        """

    @abstractmethod
    def consultar(self, pedido: DTO_Request) -> DTO_Result:
        """Consulta o resultado auditado da intenção sem atuar no campo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Estado auditado da intenção específica.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """

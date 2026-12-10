"""Operações passivas de supervisão e ciclo de vida da persistência."""

from Domains.Supervision.DTOs.DTO_Catalog import DTO_Catalog
from Domains.Supervision.DTOs.DTO_Event import DTO_Event
from Domains.Supervision.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Supervision.Tools.InterTool_History import InterTool_History


class UseCase_ConsultSupervision:
    """Acesso ao catálogo, histórico e auditoria da aplicação."""

    def __init__(self, historico: InterTool_History, catalogo: DTO_Catalog) -> None:
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            historico: Interface de persistência e consulta da supervisão.
            catalogo: Tags e limites de engenharia publicados pela supervisão.
        """
        self._historico = historico
        self._catalogo = catalogo

    def iniciar(self) -> None:
        """Prepara a versão do banco antes do primeiro atendimento."""
        self._historico.iniciar()

    def encerrar(self) -> None:
        """Libera as conexões ao encerrar o atendimento."""
        self._historico.encerrar()

    def saude(self) -> dict[str, str]:
        """Confere o armazenamento sem adquirir medições.

        Returns:
            Objeto de prontidão da supervisão após verificar o armazenamento.
        """
        self._historico.saude()
        return {"estado": "pronto"}

    def variaveis(self) -> DTO_Catalog:
        """Entrega o catálogo operacional.

        Returns:
            Catálogo de dados com tags, unidades, limites e tipos.
        """
        return self._catalogo

    def medicoes(self, quantidade: int) -> list[DTO_Measurement]:
        """Consulta as últimas medições em ordem cronológica de aquisição.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Lista das últimas medições em ordem crescente de ID.
        """
        return self._historico.medicoes(quantidade)

    def ultima(self) -> DTO_Measurement | None:
        """Obtém a última medição ou indica ausência.

        Returns:
            Última medição persistida, ou indicação de ausência de amostra.
        """
        resultado = self._historico.medicoes(1)
        return resultado[0] if resultado else None

    def eventos(self, quantidade: int) -> list[DTO_Event]:
        """Consulta as últimas intenções registradas.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Eventos de auditoria em ordem decrescente de ID.
        """
        return self._historico.eventos(quantidade)

    def ultimo_evento(self, origem: str) -> DTO_Event | None:
        """Consulta a última intenção atribuída ao canal.

        Args:
            origem: Canal de operação usado pela IHM.

        Returns:
            Último evento associado ao canal, ou indicação de ausência.
        """
        return self._historico.ultimo_evento(origem)

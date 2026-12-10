"""Porta para o armazenamento das aquisições e intenções."""

from abc import ABC, abstractmethod

from Domains.Supervision.DTOs.DTO_Event import DTO_Event
from Domains.Supervision.DTOs.DTO_FieldImage import DTO_FieldImage
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent
from Domains.Supervision.DTOs.DTO_Measurement import DTO_Measurement


class InterTool_History(ABC):
    """Transações independentes de medição, consulta e auditoria."""

    @abstractmethod
    def iniciar(self) -> None:
        """Prepara o esquema v2 em base vazia ou valida uma base v2 existente.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def encerrar(self) -> None:
        """Libera os recursos persistentes."""

    @abstractmethod
    def saude(self) -> None:
        """Consulta passivamente a disponibilidade do banco.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def guardar(self, fotografia: DTO_FieldImage) -> DTO_Measurement:
        """Grava uma aquisição completa.

        Args:
            fotografia: Valores completos de uma aquisição de campo.

        Returns:
            Medição persistida com ID e instante de aquisição.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def medicoes(self, quantidade: int) -> list[DTO_Measurement]:
        """Retorna as últimas aquisições em ordem crescente de ID.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Lista das últimas medições em ordem crescente de ID.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def eventos(self, quantidade: int) -> list[DTO_Event]:
        """Retorna a auditoria em ordem decrescente de ID.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Eventos de auditoria em ordem decrescente de ID.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def evento(self, chave: str) -> DTO_Event | None:
        """Localiza a intenção pelo UUID.

        Args:
            chave: UUID da intenção a localizar ou correlacionar.

        Returns:
            Evento associado ao UUID, ou indicação de que a chave é desconhecida.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def ultimo_evento(self, origem: str) -> DTO_Event | None:
        """Localiza a última tentativa do canal.

        Args:
            origem: Canal de operação usado pela IHM.

        Returns:
            Último evento associado ao canal, ou indicação de ausência.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def reservar(self, pedido: DTO_Intent) -> DTO_Event:
        """Registra a intenção antes de qualquer I/O de campo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Evento pendente cujo UUID já foi gravado.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def finalizar(self, evento: DTO_Event) -> DTO_Event:
        """Grava a conclusão da intenção.

        Args:
            evento: Registro de auditoria com o resultado da atuação.

        Returns:
            Evento com o resultado durável da atuação.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """

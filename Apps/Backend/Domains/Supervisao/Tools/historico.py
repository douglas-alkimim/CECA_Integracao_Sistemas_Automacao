"""Porta para o armazenamento das aquisições e intenções."""
from abc import ABC, abstractmethod

from Domains.Supervisao.DTOs.registros import Evento, Fotografia, Intencao, Medicao


class Historico(ABC):
    """Transações independentes de medição, consulta e auditoria."""

    @abstractmethod
    def iniciar(self) -> None:
        """Prepara o esquema v2 em base vazia ou valida uma base v2 existente.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def encerrar(self) -> None:
        """Libera os recursos persistentes."""

    @abstractmethod
    def saude(self) -> None:
        """Consulta passivamente a disponibilidade do banco.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def guardar(self, fotografia: Fotografia) -> Medicao:
        """Grava uma aquisição completa.

        Args:
            fotografia: Valores completos de uma aquisição de campo.

        Returns:
            Medição persistida com ID e instante de aquisição.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def medicoes(self, quantidade: int) -> list[Medicao]:
        """Retorna as últimas aquisições em ordem crescente de ID.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Lista das últimas medições em ordem crescente de ID.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def eventos(self, quantidade: int) -> list[Evento]:
        """Retorna a auditoria em ordem decrescente de ID.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Eventos de auditoria em ordem decrescente de ID.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def evento(self, chave: str) -> Evento | None:
        """Localiza a intenção pelo UUID.

        Args:
            chave: UUID da intenção a localizar ou correlacionar.

        Returns:
            Evento associado ao UUID, ou indicação de que a chave é desconhecida.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def ultimo_evento(self, origem: str) -> Evento | None:
        """Localiza a última tentativa do canal.

        Args:
            origem: Canal de operação usado pela IHM.

        Returns:
            Último evento associado ao canal, ou indicação de ausência.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def reservar(self, pedido: Intencao) -> Evento:
        """Registra a intenção antes de qualquer I/O de campo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Evento pendente cujo UUID já foi gravado.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

    @abstractmethod
    def finalizar(self, evento: Evento) -> Evento:
        """Grava a conclusão da intenção.

        Args:
            evento: Registro de auditoria com o resultado da atuação.

        Returns:
            Evento com o resultado durável da atuação.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """

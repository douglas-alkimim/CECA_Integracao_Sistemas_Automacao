"""Porta para o equipamento industrial."""

from abc import ABC, abstractmethod

from Domains.Supervision.DTOs.DTO_FieldImage import DTO_FieldImage
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent


class InterTool_Field(ABC):
    """Aquisição e atuação no único equipamento da bancada."""

    @abstractmethod
    def adquirir(self) -> DTO_FieldImage:
        """Obtém uma fotografia completa.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """

    @abstractmethod
    def escrever(self, intencao: DTO_Intent) -> None:
        """Envia uma escrita e exige o eco da operação.

        Args:
            intencao: Pedido normalizado com o UUID, o alvo e o valor de atuação.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """

    @abstractmethod
    def observar(self, alvo: str) -> float:
        """Consulta o valor efetivo em uma leitura passiva.

        Args:
            alvo: Chave operacional do equipamento ou referência solicitada.

        Returns:
            Valor efetivo observado por leitura passiva no equipamento.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """

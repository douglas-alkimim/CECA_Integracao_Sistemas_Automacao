"""Porta para o equipamento industrial."""
from abc import ABC, abstractmethod

from Domains.Supervisao.DTOs.registros import Fotografia, Intencao


class Campo(ABC):
    """Aquisição e atuação no único equipamento da bancada."""

    @abstractmethod
    def adquirir(self) -> Fotografia:
        """Obtém uma fotografia completa.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """

    @abstractmethod
    def escrever(self, intencao: Intencao) -> None:
        """Envia uma escrita e exige o eco da operação.

        Args:
            intencao: Pedido normalizado com o UUID, o alvo e o valor de atuação.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """

    @abstractmethod
    def observar(self, alvo: str) -> float:
        """Consulta o valor efetivo em uma leitura passiva.

        Args:
            alvo: Chave operacional do equipamento ou referência solicitada.

        Returns:
            Valor efetivo observado por leitura passiva no equipamento.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
        """

"""Capacidade privada de leitura e escrita ordenadas do equipamento."""

from abc import ABC, abstractmethod


class InterfaceImagem(ABC):
    """Contrato de acesso a uma fotografia ou a um comando de campo."""

    @abstractmethod
    def atender(self, funcao: int, endereco: int, valor: int) -> tuple[int, ...]:
        """Lê um intervalo ou atua sobre um endereço.

        Args:
            funcao: Código numérico da função de campo.
            endereco: Posição inicial no espaço da função.
            valor: Quantidade de leitura ou valor de escrita no fio.

        Returns:
            Palavras ou bits lidos, ou endereço e valor ecoados.

        Raises:
            ErroCampo: Endereço, formato, função ou estado incompatível.
        """

"""Interface de leitura, escrita e avanço da imagem de campo."""

from abc import ABC, abstractmethod


class InterTool_FieldImage(ABC):
    """Contrato atômico para a fotografia e os comandos do TQ-100."""

    @abstractmethod
    def read(self, funcao: int, endereco: int, quantidade: int) -> tuple[int, ...]:
        """Lê bits ou palavras sem alterar o estado físico.

        Args:
            funcao: Código da função de leitura Modbus.
            endereco: Endereço inicial relativo a zero.
            quantidade: Quantidade de bits ou palavras.

        Returns:
            Cópia imutável do intervalo solicitado.

        Raises:
            Exception_FieldError: Função, endereço ou quantidade inválidos.
        """

    @abstractmethod
    def write(self, funcao: int, endereco: int, valor: int) -> tuple[int, int]:
        """Aplica uma escrita e devolve o eco do endereço e do valor.

        Args:
            funcao: Código da função de escrita Modbus.
            endereco: Endereço inicial relativo a zero.
            valor: Palavra codificada de coil ou registrador.

        Returns:
            Endereço e valor ecoados.

        Raises:
            Exception_FieldError: Endereço, valor ou estado incompatível.
            Exception_RejectedRequest: O modo ou uma proteção recusou o comando.
        """

    @abstractmethod
    def pode_escrever(self, funcao: int, endereco: int) -> bool:
        """Informa se uma escrita passaria pelas guardas operacionais.

        Args:
            funcao: Código da função de escrita Modbus.
            endereco: Endereço relativo a zero.

        Returns:
            Verdadeiro quando a escrita pode ser tentada.
        """

    @abstractmethod
    def advance(self) -> None:
        """Avança a planta em um intervalo de cinco minutos simulados."""

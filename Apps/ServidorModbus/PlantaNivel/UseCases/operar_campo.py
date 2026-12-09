"""Capacidade pública do domínio PlantaNivel."""

from PlantaNivel.Tools.imagem import InterfaceImagem


class OperarCampo:
    """Coordena o acesso à imagem do TQ-100."""

    def __init__(self, imagem: InterfaceImagem):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            imagem: Interface interna para operações atômicas sobre a imagem de campo.
        """
        self._imagem = imagem

    def executar(self, funcao: int, endereco: int, valor: int) -> tuple[int, ...]:
        """Atende uma leitura ou uma escrita do equipamento.

        Args:
            funcao: Código da função solicitada.
            endereco: Primeiro ponto solicitado, base zero.
            valor: Quantidade ou valor codificado para escrita.

        Returns:
            Tupla imutável de bits ou palavras da mesma operação.

        Raises:
            ErroCampo: Operação recusada pelo equipamento.
        """
        return self._imagem.atender(funcao, endereco, valor)

"""Capacidade pública do domínio LevelPlant."""

from Domains.LevelPlant.Tools.InterTool_FieldImage import InterTool_FieldImage


class UseCase_OperateField:
    """Coordena leitura e escrita atômicas da imagem do TQ-100."""

    def __init__(self, imagem: InterTool_FieldImage) -> None:
        """Inicializa o caso com a interface de imagem de campo.

        Args:
            imagem: Interface interna para operações atômicas sobre a imagem.
        """
        self._imagem = imagem

    def read(self, funcao: int, endereco: int, quantidade: int) -> tuple[int, ...]:
        """Atende uma leitura passiva do equipamento.

        Args:
            funcao: Código da função de leitura.
            endereco: Primeiro ponto solicitado, base zero.
            quantidade: Quantidade de bits ou palavras.

        Returns:
            Tupla imutável do intervalo solicitado.
        """
        return self._imagem.read(funcao, endereco, quantidade)

    def pode_escrever(self, funcao: int, endereco: int) -> bool:
        """Informa se uma escrita passaria pelas guardas operacionais.

        Args:
            funcao: Código da função de escrita.
            endereco: Endereço relativo a zero.

        Returns:
            Verdadeiro quando a escrita pode ser tentada.
        """
        return self._imagem.pode_escrever(funcao, endereco)

    def write(self, funcao: int, endereco: int, valor: int) -> tuple[int, int]:
        """Atende uma escrita de campo.

        Args:
            funcao: Código da função de escrita.
            endereco: Endereço solicitado, base zero.
            valor: Palavra codificada do comando.

        Returns:
            Endereço e valor ecoados.
        """
        return self._imagem.write(funcao, endereco, valor)

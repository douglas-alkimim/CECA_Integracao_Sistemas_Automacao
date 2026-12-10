"""Passo privado de simulação da planta."""

from Domains.LevelPlant.Tools.InterTool_FieldImage import InterTool_FieldImage


class UseCase_AdvancePlant:
    """Executa um único passo de cinco minutos simulados."""

    def __init__(self, imagem: InterTool_FieldImage) -> None:
        """Inicializa o caso com a imagem atômica do equipamento.

        Args:
            imagem: Interface que aplica o avanço sob o lock do domínio.
        """
        self._imagem = imagem

    def executar(self) -> None:
        """Avança a planta uma vez; não é chamado por funções de leitura."""
        self._imagem.advance()

"""Falhas neutras comunicadas entre domínio e transporte."""


class FalhaCampo(Exception):
    """Informa recusa, indisponibilidade anterior ao envio ou resultado incerto."""

    def __init__(self, resultado, descricao):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            resultado: Situação operacional atribuída à tentativa.
            descricao: Explicação operacional da falha.
        """
        super().__init__(descricao)
        self.resultado = resultado


class FalhaArmazenamento(Exception):
    """A operação de persistência não pôde ser concluída."""


class ConflitoIntencao(Exception):
    """Uma chave de intenção já corresponde a outro conteúdo."""

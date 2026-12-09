"""Aquisição ordenada do processo."""
from contextlib import AbstractContextManager

from Domains.Supervisao.DTOs.registros import Medicao
from Domains.Supervisao.Tools.campo import Campo
from Domains.Supervisao.Tools.historico import Historico


class AdquirirMedicao:
    """Mantém campo, carimbo temporal e commit na mesma ordem entre clientes."""

    def __init__(self, campo: Campo, historico: Historico, guarda: AbstractContextManager) -> None:
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            campo: Interface de leitura e atuação do equipamento.
            historico: Interface de persistência e consulta da supervisão.
            guarda: Exclusão mútua compartilhada por aquisição e comando.
        """
        self._campo = campo
        self._historico = historico
        self._guarda = guarda

    def executar(self) -> Medicao:
        """Entrega a medição somente depois do commit da transação.

        Returns:
            Medição completa gravada na mesma ordem em que foi adquirida.

        Raises:
            FalhaCampo: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self._guarda:
            return self._historico.guardar(self._campo.adquirir())

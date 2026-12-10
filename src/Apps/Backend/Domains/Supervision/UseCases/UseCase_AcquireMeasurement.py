"""Aquisição ordenada do processo."""

from contextlib import AbstractContextManager

from Domains.Supervision.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Supervision.Tools.InterTool_Field import InterTool_Field
from Domains.Supervision.Tools.InterTool_History import InterTool_History


class UseCase_AcquireMeasurement:
    """Mantém campo, carimbo temporal e commit na mesma ordem entre clientes."""

    def __init__(self, campo: InterTool_Field, historico: InterTool_History,
                 guarda: AbstractContextManager) -> None:
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            campo: Interface de leitura e atuação do equipamento.
            historico: Interface de persistência e consulta da supervisão.
            guarda: Exclusão mútua compartilhada por aquisição e comando.
        """
        self._campo = campo
        self._historico = historico
        self._guarda = guarda

    def executar(self) -> DTO_Measurement:
        """Entrega a medição somente depois do commit da transação.

        Returns:
            Medição completa gravada na mesma ordem em que foi adquirida.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self._guarda:
            return self._historico.guardar(self._campo.adquirir())

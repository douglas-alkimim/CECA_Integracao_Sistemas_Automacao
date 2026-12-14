"""Aquisição ordenada do processo."""

from Exceptions.Exception_FieldFailure import Exception_FieldFailure
from Exceptions.Exception_StorageFailure import Exception_StorageFailure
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
        self._ultimas: dict[str, DTO_Measurement] = {}
        self._falhas: set[str] = set()

    def executar(self, origem: str = "operador") -> DTO_Measurement:
        """Entrega a medição somente depois do commit da transação.

        Args:
            origem: Estação que iniciou a aquisição.

        Returns:
            Medição completa gravada na mesma ordem em que foi adquirida.

        Raises:
            Exception_FieldFailure: O equipamento recusou o pedido ou falhou na entrega de uma resposta válida.
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self._guarda:
            # O worker único mantém a qualidade de cada fonte, inclusive se outra
            # estação continua gravando no histórico compartilhado.
            try:
                fotografia = self._campo.adquirir()
                medicao = self._historico.guardar(fotografia)
            except (Exception_FieldFailure, Exception_StorageFailure):
                self._falhas.add(origem)
                raise
            self._ultimas[origem] = medicao
            self._falhas.discard(origem)
            return medicao

    def ultima(self, origem: str) -> DTO_Measurement | None:
        """Consulta a última tentativa da estação sem acessar o equipamento.

        Args:
            origem: Identificador REST da estação.

        Returns:
            Última medição da estação desde a inicialização ou None.

        Raises:
            Exception_FieldFailure: A tentativa mais recente falhou.
        """
        with self._guarda:
            if origem in self._falhas:
                raise Exception_FieldFailure("indisponivel", "Falha na última aquisição da estação.")
            return self._ultimas.get(origem)

"""Capacidade de projeção de ocorrências para uma sessão de operador."""
from abc import ABC, abstractmethod
from datetime import datetime
from Domains.Operation.DTOs.DTO_Alarm import DTO_Alarm
from Domains.Operation.DTOs.DTO_Measurement import DTO_Measurement


class InterTool_AlarmEvaluation(ABC):
    """Avalia e reconhece ocorrências usando somente dados desta sessão."""

    @abstractmethod
    def avaliar(self, anteriores: dict[str, DTO_Alarm], leitura: DTO_Measurement | None,
                qualidade: str, pausada: bool, agora: datetime) -> dict[str, DTO_Alarm]:
        """Retorna a nova projeção de alarmes e conserva as ocorrências pendentes.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.
            leitura: Última medição válida disponível para a sessão.
            qualidade: Situação de comunicação calculada pela IHM.
            pausada: Indica que a sessão está com a aquisição suspensa.
            agora: Instante de referência para avaliar a agenda ou a idade dos dados.

        Returns:
            Ocorrências projetadas a partir da sessão e das condições presentes.
        """

    @abstractmethod
    def reconhecer(self, anteriores: dict[str, DTO_Alarm]) -> dict[str, DTO_Alarm]:
        """Registra ciência sem modificar o estado do equipamento.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.

        Returns:
            Projeção de ocorrências após a ciência do operador.
        """


"""Operações disponíveis para os eventos da IHM."""
from datetime import datetime
from Domains.Operation.DTOs.DTO_Alarm import DTO_Alarm
from Domains.Operation.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Operation.DTOs.DTO_Request import DTO_Request
from Domains.Operation.DTOs.DTO_Result import DTO_Result
from Domains.Operation.Tools.InterTool_AlarmEvaluation import InterTool_AlarmEvaluation
from Domains.Operation.Tools.InterTool_Portal import InterTool_Portal


class UseCase_OperateSupervision:
    """Expõe o ciclo de aquisição, a consulta e a atuação pela supervisão."""

    def __init__(self, portal: InterTool_Portal, alarmes: InterTool_AlarmEvaluation, periodo: int = 5):
        """Injeta as capacidades do grafo sem criar recursos de rede.

        Args:
            portal: Interface privada de aquisição, histórico e comando.
            periodo: Cadência inicial em segundos.
            alarmes: Ferramenta que transforma dados em ocorrências da sessão.
        """
        self._portal = portal
        self._alarmes = alarmes
        self.periodo_inicial = periodo

    def adquirir(self) -> DTO_Measurement:
        """Solicita a fotografia correspondente a um vencimento da agenda.

        Returns:
            Fotografia persistida e validada.

        Raises:
            Exception_Unavailable: A aquisição falhou ou a resposta era incompleta.
        """
        return self._portal.adquirir()

    def historico(self) -> tuple[DTO_Measurement, ...]:
        """Obtém a série persistida, mesmo quando a coleta está em pausa.

        Returns:
            Medições em ordem de aquisição. A sequência vazia identifica uma
            consulta bem-sucedida sem registros.

        Raises:
            Exception_Unavailable: A consulta de histórico falhou.
        """
        return self._portal.historico()

    def comandar(self, pedido: DTO_Request) -> DTO_Result:
        """Envia uma intenção do operador e obtém seu resultado.

        Args:
            pedido: Alvo, valor e identificador exclusivo do clique.

        Returns:
            Resultado confirmado, recusado, indisponível, pendente ou incerto.
        """
        return self._portal.enviar(pedido)

    def reconciliar(self, pedido: DTO_Request) -> DTO_Result:
        """Consulta passivamente uma intenção pendente ou incerta.

        Args:
            pedido: Intenção que o operador deseja consultar pela chave.

        Returns:
            Última situação auditada para a própria intenção.

        Raises:
            Exception_Unavailable: A intenção ainda não está acessível pela API.
        """
        return self._portal.consultar(pedido)
 
    def avaliar_alarmes(self, anteriores: dict[str, DTO_Alarm], leitura: DTO_Measurement | None,
                        qualidade: str, pausada: bool, agora: datetime) -> dict[str, DTO_Alarm]:
        """Projeta as ocorrências da estação a partir de uma leitura conhecida.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.
            leitura: Última medição válida disponível para a sessão.
            qualidade: Situação de comunicação calculada pela IHM.
            pausada: Indica que a sessão está com a aquisição suspensa.
            agora: Instante de referência para avaliar a agenda ou a idade dos dados.

        Returns:
            Ocorrências da sessão com suas prioridades e situações atualizadas.
        """
        return self._alarmes.avaliar(anteriores, leitura, qualidade, pausada, agora)

    def reconhecer(self, anteriores: dict[str, DTO_Alarm]) -> dict[str, DTO_Alarm]:
        """Registra ciência na projeção do operador.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.

        Returns:
            Projeção de ocorrências após a ciência do operador.
        """
        return self._alarmes.reconhecer(anteriores)

    def bloqueio(self, qualidade: str, leitura: DTO_Measurement | None, alvo: str, valor: float) -> str:
        """Explica a restrição conhecida antes que o operador emita uma intenção.

        Args:
            qualidade: Situação de comunicação calculada pela IHM.
            leitura: Última medição válida disponível para a sessão.
            alvo: Chave operacional do equipamento ou referência solicitada.
            valor: Valor solicitado para a operação.

        Returns:
            Motivo do bloqueio, ou texto vazio quando a ação está disponível.
        """
        motivo = ""
        if qualidade != "Boa" or leitura is None:
            motivo = "Comando bloqueado até obter uma leitura atual válida."
        elif alvo in ("bomba_1", "bomba_2", "valvula_saida") and leitura.modo_automatico:
            motivo = "Atuação disponível em modo manual."
        elif alvo in ("bomba_1", "bomba_2") and valor and (leitura.trip_nivel or leitura.trip_pressao):
            motivo = "Partida bloqueada pelo intertravamento."
        elif alvo == "rearme" and (not leitura.trip_pressao or leitura.pressao_recalque > 5):
            motivo = "Rearme exige proteção retida e pressão ≤ 5 bar."
        return motivo

"""Projeções e agenda que vivem em uma única sessão Streamlit."""
from concurrent.futures import Future
from dataclasses import dataclass, field
from datetime import datetime
from Domains.Operation.DTOs.DTO_Alarm import DTO_Alarm
from Domains.Operation.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Operation.DTOs.DTO_Request import DTO_Request
from Domains.Operation.DTOs.DTO_Result import DTO_Result


@dataclass
class Session:
    """Modela a agenda de aquisição e a memória visual de um operador."""

    trabalho: Future | None = None
    tipo_trabalho: str = ""
    consultar_historico: bool = False
    enviar_pedido: bool = False
    consultar_pedido: bool = False
    aviso_consulta: str = ""
    ultima: DTO_Measurement | None = None
    historico: tuple[DTO_Measurement, ...] = ()
    falha_atual: bool = False
    dado_invalido: bool = False
    falha_historico: bool = False
    periodo: int = 5
    pausada: bool = False
    proxima: float = 0
    retorno: DTO_Result | None = None
    pedido: DTO_Request | None = None
    alarmes: dict[str, DTO_Alarm] = field(default_factory=dict)
    lacunas: list[tuple[datetime, datetime]] = field(default_factory=list)
    falha_desde: datetime | None = None

    def programar(self, agora, periodo, pausada):
        """Reagenda a próxima leitura quando o operador altera a cadência.

        Args:
            agora: Tempo monotônico em segundos usado ao reagendar a coleta.
            periodo: Intervalo de aquisição escolhido pelo operador, em segundos.
            pausada: Indica que a sessão está com a aquisição suspensa.
        """
        if self.pausada != pausada or self.periodo != periodo:
            self.proxima = agora + periodo
        self.periodo, self.pausada = periodo, pausada

    def venceu(self, agora):
        """Reserva um único ciclo sem acumular leituras após atrasos.

        Args:
            agora: Tempo monotônico da verificação, em segundos.

        Returns:
            Verdadeiro quando uma aquisição vence e seu próximo período é reservado.
        """
        if self.pausada or agora < self.proxima:
            return False
        # Ancorar ao prazo anterior evita somar o atraso de cada renderização.
        # Após suspensão longa, saltar os períodos antigos em uma só reserva.
        base = self.proxima or agora
        periodos = int((agora - base) // self.periodo) + 1
        self.proxima = base + periodos * self.periodo
        return True

    def idade(self, agora):
        """Calcula segundos desde o instante de aquisição com fuso.

        Args:
            agora: Data e hora com fuso para comparação com a última aquisição.

        Returns:
            Segundos desde a última aquisição, ou None antes da primeira medição.
        """
        if self.ultima is None:
            return None
        return max(0.0, (agora - self.ultima.instante).total_seconds())

    def qualidade(self, agora):
        """Diferencia erro imediato, ausência, vencimento e leitura boa.

        Args:
            agora: Instante de referência para avaliar a agenda ou a idade dos dados.

        Returns:
            Rótulo da disponibilidade da leitura que será mostrado na IHM.
        """
        if self.pausada:
            return "Aquisição pausada"
        if self.dado_invalido:
            return "Dado inválido"
        if self.falha_atual:
            return "Falha de aquisição"
        idade = self.idade(agora)
        if idade is None:
            return "Sem amostra"
        return "Vencida" if idade > 2 * self.periodo else "Boa"

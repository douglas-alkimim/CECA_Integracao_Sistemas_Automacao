"""Balanço do tanque TQ-100 e decisões de automação independentes do transporte."""

import math
from dataclasses import dataclass
from random import Random

from Exceptions.Exception_RejectedRequest import Exception_RejectedRequest


def integrar(nivel: float, vazao_liquida: float) -> float:
    """Calcula um intervalo com vazão constante, em pontos percentuais.

    Args:
        nivel: Nível no início do intervalo, em %.
        vazao_liquida: Vazão de entrada menos saída, em m³/h.

    Returns:
        Nível após cinco minutos, limitado ao volume útil de 20 m³.
    """
    return max(0.0, min(100.0, nivel + 5.0 * vazao_liquida / 12.0))


@dataclass
class Entity_Tank:
    """Estado do TQ-100. A instância tem um único dono, a imagem de campo."""

    aleatorio: Random
    nivel: float = 55.0
    entrada: float = 0.0
    saida: float = 0.0
    pressao: float = 0.2
    referencia: int = 600
    bomba_1: bool = False
    bomba_2: bool = False
    valvula: bool = True
    automatico: bool = True
    trip_nivel: bool = False
    trip_pressao: bool = False
    minuto: int = 360
    passos: int = 0
    pressao_de_ensaio_por: int | None = 0
    vazao_fixa: float | None = None

    def atuar(self, equipamento: str, ligado: bool) -> None:
        """Aplica uma ordem manual aos atuadores efetivos.

        Args:
            equipamento: Identidade de uma bomba ou da válvula do tanque.
            ligado: Estado pedido para o atuador.

        Raises:
            Exception_RejectedRequest: Alvo desconhecido, seleção AUTO ou partida com proteção ativa.
        """
        if equipamento not in ("bomba_1", "bomba_2", "valvula"):
            raise Exception_RejectedRequest("Atuador desconhecido.")
        if self.automatico:
            raise Exception_RejectedRequest("Controle automático selecionado.")
        if equipamento != "valvula" and ligado and (self.trip_nivel or self.trip_pressao):
            raise Exception_RejectedRequest("Partida impedida por proteção ativa.")
        setattr(self, equipamento, ligado)

    def rearmar(self) -> None:
        """Libera a retenção de pressão quando sua condição já normalizou.

        Raises:
            Exception_RejectedRequest: Pressão ainda acima do limite seguro para rearme.
        """
        if self.pressao > 5:
            raise Exception_RejectedRequest("Pressão acima do limite de rearme.")
        self.trip_pressao = False

    def protecoes(self) -> None:
        """Atualiza os dois intertravamentos e retira energia das bombas."""
        if self.nivel >= 95:
            self.trip_nivel = True
        elif self.nivel < 85:
            self.trip_nivel = False
        if self.pressao > 5:
            self.trip_pressao = True
        if self.trip_nivel or self.trip_pressao:
            self.bomba_1 = self.bomba_2 = False

    def controle(self) -> None:
        """Decide atuações automáticas e aplica proteção em ambos os modos."""
        sp = self.referencia / 10
        if self.automatico:
            if self.nivel < sp - 8:
                self.bomba_1 = True
            elif self.nivel > sp + 4:
                self.bomba_1 = False
            if self.nivel < sp - 20:
                self.bomba_2 = True
            elif self.nivel >= sp:
                self.bomba_2 = False
            if self.nivel < 10:
                self.valvula = False
            elif self.nivel > 20:
                self.valvula = True
        self.protecoes()

    def _vazoes(self) -> tuple[float, float]:
        """Calcula as vazões de engenharia a partir da posição e da demanda.

        Returns:
            Vazões de entrada e saída do tanque, em metros cúbicos por hora.
        """
        if self.vazao_fixa is not None:
            return max(0.0, self.vazao_fixa), max(0.0, -self.vazao_fixa)
        bombas = int(self.bomba_1) + int(self.bomba_2)
        entrada = bombas * 10 * (1 - 0.15 * self.nivel / 100)
        if bombas:
            entrada += self.aleatorio.gauss(0, 0.2)
        hora = self.minuto / 60
        pico = 0.6 * math.exp(-((hora - 7) / 1.5) ** 2)
        pico += 0.75 * math.exp(-((hora - 19) / 2) ** 2)
        demanda = max(0.1, 0.35 + pico + self.aleatorio.gauss(0, 0.04))
        saida = 0.0
        if self.valvula:
            saida = 16 * math.sqrt(self.nivel / 100) * demanda + self.aleatorio.gauss(0, 0.15)
        return min(25.0, max(0.0, entrada)), min(25.0, max(0.0, saida))

    def advance(self) -> None:
        """Evolui a planta uma vez e publica proteções do próprio intervalo."""
        self.controle()
        self.minuto = (self.minuto + 5) % 1440
        self.entrada, self.saida = self._vazoes()
        self.nivel = integrar(self.nivel, self.entrada - self.saida)
        bombas = int(self.bomba_1) + int(self.bomba_2)
        pressao = 1.6 * bombas + 0.025 * self.nivel if bombas else 0.2
        self.pressao = min(8.0, max(0.0, pressao + self.aleatorio.gauss(0, 0.05)))
        self.passos += 1
        if self.pressao_de_ensaio_por is None or self.passos <= self.pressao_de_ensaio_por:
            self.pressao = 6.0
        self.protecoes()

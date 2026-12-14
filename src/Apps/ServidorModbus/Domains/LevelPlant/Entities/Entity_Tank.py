"""Balanço do tanque TQ-100 e decisões de automação independentes do transporte."""

import math
from dataclasses import dataclass
from random import Random

from Exceptions.Exception_RejectedRequest import Exception_RejectedRequest


@dataclass
class Entity_Tank:
    """Estado do TQ-100. A instância tem um único dono, a imagem de campo."""

    aleatorio: Random
    nivel: float = 55.0
    vazao_entrada: float = 0.0
    vazao_saida: float = 0.0
    pressao: float = 0.2
    nivel_desejado: float = 60
    capacidade_m3: float = 20
    minutos_por_passo: float = 5
    limite_nivel: float = 95
    liberar_nivel: float = 85
    limite_pressao: float = 5
    bomba_1: bool = False
    bomba_2: bool = False
    valvula: bool = True
    modo_automatico: bool = True
    trip_nivel: bool = False
    trip_pressao: bool = False
    demanda: float = 1.0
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
        if self.modo_automatico:
            raise Exception_RejectedRequest("Controle automático selecionado.")
        if equipamento != "valvula" and ligado and (self.trip_nivel or self.trip_pressao):
            raise Exception_RejectedRequest("Partida impedida por proteção ativa.")
        if equipamento == "bomba_1":
            self.bomba_1 = ligado
        elif equipamento == "bomba_2":
            self.bomba_2 = ligado
        else:
            self.valvula = ligado

    def rearmar(self) -> None:
        """Libera a retenção de pressão quando sua condição já normalizou.

        Raises:
            Exception_RejectedRequest: Pressão ainda acima do limite seguro para rearme.
        """
        if self.pressao > self.limite_pressao:
            raise Exception_RejectedRequest("Pressão acima do limite de rearme.")
        self.trip_pressao = False

    def verificar_protecoes(self) -> None:
        """Atualiza os dois intertravamentos e retira energia das bombas."""
        if self.nivel >= self.limite_nivel:
            self.trip_nivel = True
        elif self.nivel < self.liberar_nivel:
            self.trip_nivel = False
        if self.pressao > self.limite_pressao:
            self.trip_pressao = True
        if self.trip_nivel or self.trip_pressao:
            self.bomba_1 = self.bomba_2 = False

    def aplicar_regras_automaticas(self) -> None:
        """Decide atuações automáticas e aplica proteção em ambos os modos."""
        # A histerese preserva o estado anterior dentro de cada banda.
        if self.modo_automatico:
            if self.nivel < self.nivel_desejado - 8:
                self.bomba_1 = True
            elif self.nivel > self.nivel_desejado + 4:
                self.bomba_1 = False
            if self.nivel < self.nivel_desejado - 20:
                self.bomba_2 = True
            elif self.nivel >= self.nivel_desejado:
                self.bomba_2 = False
            if self.nivel < 10:
                self.valvula = False
            elif self.nivel > 20:
                self.valvula = True
        self.verificar_protecoes()

    def calcular_proximo_nivel(self, nivel_atual: float, vazao_entrada: float, vazao_saida: float) -> float:
        """Integra o balanço de volume por retenção de ordem zero.

        Para u = vazao_entrada - vazao_saida e capacidade V = 20 m³,
        dL/dt = 100 u/V = 5u. Para desvios com condição inicial nula,
        G(s) = L(s)/U(s) = 5/s. A entrada fica constante durante T.
        T = 5/60 h = 1/12 h. Logo, antes da saturação física,
        L[k+1] - L[k] = integral de 0 a T de 5u[k] dt = 5u[k]/12.
        G(z) = (5/12)/(z - 1). Para outros V e T, o ganho é 100T/V.

        Args:
            nivel_atual: Nível inicial em porcentagem da capacidade.
            vazao_entrada: Vazão fornecida pelas bombas em m³/h.
            vazao_saida: Vazão consumida em m³/h.

        Returns:
            Nível ao final do período, limitado a 0–100%.
        """
        periodo_horas = self.minutos_por_passo / 60
        volume_liquido = (vazao_entrada - vazao_saida) * periodo_horas
        nivel = nivel_atual + 100 * volume_liquido / self.capacidade_m3
        return max(0.0, min(100.0, nivel))

    def atualizar_indicacoes(self) -> None:
        """Publica vazões instantâneas e pressão após cada mudança de estado."""
        bombas = int(self.bomba_1) + int(self.bomba_2)
        fracao = self.nivel / 100
        self.vazao_entrada = bombas * 10 * (1 - 0.15 * fracao)
        self.vazao_saida = 8 * math.sqrt(fracao) * self.demanda if self.valvula else 0
        if self.vazao_fixa is not None:
            self.vazao_entrada = max(0, self.vazao_fixa)
            self.vazao_saida = max(0, -self.vazao_fixa) if self.nivel else 0
        self.pressao = 1.6 * bombas + 0.025 * self.nivel if bombas else 0.2
        if self.pressao_de_ensaio_por is None or self.passos < self.pressao_de_ensaio_por:
            self.pressao = 6
        self.verificar_protecoes()
        if self.trip_nivel or self.trip_pressao:
            self.vazao_entrada = 0

    def simular_passo(self) -> None:
        """Integra um intervalo. A demanda só varia uma vez por período físico."""
        self.aplicar_regras_automaticas()
        # A demanda é uma perturbação física. Leituras extras não sorteiam ruído.
        self.demanda = self.aleatorio.uniform(0.9, 1.1)
        self.atualizar_indicacoes()
        self.nivel = self.calcular_proximo_nivel(self.nivel, self.vazao_entrada, self.vazao_saida)
        self.passos += 1
        self.verificar_protecoes()
        self.atualizar_indicacoes()

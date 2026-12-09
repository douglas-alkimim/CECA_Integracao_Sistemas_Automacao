"""Regras de alarme e de ciência da estação TQ-100."""
from dataclasses import replace
from Domains.Operacao.DTOs.dados import Alarme
from Domains.Operacao.Tools.AvaliacaoAlarmes import AvaliacaoAlarmes


class DetectorAlarmes(AvaliacaoAlarmes):
    """Transforma a última ocorrência de cada causa em uma nova projeção."""

    @staticmethod
    def _transicao(projecao, chave, texto, prioridade, ativa, instante):
        """Preserva o instante de entrada e exige nova ciência após reincidência.

        Args:
            projecao: Coleção de ocorrências que será atualizada nesta sessão.
            chave: Identificador estável do alarme processado.
            texto: Texto exibido ao operador.
            prioridade: Nível de prioridade operacional do alarme.
            ativa: Indica se a condição de alarme está presente na amostra.
            instante: Instante com informação de fuso.
        """
        alarme = projecao.get(chave)
        if ativa:
            if alarme is None or not alarme.ativo:
                projecao[chave] = Alarme(texto, prioridade, instante)
        elif alarme is not None:
            if alarme.reconhecido:
                del projecao[chave]
            else:
                projecao[chave] = replace(alarme, ativo=False)

    def avaliar(self, anteriores, leitura, qualidade, pausada, agora):
        """Atualiza alarmes de processo somente quando a qualidade for boa.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.
            leitura: Última medição válida disponível para a sessão.
            qualidade: Situação de comunicação calculada pela IHM.
            pausada: Indica que a sessão está com a aquisição suspensa.
            agora: Instante de referência para avaliar a agenda ou a idade dos dados.

        Returns:
            Ocorrências projetadas a partir da sessão e das condições presentes.
        """
        projecao = anteriores.copy()
        perda = qualidade == "Falha de aquisição" or (qualidade == "Vencida" and not pausada)
        self._transicao(projecao, "aquisicao", "Aquisição · comunicação indisponível", 1, perda, agora)
        if qualidade != "Boa" or leitura is None:
            return projecao
        m = leitura
        for chave, texto, prioridade, ativa in (
            ("nivel_alto", "LT-101 · nível muito alto (≥ 90 %)", 1, m.nivel >= 90),
            ("nivel_baixo", "LT-101 · nível baixo (< 20 %)", 2, m.nivel < 20),
            ("pressao_alta", "PT-101 · pressão alta (> 4,5 bar)", 2, m.pressao_recalque > 4.5),
            ("trip_nivel", "TQ-100 · proteção de nível ativa", 1, m.trip_nivel),
            ("trip_pressao", "PT-101 · proteção de pressão retida", 1, m.trip_pressao),
            ("desvio", "LT-101 / LIC-101.SP · desvio acima de 20 pontos", 2, abs(m.nivel - m.setpoint_nivel) > 20),
        ):
            self._transicao(projecao, chave, texto, prioridade, ativa, m.instante)
        return projecao

    def reconhecer(self, anteriores):
        """Conclui normalizados e mantém os ativos como reconhecidos.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.

        Returns:
            Projeção de ocorrências após a ciência do operador.
        """
        return {k: replace(a, reconhecido=True) for k,a in anteriores.items() if a.ativo}


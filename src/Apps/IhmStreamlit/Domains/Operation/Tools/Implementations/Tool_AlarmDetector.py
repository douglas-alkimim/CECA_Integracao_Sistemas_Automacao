"""Regras de alarme e de ciência da estação TQ-100."""

from dataclasses import replace

from Domains.Operation.DTOs.DTO_Alarm import DTO_Alarm
from Domains.Operation.Tools.InterTool_AlarmEvaluation import InterTool_AlarmEvaluation


class Tool_AlarmDetector(InterTool_AlarmEvaluation):
    """Transforma a última ocorrência de cada causa em uma nova projeção."""

    @staticmethod
    def _transicao(projecao, chave, dados, ativa, instante, foto):
        """Preserva o instante de entrada e o reconhecimento durante a condição.

        Args:
            projecao: Coleção de ocorrências que será atualizada nesta sessão.
            chave: Identificador estável do alarme processado.
            dados: Textos, limite e ação recomendada do alarme.
            ativa: Indica se a condição está presente na amostra.
            instante: Instante com informação de fuso.
            foto: Fotografia usada para calcular o valor atual.
        """
        alarme = projecao.get(chave)
        valor = foto(dados) if callable(foto) else foto
        if ativa:
            if alarme is None or not alarme.ativo:
                projecao[chave] = DTO_Alarm(
                    chave=chave,
                    texto=dados["texto"],
                    prioridade=dados["prioridade"],
                    inicio=instante,
                    tag=dados["tag"],
                    condicao=dados["condicao"],
                    valor=valor,
                    limite=dados["limite"],
                    unidade=dados.get("unidade", ""),
                    acao=dados["acao"],
                )
            else:
                projecao[chave] = replace(alarme, valor=valor)
        elif alarme is not None:
            if alarme.reconhecido:
                del projecao[chave]
            else:
                projecao[chave] = replace(alarme, ativo=False, valor=valor)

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
        perda = qualidade in ("Falha de aquisição", "Vencida", "Dado inválido") and not pausada
        self._transicao(
            projecao,
            "aquisicao",
            {
                "texto": "AQUISIÇÃO — Falha de comunicação",
                "prioridade": 1,
                "tag": "AQUISIÇÃO",
                "condicao": "Sem resposta válida do backend",
                "limite": "duas cadências sem leitura",
                "acao": "Verificar a API e a rede de interfaces.",
            },
            perda,
            agora,
            qualidade,
        )
        if qualidade != "Boa" or leitura is None:
            return projecao
        m = leitura
        condicoes = (
            (
                "nivel_alto",
                {
                    "texto": "LT-101 — Nível ≥ 90%",
                    "prioridade": 1,
                    "tag": "LT-101",
                    "condicao": "Nível ≥ 90%",
                    "limite": "≥ 90%",
                    "unidade": "%",
                    "acao": "Reduzir entrada e verificar a válvula de saída.",
                },
                m.nivel >= 90,
                f"{m.nivel:.1f}%",
            ),
            (
                "nivel_baixo",
                {
                    "texto": "LT-101 — Nível < 20%",
                    "prioridade": 2,
                    "tag": "LT-101",
                    "condicao": "Nível < 20%",
                    "limite": "< 20%",
                    "unidade": "%",
                    "acao": "Verificar bombas de entrada e a demanda de saída.",
                },
                m.nivel < 20,
                f"{m.nivel:.1f}%",
            ),
            (
                "pressao_alta",
                {
                    "texto": "PT-101 — Pressão > 4,5 bar",
                    "prioridade": 2,
                    "tag": "PT-101",
                    "condicao": "Pressão > 4,5 bar",
                    "limite": "> 4,5 bar",
                    "unidade": "bar",
                    "acao": "Verificar a bomba e a restrição na saída.",
                },
                m.pressao_recalque > 4.5,
                f"{m.pressao_recalque:.1f} bar",
            ),
            (
                "trip_nivel",
                {
                    "texto": "TQ-100 — Proteção de nível ativa",
                    "prioridade": 1,
                    "tag": "LT-101",
                    "condicao": "Intertravamento de nível ativo",
                    "limite": "≥ 95% para atuar; < 85% para liberar",
                    "unidade": "%",
                    "acao": "Restabelecer o nível seguro e verificar as bombas.",
                },
                bool(m.trip_nivel),
                f"{m.nivel:.1f}%",
            ),
            (
                "trip_pressao",
                {
                    "texto": "PT-101 — Proteção de pressão retida",
                    "prioridade": 1,
                    "tag": "PT-101",
                    "condicao": "Intertravamento de pressão ativo",
                    "limite": "> 5 bar para atuar",
                    "unidade": "bar",
                    "acao": "Aguardar a pressão normalizar e rearmar.",
                },
                bool(m.trip_pressao),
                f"{m.pressao_recalque:.1f} bar",
            ),
            (
                "desvio",
                {
                    "texto": "LT-101 — Desvio da referência > 20 p.p.",
                    "prioridade": 2,
                    "tag": "LIC-101.SP",
                    "condicao": "Desvio da referência > 20 p.p.",
                    "limite": "> 20 p.p.",
                    "unidade": "p.p.",
                    "acao": "Conferir a referência e a atuação automática.",
                },
                abs(m.nivel - m.setpoint_nivel) > 20,
                f"{abs(m.nivel - m.setpoint_nivel):.1f} p.p.",
            ),
        )
        for chave, dados, ativa, valor in condicoes:
            self._transicao(projecao, chave, dados, ativa, m.instante, valor)
        return projecao

    def reconhecer(self, anteriores):
        """Registra ciência e mantém visíveis as ocorrências ainda ativas.

        Args:
            anteriores: Ocorrências da sessão antes desta atualização.

        Returns:
            Projeção com as ocorrências ativas marcadas como reconhecidas.
        """
        return {k: replace(a, reconhecido=True) for k, a in anteriores.items() if a.ativo}

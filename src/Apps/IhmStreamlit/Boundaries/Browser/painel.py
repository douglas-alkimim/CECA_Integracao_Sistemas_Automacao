"""Boundary de operação que traduz interações, mantém a sessão e apresenta dados."""

import time
from datetime import datetime, timedelta, timezone
from html import escape
from uuid import uuid4

import streamlit as st

from Boundaries.Browser.coleta import agendar, recolher
from Boundaries.Browser.estado import Session
from Boundaries.Browser.graficos import ESTADOS, FUSO, TAGS, grade, indicador, numero, tendencia
from Boundaries.Browser.sinotico import svg_sinotico
from Composition.Composition_Operation import Composition_Operation
from Domains.Operation.DTOs.DTO_Request import DTO_Request
from Domains.Operation.DTOs.DTO_Result import DTO_Result

ESTILO = """
<style>
.block-container{max-width:1280px;padding:2.5rem 2rem 3rem}
.tq-cab{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;border-block:1px solid #bbc5c7;padding:13px 0;margin:6px 0 14px}
.tq-cab small,.tq-card small{display:block;font-size:.8rem;color:#43555c}
.tq-cab strong{display:block;font-size:1rem}
.tq-grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:12px}
.tq-tendencias{grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr))}
.tq-card{border:1px solid #bbc5c7;border-radius:5px;background:white;padding:12px 16px}
.tq-card b{display:block;font-size:1.2rem;margin:4px 0}
.tq-card svg{display:block;width:100%;font:11px sans-serif;fill:#203138}
.tq-al{padding:7px 9px;border-left:4px solid #8a5c06;background:#fcf6e9;margin-bottom:6px;font-size:.88rem}
.tq-al.p1{background:#fff0ef;border-color:#9c2330}
.tq-al.normalizado{background:#f1f4f4;border-color:#708386}
.tq-fluxo{max-width:800px}
</style>"""
RESULTADOS = {
    "confirmado": "Confirmado",
    "pendente": "Pedido em andamento",
    "incerto": "Resultado incerto",
    "recusado": "Recusado",
    "indisponivel": "Campo indisponível",
}
ROTULOS_ALVO = {
    "modo_automatico": "Modo HS-100",
    "bomba_1": "Bomba P-101",
    "bomba_2": "Bomba P-102",
    "valvula_saida": "Válvula XV-102",
    "setpoint_nivel": "Referência LIC-101.SP",
    "rearme": "Rearme de pressão",
}


def _svg(conteudo):
    """Renderiza SVG gerado a partir de números validados e rótulos locais.

    Args:
        conteudo: Marcação SVG produzida pela própria aplicação.
    """
    st.markdown(" ".join(conteudo.splitlines()), unsafe_allow_html=True)


def _interacao():
    """Marca um rerender de interação para que ele não dispare aquisição."""
    st.session_state.evento_ui = True


def _cabecalho(estado, agora):
    """Mostra origem e idade da última leitura e a agenda desta IHM.

    Args:
        estado: Projeção e agenda da sessão atual do operador.
        agora: Instante de referência para avaliar a agenda ou a idade dos dados.
    """
    leitura = estado.ultima
    qualidade = estado.qualidade(agora)
    instante = f"nº {leitura.id} · {leitura.instante.astimezone(FUSO):%H:%M:%S}" if leitura else "Sem amostra"
    idade = f"há {int(estado.idade(agora))} s" if leitura else "—"
    modo = ESTADOS["modo_automatico"][leitura.modo_automatico] if leitura else "—"
    itens = (
        ("Qualidade", qualidade),
        ("Última leitura", instante),
        ("Idade dos dados", idade),
        ("Modo lido", modo),
        ("Aquisição", "Pausada" if estado.pausada else f"A cada {estado.periodo} s"),
    )
    st.html(
        '<div class="tq-cab">'
        + "".join(f"<div><small>{rot}</small><strong>{escape(val)}</strong></div>" for rot, val in itens)
        + "</div>"
    )


def _alarmes(estado, operacao):
    """Apresenta alarmes pendentes com valor, limite, horário e ação.

    Args:
        estado: Projeção e agenda da sessão atual do operador.
        operacao: Caso público da IHM usado para as chamadas da sessão.
    """
    st.subheader("Alarmes")
    visiveis = list(estado.alarmes.values())
    if not visiveis:
        st.caption("Nenhum alarme pendente.")
        return
    pendentes = sum(not alarme.reconhecido for alarme in visiveis)
    for alarme in sorted(visiveis, key=lambda a: (not a.ativo, a.prioridade, a.inicio)):
        marca = "P1 · Alta" if alarme.prioridade == 1 else "P2 · Média"
        classe = f"p{alarme.prioridade}" if alarme.ativo else "normalizado"
        situacao = "Ativo" if alarme.ativo else "Normalizado"
        situacao += " · reconhecido" if alarme.reconhecido else " · aguardando reconhecimento"
        st.html(
            f'<div class="tq-al {classe}"><strong>{marca} · {escape(alarme.tag)}</strong> — '
            f"{escape(alarme.condicao)} · {situacao}<br><b>Último valor válido:</b> {escape(alarme.valor)} · "
            f"<b>Limite:</b> {escape(alarme.limite)}<br><b>Entrada:</b> "
            f"{alarme.inicio.astimezone(FUSO):%H:%M:%S}<br><b>Ação:</b> {escape(alarme.acao)}</div>"
        )
    if pendentes and st.button("Reconhecer alarmes", on_click=_interacao):
        estado.alarmes = operacao.reconhecer(estado.alarmes)
        st.rerun()


def _limites():
    """Mostra a matriz explícita de limites usada pelas duas IHMs."""
    st.subheader("Limites de alarme")
    st.markdown(
        "- **Nível:** ≥ 90% (alto) e < 20% (baixo); proteção em ≥ 95% e liberação em < 85%.\n"
        "- **Pressão:** > 4,5 bar (alto); rearme bloqueado acima de 5 bar.\n"
        "- **Desvio:** referência LIC-101.SP com diferença > 20 p.p."
    )


def _controles(estado, operacao, agora):
    """Expõe pedidos industriais e preserva a diferença entre pedido e leitura.

    Args:
        estado: Projeção e agenda da sessão atual do operador.
        operacao: Caso público da IHM usado para as chamadas da sessão.
        agora: Instante de referência para avaliar a agenda ou a idade dos dados.
    """
    st.subheader("Comandar")
    opcoes = {
        "Modo HS-100": "modo_automatico",
        "Bomba P-101": "bomba_1",
        "Bomba P-102": "bomba_2",
        "Válvula XV-102": "valvula_saida",
        "Referência LIC-101.SP": "setpoint_nivel",
        "Rearme de pressão": "rearme",
    }
    alvo = opcoes[st.selectbox("Equipamento ou ação", list(opcoes), key="alvo", on_change=_interacao)]
    leitura = estado.ultima
    if alvo == "setpoint_nivel":
        valor = st.number_input(
            "Referência solicitada (%)", 20.0, 90.0, 60.0, step=0.1, format="%.1f", on_change=_interacao
        )
    elif alvo == "rearme":
        valor = 1
        st.caption("Rearmar a proteção de pressão retida.")
    else:
        estados = ESTADOS[alvo]
        escolha = st.radio(
            "Estado solicitado", estados, horizontal=True, key="valor_" + alvo, on_change=_interacao
        )
        valor = estados.index(escolha)
    motivo = operacao.bloqueio(estado.qualidade(agora), leitura, alvo, valor)
    if motivo:
        st.caption(motivo)
    ocupada = (
        estado.enviar_pedido or estado.consultar_pedido or estado.tipo_trabalho in ("envio", "conciliacao")
    )
    if st.button("Enviar pedido", disabled=bool(motivo) or ocupada, on_click=_interacao, type="primary"):
        estado.pedido = DTO_Request(str(uuid4()), alvo, round(valor, 1))
        estado.aviso_consulta = ""
        estado.retorno = DTO_Result(
            estado.pedido.intencao, alvo, valor, "pendente", None, "Aguardando confirmação da supervisão."
        )
        estado.enviar_pedido = True
        agendar(estado, operacao, False, time.monotonic())
    envio_em_curso = estado.enviar_pedido or estado.tipo_trabalho == "envio"
    if envio_em_curso:
        st.info("Pedido em andamento — aguardando resposta da supervisão.")
    retorno = estado.retorno
    if retorno and retorno.resultado in ("incerto", "pendente") and not envio_em_curso:
        if st.button(
            "Consultar andamento",
            on_click=_interacao,
            disabled=estado.consultar_pedido or estado.tipo_trabalho == "conciliacao",
        ):
            estado.consultar_pedido = True
            agendar(estado, operacao, False, time.monotonic())
        if estado.aviso_consulta:
            st.warning(estado.aviso_consulta)
    if retorno:
        st.write(f"**{RESULTADOS[retorno.resultado]}** · {ROTULOS_ALVO.get(retorno.alvo, retorno.alvo)}")
        pedido = numero(retorno.solicitado)
        campo = numero(retorno.confirmado) if retorno.confirmado is not None else "—"
        if retorno.alvo in ESTADOS:
            pedido = ESTADOS[retorno.alvo][int(retorno.solicitado)]
            if retorno.confirmado is not None:
                campo = ESTADOS[retorno.alvo][int(retorno.confirmado)]
        st.caption(f"Pedido {pedido} · Retorno de campo {campo}")
        st.text(retorno.descricao)
        horario = (
            datetime.fromisoformat(retorno.instante).astimezone(FUSO).strftime("%H:%M:%S")
            if retorno.instante
            else "—"
        )
        st.caption(f"Horário do registro · {horario}")


def apresentar():
    """Constrói a tela da sessão e agenda coletas independentes de interações."""
    composicao = Composition_Operation()
    operacao = composicao.operacao
    nova = "tq" not in st.session_state
    if nova:
        st.session_state.tq = Session(periodo=operacao.periodo_inicial)
    estado = st.session_state.tq
    st.html(ESTILO)
    st.title("Estação de nível · TQ-100")
    area, cadencia, pausa = st.columns([2, 1, 1])
    vista = area.radio(
        "Área de operação", ["Supervisão", "Tendências"], horizontal=True, on_change=_interacao
    )
    periodo = cadencia.selectbox(
        "Período de aquisição",
        [1, 2, 5, 10],
        index=[1, 2, 5, 10].index(operacao.periodo_inicial),
        format_func=lambda v: f"{v} s",
        on_change=_interacao,
    )
    pausada = pausa.toggle("Pausar aquisição", on_change=_interacao)
    estado.programar(time.monotonic(), periodo, pausada)
    # O primeiro render após eventos da página só repinta. Vencimentos seguintes
    # vêm do relógio monotônico do fragmento e nunca compensam períodos perdidos.
    primeiro_render = True

    @st.fragment(run_every=0.5)
    def quadro():
        """Recolhe trabalhos concluídos e desenha a vista escolhida na sessão."""
        nonlocal primeiro_render
        visual = st.session_state.pop("evento_ui", False)
        disparo = not visual and (nova or not primeiro_render)
        primeiro_render = False
        recolher(estado)
        agendar(estado, operacao, disparo, time.monotonic())
        agora = datetime.now(timezone.utc)
        estado.alarmes = operacao.avaliar_alarmes(
            estado.alarmes, estado.ultima, estado.qualidade(agora), estado.pausada, agora
        )
        _cabecalho(estado, agora)
        # O aparecimento de um alarme não deve desmontar os seletores em uso.
        with st.container():
            _alarmes(estado, operacao)
        if vista == "Tendências":
            st.subheader("Tendências de processo")
            janelas = {"120 amostras": 0, "1 min": 1, "5 min": 5}
            escolha = st.radio("Janela até a última amostra", list(janelas), horizontal=True, on_change=_interacao)
            if st.button("Consultar histórico", on_click=_interacao):
                estado.consultar_historico = estado.tipo_trabalho != "historico"
                agendar(estado, operacao, False, time.monotonic())
            if estado.falha_historico:
                st.warning("Histórico indisponível.")
            elif not estado.historico:
                st.info("Sem amostras no intervalo.")
            else:
                # A janela termina no dado mais recente, mesmo quando a fonte está pausada.
                serie = estado.historico
                fim = serie[-1].instante.astimezone(FUSO)
                if janelas[escolha]:
                    limite = fim - timedelta(minutes=janelas[escolha])
                    serie = tuple(amostra for amostra in serie if amostra.instante >= limite)
                inicio = serie[0].instante.astimezone(FUSO)
                st.caption(
                    f"{len(serie)} amostras · {inicio:%d/%m/%Y %H:%M:%S} a {fim:%d/%m/%Y %H:%M:%S} UTC−03"
                )
                _svg(
                    grade(
                        (tendencia(t, serie, estado.lacunas, estado.periodo) for t in TAGS),
                        historico=True,
                        minutos=janelas[escolha],
                    )
                )
            return
        aviso = st.empty()
        if estado.qualidade(agora) != "Boa":
            aviso.warning(f"{estado.qualidade(agora)} · comandos dependentes da leitura estão bloqueados.")
        with st.expander("Referências de alarme"):
            _limites()
        fluxo, comando = st.columns([2, 1])
        with fluxo:
            st.subheader("Fluxo do processo")
            if estado.ultima:
                marcas = {}
                for ident, chave in (
                    ("nivel_alto", "nivel"),
                    ("nivel_baixo", "nivel"),
                    ("pressao_alta", "pressao_recalque"),
                ):
                    alarme = estado.alarmes.get(ident)
                    if alarme and alarme.ativo:
                        marcas[chave] = "alta" if alarme.prioridade == 1 else "media"
                _svg('<div class="tq-fluxo">' + svg_sinotico(estado.ultima, marcas) + "</div>")
            else:
                st.info("Sem amostra para apresentar o processo.")
        with comando:
            _controles(estado, operacao, agora)
        st.subheader(
            "Indicadores atuais" if estado.qualidade(agora) == "Boa" else "Últimos indicadores válidos"
        )
        if estado.ultima:
            _svg(grade(indicador(t, estado.ultima) for t in TAGS))

    quadro()

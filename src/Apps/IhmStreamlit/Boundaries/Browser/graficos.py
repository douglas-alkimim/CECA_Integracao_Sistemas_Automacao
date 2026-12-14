"""Indicadores escalares e tendências vetoriais para apresentação de processo."""
from html import escape
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")


TAGS = (
    ("nivel", "LT-101", "Nível do tanque", "%", 0, 100),
    ("vazao_entrada", "FT-101", "Vazão de entrada", "m³/h", 0, 25),
    ("vazao_saida", "FT-102", "Vazão de saída", "m³/h", 0, 25),
    ("pressao_recalque", "PT-101", "Pressão de recalque", "bar", 0, 8),
    ("setpoint_nivel", "LIC-101.SP", "Referência de nível", "%", 20, 90),
    ("bomba_1", "P-101", "Bomba principal", "", 0, 1),
    ("bomba_2", "P-102", "Bomba reserva", "", 0, 1),
    ("valvula_saida", "XV-102", "Válvula de saída", "", 0, 1),
    ("modo_automatico", "HS-100", "Modo da estação", "", 0, 1),
)
ESTADOS = {"bomba_1": ("Desligada", "Ligada"), "bomba_2": ("Desligada", "Ligada"),
           "valvula_saida": ("Fechada", "Aberta"), "modo_automatico": ("Manual", "Automático")}
LIMITES = {"nivel": (20, 90), "pressao_recalque": (4.5, 5)}


def numero(valor):
    """Formata a precisão de apresentação em português.

    Args:
        valor: Grandeza numérica a formatar para a apresentação brasileira.

    Returns:
        Número formatado com vírgula decimal para leitura na tela.
    """
    return f"{valor:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def legenda(chave, valor, unidade):
    """Retorna um estado operacional ou uma grandeza com unidade.

    Args:
        chave: Chave do catálogo usada para distinguir valor contínuo e estado.
        valor: Grandeza de engenharia ou estado binário da medição.
        unidade: Unidade de engenharia que acompanha o valor apresentado.

    Returns:
        Estado nominal ou grandeza com unidade de engenharia.
    """
    if chave in ESTADOS:
        return ESTADOS[chave][int(valor)]
    return f"{numero(valor)} {unidade}"


def indicador(tag, medicao):
    """Renderiza posição na escala real ou forma distinta para os dois estados.

    Args:
        tag: Identificação da variável na representação.
        medicao: Fotografia válida usada para compor a indicação.

    Returns:
        Cartão HTML com indicação gráfica e valor atual do tag.
    """
    chave, sigla, nome, unidade, minimo, maximo = tag
    valor = getattr(medicao, chave)
    texto = legenda(chave, valor, unidade)
    escala = f"{minimo} — {maximo} {unidade}" if unidade else " / ".join(ESTADOS[chave])
    if unidade:
        comp = 180 * (valor - minimo) / (maximo - minimo)
        grafico = f'<rect x="8" y="8" width="180" height="12" rx="2" fill="#dfe3e4"/><rect x="8" y="8" width="{comp:.2f}" height="12" fill="#495d65"/>'
        for limite in LIMITES.get(chave, ()):
            x = 8 + 180 * (limite - minimo) / (maximo - minimo)
            grafico += f'<path d="M{x} 5v18" stroke="#30383a" stroke-dasharray="2 1"><title>Limite {numero(limite)} {unidade}</title></path>'
    else:
        grafico = ('<circle cx="16" cy="14" r="9" fill="#465861"/>' if valor
                   else '<rect x="7" y="5" width="18" height="18" fill="white" stroke="#465861" stroke-width="2"/>')
    return f'<div class="tq-card" data-indicador="{chave}"><small>{sigla} · {nome}</small><b>{texto}</b><svg viewBox="0 0 196 28" role="img" aria-label="{sigla}, {texto}">{grafico}</svg><small>{escala}</small></div>'


def tendencia(tag, serie, lacunas, periodo=5):
    """Desenha a série pelo tempo real, com patamares, amostras e lacunas.

    Args:
        tag: Metadados visuais da grandeza.
        serie: Medições na ordem de aquisição.
        periodo: Cadência em segundos para detectar intervalos sem dados.
        lacunas: Intervalos de comunicação perdida observados nesta sessão.

    Returns:
        Cartão HTML com a série, escala e identificação da variável.
    """
    chave, sigla, nome, unidade, minimo, maximo = tag
    primeira, ultima = serie[0].instante, serie[-1].instante
    duracao = max((ultima - primeira).total_seconds(), 0.001)
    discreta = chave in ESTADOS
    patamar = discreta or chave == "setpoint_nivel"
    comando = ""
    pontos = []
    anterior = None
    for amostra in serie:
        x = 65 + 248 * (amostra.instante - primeira).total_seconds() / duracao
        valor = getattr(amostra, chave)
        y = 85 - 60 * (valor - minimo) / (maximo - minimo)
        salto = anterior is None or (amostra.instante - anterior).total_seconds() > 2 * periodo or any(anterior < fim and amostra.instante >= fim and anterior <= inicio for inicio, fim in lacunas)
        if salto:
            comando += f"M{x:.2f} {y:.2f}"
        else:
            comando += f"H{x:.2f}V{y:.2f}" if patamar else f"L{x:.2f} {y:.2f}"
        rotulo = escape(f"{amostra.instante.astimezone(FUSO).isoformat()} · {legenda(chave, valor, unidade)}")
        pontos.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2" fill="#344f60"><title>{rotulo}</title></circle>')
        anterior = amostra.instante
    ybaixo, yalto = ESTADOS[chave] if discreta else (str(minimo), str(maximo))
    eixo = f'<path d="M65 22v63h250" fill="none" stroke="#a7b4b8"/><text x="58" y="28" text-anchor="end">{yalto}</text><text x="58" y="89" text-anchor="end">{ybaixo}</text>'
    horas = f'<text x="65" y="108">{primeira.astimezone(FUSO):%H:%M:%S}</text><text x="314" y="108" text-anchor="end">{ultima.astimezone(FUSO):%H:%M:%S}</text>'
    return (f'<div class="tq-card" data-tendencia="{chave}"><small>{sigla} · {nome}</small><b>{legenda(chave, getattr(serie[-1], chave), unidade)}</b>'
            f'<svg viewBox="0 0 330 115" role="img" aria-label="{sigla}, tendência, {len(serie)} amostras">{eixo}{horas}'
            f'<path d="{comando}" fill="none" stroke="#344f60" stroke-width="2"/>{"".join(pontos)}</svg></div>')


def grade(cartoes, historico=False, minutos=0):
    """Distribui cartões conforme a largura disponível no dispositivo.

    Args:
        cartoes: Fragmentos HTML de indicadores ou tendências na ordem da tela.
        historico: Indica que os cartões representam tendências da série.
        minutos: Janela da tendência ou zero para exibir todas as amostras recebidas.

    Returns:
        HTML dos cartões na grade da vista escolhida.
    """
    classe = "tq-grade tq-tendencias" if historico else "tq-grade"
    return f'<div class="{classe}" data-minutos="{minutos}">' + "".join(cartoes) + "</div>"

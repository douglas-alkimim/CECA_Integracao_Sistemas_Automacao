"""Sinótico de processo adaptado do projeto de nível original."""

COR_TEXTO = "#1e1e1e"
COR_ALARME_ALTA = "#9c2330"
COR_ALARME_MEDIA = "#b77d10"


def svg_sinotico(medicao, alarmados):
    """Monta o SVG da planta. `alarmados` = {variavel: 'alta'|'media'}.

    Args:
        medicao: Fotografia válida usada para compor a indicação.
        alarmados: Prioridade de alarme por variável do sinótico.

    Returns:
        Marcação SVG do tanque, instrumentos e atuadores.
    """

    def equip(ligado):          # cheio = ligado, vazado = desligado
        """Seleciona o preenchimento visual para o estado efetivo.

        Args:
            ligado: Estado binário de funcionamento do equipamento.

        Returns:
            Cor de preenchimento que distingue os dois estados do equipamento.
        """
        return "#454545" if ligado else "#f4f4f4"

    def caixa(x, y, var, texto, w=104):
        """Compõe o texto de medição e sua borda de alarme.

        Args:
            x: Coordenada horizontal no desenho SVG.
            y: Coordenada vertical no desenho SVG.
            var: Chave da variável usada para selecionar sua prioridade visual.
            texto: Texto exibido ao operador.
            w: Largura da caixa na escala do SVG.

        Returns:
            Trecho SVG da caixa de valor com a indicação de prioridade.
        """
        pr = alarmados.get(var)
        borda = {"alta": COR_ALARME_ALTA, "media": COR_ALARME_MEDIA}.get(pr, "#7a7a7a")
        esp = 3 if pr else 1
        marca = ""
        if pr == "alta":
            marca = f'<path d="M{x+12} {y+5} l8 9 l-8 9 l-8 -9 z" fill="{COR_ALARME_ALTA}" stroke="#000"/>'
        elif pr == "media":
            marca = f'<path d="M{x+12} {y+5} l9 17 h-18 z" fill="{COR_ALARME_MEDIA}" stroke="#000"/>'
        return (f'<rect x="{x}" y="{y}" width="{w}" height="28" fill="#fff" stroke="{borda}" stroke-width="{esp}"/>'
                f'{marca}<text x="{x+w-8}" y="{y+19}" text-anchor="end" class="v">{texto}</text>')

    def bolha(x, y, l1, l2):
        """Desenha o símbolo circular e o tag de um instrumento.

        Args:
            x: Coordenada horizontal no desenho SVG.
            y: Coordenada vertical no desenho SVG.
            l1: Primeira linha do identificador de instrumento.
            l2: Segunda linha do identificador de instrumento.

        Returns:
            Trecho SVG do instrumento com seu identificador em duas linhas.
        """
        return (f'<circle cx="{x}" cy="{y}" r="17" fill="#f4f4f4" stroke="#3a3a3a" stroke-width="1.5"/>'
                f'<line x1="{x-17}" y1="{y}" x2="{x+17}" y2="{y}" stroke="#3a3a3a"/>'
                f'<text x="{x}" y="{y-3}" class="b">{l1}</text><text x="{x}" y="{y+12}" class="b">{l2}</text>')

    def bomba(x, y, ligada, tag):
        """Desenha o símbolo da bomba na posição especificada.

        Args:
            x: Coordenada horizontal no desenho SVG.
            y: Coordenada vertical no desenho SVG.
            ligada: Estado efetivo da bomba.
            tag: Identificação da variável na representação.

        Returns:
            Trecho SVG da bomba com símbolo e tag.
        """
        return (f'<circle cx="{x}" cy="{y}" r="22" fill="{equip(ligada)}" stroke="#3a3a3a" stroke-width="2"/>'
                f'<path d="M{x-10} {y-14} L{x+16} {y} L{x-10} {y+14}" fill="none" '
                f'stroke="{"#fff" if ligada else "#3a3a3a"}" stroke-width="2"/>'
                f'<text x="{x}" y="{y+40}" class="t" text-anchor="middle">{tag}</text>'
                f'<text x="{x}" y="{y+54}" class="e" text-anchor="middle">{"LIGADA" if ligada else "DESLIGADA"}</text>')

    # Tanque: retângulo de 140 a 380 em y (240 px = 100 %)
    altura = 240 * max(0, min(100, medicao.nivel)) / 100
    y_liq = 380 - altura
    y_sp = 380 - 240 * medicao.setpoint_nivel / 100
    v = medicao.valvula_saida
    trip = []
    if medicao.trip_nivel:
        trip.append("INTERTRAVAMENTO: NÍVEL MUITO ALTO")
    if medicao.trip_pressao:
        trip.append("INTERTRAVAMENTO: PRESSÃO ALTA – REARME NECESSÁRIO")
    faixa_trip = "".join(
        f'<rect x="250" y="{8+i*30}" width="440" height="24" fill="{COR_ALARME_ALTA}"/>'
        f'<text x="470" y="{25+i*30}" text-anchor="middle" fill="#fff" font-weight="700" font-size="12">{t}</text>'
        for i, t in enumerate(trip))
    faixa_manual = ("" if medicao.modo_automatico else
                    '<rect x="20" y="8" width="210" height="24" fill="#5a5a5a"/>'
                    '<text x="125" y="25" text-anchor="middle" fill="#fff" font-size="12" font-weight="600">'
                    'MODO MANUAL</text>')

    return f"""
<svg viewBox="0 0 860 440" width="100%" role="img" aria-label="Sinótico do TQ-100" style="background:#efefef;border:1px solid #b5b5b5" xmlns="http://www.w3.org/2000/svg">
<style>
 .v {{ font: 15px Consolas, monospace; fill: {COR_TEXTO}; }}
 .b {{ font: 600 10px Arial; text-anchor: middle; fill: {COR_TEXTO}; }}
 .t {{ font: 600 12px Arial; fill: {COR_TEXTO}; }}
 .e {{ font: 600 11px Arial; fill: #575757; }}
 .p {{ stroke: #8a8a8a; stroke-width: 5; fill: none; }}
</style>
{faixa_manual}{faixa_trip}
<!-- poço / reservatório inferior -->
<rect x="20" y="365" width="120" height="45" fill="#d0d0d0" stroke="#6f6f6f" stroke-width="2"/>
<text x="80" y="428" class="e" text-anchor="middle">POÇO</text>
<!-- sucção e recalque: duas bombas em paralelo -->
<path class="p" d="M60 365 V190 H120"/><path class="p" d="M60 300 H120"/>
<path class="p" d="M164 190 H210"/><path class="p" d="M164 300 H210 V110 H505 V140"/>
{bomba(142, 190, medicao.bomba_1, "P-101")}
{bomba(142, 300, medicao.bomba_2, "P-102")}
<!-- instrumentos da linha de recalque -->
<line x1="300" y1="110" x2="300" y2="78" stroke="#8a8a8a" stroke-dasharray="4 3"/>
{bolha(300, 60, "FT", "101")}{caixa(322, 46, "vazao_entrada", f'{medicao.vazao_entrada:.1f} m³/h', 118)}
<line x1="210" y1="160" x2="250" y2="160" stroke="#8a8a8a" stroke-dasharray="4 3"/>
{bolha(268, 160, "PT", "101")}{caixa(290, 146, "pressao_recalque", f'{medicao.pressao_recalque:.2f} bar', 110)}
<!-- tanque TQ-100 -->
<rect x="420" y="140" width="170" height="240" fill="#f7f7f7" stroke="#3a3a3a" stroke-width="2.5"/>
<rect x="422" y="{y_liq:.1f}" width="166" height="{altura:.1f}" fill="#9e9e9e"/>
<line x1="412" y1="{y_sp:.1f}" x2="598" y2="{y_sp:.1f}" stroke="#1e1e1e" stroke-width="1.5" stroke-dasharray="6 4"/>
<text x="602" y="{y_sp+4:.1f}" class="e">SP {medicao.setpoint_nivel:.1f}%</text>
<text x="430" y="160" class="t">TQ-100</text>
<!-- transmissor de nível -->
<line x1="590" y1="200" x2="650" y2="200" stroke="#8a8a8a" stroke-dasharray="4 3"/>
{bolha(668, 200, "LT", "101")}{caixa(690, 186, "nivel", f'{medicao.nivel:.1f} %', 96)}
<!-- saída: válvula + medidor -->
<path class="p" d="M505 380 V410 H840"/>
<path d="M620 398 L648 422 L648 398 L620 422 Z" fill="{equip(v)}" stroke="#3a3a3a" stroke-width="2"/>
<text x="634" y="390" class="t" text-anchor="middle">XV-102</text>
<text x="660" y="434" class="e">{"ABERTA" if v else "FECHADA"}</text>
<line x1="760" y1="410" x2="760" y2="318" stroke="#8a8a8a" stroke-dasharray="4 3"/>
{bolha(760, 300, "FT", "102")}{caixa(712, 248, "vazao_saida", f'{medicao.vazao_saida:.1f} m³/h', 118)}
<text x="836" y="400" class="e" text-anchor="end">CONSUMO →</text>
</svg>"""

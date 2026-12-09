/** Grandezas e convenções gráficas da tela local. */
export const tags = [
  ["nivel", "LT-101", "Nível do tanque", "%", 0, 100],
  ["vazao_entrada", "FT-101", "Vazão de entrada", "m³/h", 0, 25],
  ["vazao_saida", "FT-102", "Vazão de saída", "m³/h", 0, 25],
  ["pressao_recalque", "PT-101", "Pressão de recalque", "bar", 0, 8],
  ["setpoint_nivel", "LIC-101.SP", "Referência", "%", 20, 90],
  ["bomba_1", "P-101", "Bomba principal", "", 0, 1, ["Desligada", "Ligada"]],
  ["bomba_2", "P-102", "Bomba reserva", "", 0, 1, ["Desligada", "Ligada"]],
  [
    "valvula_saida",
    "XV-102",
    "Válvula de saída",
    "",
    0,
    1,
    ["Fechada", "Aberta"],
  ],
  [
    "modo_automatico",
    "HS-100",
    "Modo de operação",
    "",
    0,
    1,
    ["Manual", "Automático"],
  ],
];
export const numero = (n) =>
  new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 }).format(n);
export const hora = (iso) =>
  new Date(iso).toLocaleTimeString("pt-BR", { timeZone: "America/Sao_Paulo" });
export function indicadores(foto) {
  return tags
    .map(([k, tag, nome, u, min, max, estados]) => {
      const v = foto?.[k],
        valido = typeof v === "number";
      const grafico = !valido
        ? "Sem amostra"
        : estados
          ? '<span class="estado">' + (v ? "● " : "○ ") + estados[v] + "</span>"
          : '<meter aria-label="' +
            tag +
            '" min="' +
            min +
            '" max="' +
            max +
            '" value="' +
            v +
            '"></meter><div class="escala"><span>' +
            min +
            " " +
            u +
            "</span><span>" +
            max +
            " " +
            u +
            "</span></div>";
      return (
        '<article class="cartao" data-atual="' +
        k +
        '"><span class="tag">' +
        tag +
        "</span> " +
        nome +
        "<strong>" +
        (valido ? numero(v) + " " + u : "—") +
        "</strong>" +
        grafico +
        "</article>"
      );
    })
    .join("");
}
export function tendencias(linhas, periodo) {
  if (!linhas.length) return "";
  const t0 = Date.parse(linhas[0].instante),
    t1 = Date.parse(linhas.at(-1).instante);
  return tags
    .map(([k, tag, nome, u, min, max, estados]) => {
      const degrau = Boolean(estados) || k === "setpoint_nivel";
      const escala = (v) =>
        91 - (68 * (Math.max(min, Math.min(max, v)) - min)) / (max - min);
      let anterior = null,
        segmentos = "",
        pontos = "";
      for (const linha of linhas) {
        const t = Date.parse(linha.instante),
          valor = linha[k];
        if (!Number.isFinite(t) || !Number.isFinite(valor)) {
          anterior = null;
          continue;
        }
        const x = t1 === t0 ? 150 : 36 + (241 * (t - t0)) / (t1 - t0),
          y = escala(valor);
        if (anterior === null || t - anterior > 2 * periodo)
          segmentos += "M" + x + "," + y;
        else segmentos += degrau ? "H" + x + "V" + y : " L" + x + "," + y;
        pontos += '<circle cx="' + x + '" cy="' + y + '" r="1.7"/>';
        anterior = t;
      }
      const limites =
        k === "nivel" ? [20, 90] : k === "pressao_recalque" ? [4.5] : [];
      const linhasAlarme = limites
        .map(
          (v) =>
            '<path class="alarme" d="M36 ' +
            escala(v) +
            'H277"><title>Limite ' +
            v +
            " " +
            u +
            "</title></path>",
        )
        .join("");
      const legenda = estados ? estados.join(" / ") : u;
      return (
        '<article class="grafico" data-tendencia="' +
        k +
        '"><h3>' +
        tag +
        " · " +
        nome +
        "</h3><small>" +
        legenda +
        '</small><svg viewBox="0 0 296 110" role="img" aria-label="' +
        tag +
        ' · trajetória"><text x="2" y="25">' +
        max +
        '</text><text x="2" y="95">' +
        min +
        '</text><path class="regua" d="M36 23V91H277"/>' +
        linhasAlarme +
        '<path d="' +
        segmentos +
        '"/>' +
        pontos +
        '<text x="35" y="106">' +
        hora(t0) +
        '</text><text x="238" y="106">' +
        hora(t1) +
        "</text></svg></article>"
      );
    })
    .join("");
}

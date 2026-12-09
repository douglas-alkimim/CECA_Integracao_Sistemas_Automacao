/** Reconhecimento e normalização preservados por ocorrência e sessão de operador. */
const condicoes = [
  ["nivel_alto", 1, "LT-101 · Nível ≥ 90%", (f) => f.nivel >= 90],
  ["nivel_baixo", 2, "LT-101 · Nível < 20%", (f) => f.nivel < 20],
  ["pressao", 2, "PT-101 · Pressão > 4,5 bar", (f) => f.pressao_recalque > 4.5],
  ["trip_n", 1, "LT-101 · Proteção de nível", (f) => !!f.trip_nivel],
  ["trip_p", 1, "PT-101 · Proteção de pressão", (f) => !!f.trip_pressao],
  [
    "desvio",
    2,
    "LT-101 · Desvio da referência > 20 p.p.",
    (f) => Math.abs(f.nivel - f.setpoint_nivel) > 20,
  ],
];
function atualizar(itens, chave, prioridade, nome, ativa, instante) {
  const anterior = itens[chave];
  if (ativa && !anterior?.ativa)
    itens[chave] = {
      chave,
      prioridade,
      nome,
      ativa: true,
      ack: false,
      instante,
    };
  else if (!ativa && anterior) {
    anterior.ativa = false;
    if (anterior.ack) delete itens[chave];
  }
}
export function projetar(itens, estado, foto) {
  atualizar(
    itens,
    "comunicacao",
    1,
    "Aquisição · Falha de comunicação",
    ["Falha", "Vencida"].includes(estado),
    Date.now(),
  );
  if (estado === "Boa" && foto)
    for (const [chave, p, nome, detectar] of condicoes)
      atualizar(
        itens,
        chave,
        p,
        nome,
        detectar(foto),
        Date.parse(foto.instante),
      );
}
export function lista(itens) {
  return (
    Object.values(itens)
      .sort((a, b) => a.prioridade - b.prioridade || b.instante - a.instante)
      .map(
        (a) =>
          '<li><span class="p' +
          a.prioridade +
          '">' +
          (a.prioridade === 1 ? "◆ P1 · Alta" : "▲ P2 · Média") +
          "</span> " +
          a.nome +
          " · " +
          (a.ativa ? "Ativa" : "Normalizada") +
          " · " +
          (a.ack ? "reconhecida" : "pendente") +
          " · " +
          new Date(a.instante).toLocaleTimeString("pt-BR", {
            timeZone: "America/Sao_Paulo",
          }) +
          (a.ack
            ? ""
            : ' <button data-ack="' + a.chave + '">Reconhecer</button>') +
          "</li>",
      )
      .join("") || "<li>Sem ocorrências pendentes.</li>"
  );
}

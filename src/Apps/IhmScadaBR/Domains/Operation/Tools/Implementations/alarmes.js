/** Alarmes operacionais com valor, limite, horário e ação recomendada. */
const condicoes = [
  {
    chave: "nivel_alto",
    prioridade: 1,
    tag: "LT-101",
    nome: "Nível alto",
    condicao: "Nível ≥ 90%",
    limite: "≥ 90%",
    valor: (f) => `${f.nivel.toFixed(1)}%`,
    acao: "Reduzir entrada e verificar a válvula de saída.",
    detectar: (f) => f.nivel >= 90,
  },
  {
    chave: "nivel_baixo",
    prioridade: 2,
    tag: "LT-101",
    nome: "Nível baixo",
    condicao: "Nível < 20%",
    limite: "< 20%",
    valor: (f) => `${f.nivel.toFixed(1)}%`,
    acao: "Verificar bombas de entrada e a demanda de saída.",
    detectar: (f) => f.nivel < 20,
  },
  {
    chave: "pressao",
    prioridade: 2,
    tag: "PT-101",
    nome: "Pressão alta",
    condicao: "Pressão > 4,5 bar",
    limite: "> 4,5 bar",
    valor: (f) => `${f.pressao_recalque.toFixed(1)} bar`,
    acao: "Verificar a bomba e a restrição na saída.",
    detectar: (f) => f.pressao_recalque > 4.5,
  },
  {
    chave: "trip_n",
    prioridade: 1,
    tag: "LT-101",
    nome: "Proteção de nível",
    condicao: "Intertravamento de nível ativo",
    limite: "≥ 95% para atuar; < 85% para liberar",
    valor: (f) => `${f.nivel.toFixed(1)}%`,
    acao: "Restabelecer o nível seguro e verificar as bombas.",
    detectar: (f) => !!f.trip_nivel,
  },
  {
    chave: "trip_p",
    prioridade: 1,
    tag: "PT-101",
    nome: "Proteção de pressão",
    condicao: "Intertravamento de pressão ativo",
    limite: "> 5 bar para atuar",
    valor: (f) => `${f.pressao_recalque.toFixed(1)} bar`,
    acao: "Aguardar a pressão normalizar e rearmar.",
    detectar: (f) => !!f.trip_pressao,
  },
  {
    chave: "desvio",
    prioridade: 2,
    tag: "LIC-101.SP",
    nome: "Desvio da referência",
    condicao: "Desvio da referência > 20 p.p.",
    limite: "> 20 p.p.",
    valor: (f) => `${Math.abs(f.nivel - f.setpoint_nivel).toFixed(1)} p.p.`,
    acao: "Conferir a referência e a atuação automática.",
    detectar: (f) => Math.abs(f.nivel - f.setpoint_nivel) > 20,
  },
];

function atualizar(itens, chave, dados, ativa, instante, foto) {
  const anterior = itens[chave];
  if (ativa && !anterior?.ativa) {
    itens[chave] = {
      chave,
      prioridade: dados.prioridade,
      tag: dados.tag,
      nome: dados.nome,
      condicao: dados.condicao,
      limite: dados.limite,
      acao: dados.acao,
      valor: foto ? dados.valor(foto) : "—",
      ativa: true,
      ack: false,
      instante,
    };
  } else if (ativa && anterior) {
    anterior.valor = foto ? dados.valor(foto) : anterior.valor;
    anterior.limite = dados.limite;
    anterior.acao = dados.acao;
  } else if (!ativa && anterior) {
    anterior.ativa = false;
    anterior.valor = foto ? dados.valor(foto) : "—";
    if (anterior.ack) delete itens[chave];
  }
}

export function projetar(itens, estado, foto) {
  atualizar(
    itens,
    "comunicacao",
    {
      prioridade: 1,
      tag: "AQUISIÇÃO",
      nome: "Falha de comunicação",
      condicao: "Sem resposta válida do backend",
      limite: "duas cadências sem leitura",
      acao: "Verificar a API e a rede de interfaces.",
      valor: () => estado,
    },
    ["Falha", "Vencida", "Dado inválido"].includes(estado),
    Date.now(),
    foto,
  );
  if (estado === "Boa" && foto)
    for (const condicao of condicoes)
      atualizar(
        itens,
        condicao.chave,
        condicao,
        condicao.detectar(foto),
        Date.parse(foto.instante),
        foto,
      );
}

export function lista(itens) {
  const visiveis = Object.values(itens)
    .filter((a) => a.ativa || !a.ack)
    .sort((a, b) => Number(b.ativa) - Number(a.ativa) || a.prioridade - b.prioridade || b.instante - a.instante);
  if (!visiveis.length) return "<li>Sem alarmes pendentes.</li>";
  const resumo = `<li class="resumo-alarmes"><strong>${visiveis.length}</strong> ocorrência(s)</li>`;
  return (
    resumo +
    visiveis
      .map(
        (a) =>
          '<li class="alarme p' +
          a.prioridade + (a.ativa ? "" : " normalizado") +
          '"><div class="alarme-topo"><span class="p' +
          a.prioridade + (a.ativa ? "" : " normalizado") +
          '">' +
          (a.prioridade === 1 ? "P1 — Alta" : "P2 — Média") +
          "</span><strong>" +
          a.tag +
          " — " +
          a.condicao + (a.ativa ? " · Ativo" : " · Normalizado") +
          (a.ack ? " · reconhecido" : " · aguardando reconhecimento") +
          '</strong></div><dl><dt>Último valor válido</dt><dd>' +
          a.valor +
          "</dd><dt>Limite</dt><dd>" +
          a.limite +
          "</dd><dt>Ação</dt><dd>" +
          a.acao +
          "</dd><dt>Entrada</dt><dd>" +
          new Date(a.instante).toLocaleTimeString("pt-BR", {
            timeZone: "America/Sao_Paulo",
          }) +
          '</dd></dl>' +
          (a.ack ? "" : '<button data-ack="' + a.chave + '">Reconhecer</button>') + '</li>',
      )
      .join("")
  );
}

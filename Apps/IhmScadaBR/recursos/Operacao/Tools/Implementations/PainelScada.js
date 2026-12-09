import { Painel } from "../Painel.js";
import { tags, indicadores, tendencias, hora } from "./graficos.js";
import { projetar, lista } from "./alarmes.js";
const $ = (id) => document.getElementById(id);
const rotulos = {
  pendente: "Pendente",
  confirmado: "Confirmado",
  recusado: "Recusado",
  indisponivel: "Indisponível",
  incerto: "Resultado incerto",
};
const canais = [
  ["modo_automatico", "HS-100", ["Manual", "Automático"]],
  ["bomba_1", "P-101", ["Desligar", "Ligar"]],
  ["bomba_2", "P-102", ["Desligar", "Ligar"]],
  ["valvula_saida", "XV-102", ["Fechar", "Abrir"]],
];
const ler = (chave, padrao) =>
  JSON.parse(
    sessionStorage.getItem("tq100-" + chave) || JSON.stringify(padrao),
  );
const guardar = (chave, valor) =>
  sessionStorage.setItem("tq100-" + chave, JSON.stringify(valor));
async function obter(consulta, id) {
  const p = new URLSearchParams({ consulta });
  if (id) p.set("id", id);
  const r = await fetch("../tq100.jsp?" + p, {
    cache: "no-store",
    signal: AbortSignal.timeout(4500),
  });
  if (!r.ok) throw new Error(String(r.status));
  return r.status === 204 ? null : r.json();
}
/** Adaptador de apresentação ligado à sessão ScadaBR e a seu ponto virtual. */
export class PainelScada extends Painel {
  constructor() {
    super();
    this.foto = ler("foto", null);
    this.alarmes = ler("alarmes", {});
    this.pedido = ler("pedido", null);
    this.area = location.hash === "#tendencias" ? "tendencias" : "supervisao";
    this.estado = "Sem amostra";
    this.periodo = 5000;
    this.proxima = 0;
    this.ativo = true;
  }
  iniciar() {
    const historico = this.area === "tendencias";
    $("secao").textContent = historico ? "Tendências" : "Supervisão";
    $("trocar").textContent = historico ? "Supervisão" : "Tendências";
    $("trocar").onclick = () => {
      const sel = parent.document.querySelector('select[onchange*="viewId"]');
      const alvo = Array.from(sel.options).find((o) =>
        o.text.includes(historico ? "Supervisão" : "Tendências"),
      );
      if (alvo)
        parent.location.assign(
          new URL(
            "views.shtm?viewId=" + encodeURIComponent(alvo.value),
            parent.document.baseURI,
          ).href,
        );
    };
    $("supervisao").hidden = historico;
    $("tendencias").hidden = !historico;
    $("controles").innerHTML =
      canais
        .map(
          ([alvo, tag, nomes]) =>
            '<div class="bloco"><label>' +
            tag +
            "</label>" +
            nomes
              .map(
                (n, i) =>
                  '<button data-alvo="' +
                  alvo +
                  '" data-v="' +
                  i +
                  '">' +
                  n +
                  "</button>",
              )
              .join(" ") +
            "</div>",
        )
        .join("") +
      '<div class="bloco"><label for="sp">LIC-101.SP · %</label><input id="sp" type="number" min="20" max="90" step="0.1" value="60"> <button data-alvo="setpoint_nivel">Aplicar</button></div><div><label>Proteção de pressão</label><button data-alvo="rearme" data-v="1">Rearmar</button></div>';
    for (const botao of $("controles").querySelectorAll("button"))
      botao.disabled = true;
    $("controles").onclick = (e) => {
      const b = e.target.closest("[data-alvo]");
      if (b) this.solicitar(b);
    };
    $("alarmes").onclick = (e) => {
      const k = e.target.dataset.ack;
      if (k && this.alarmes[k]) {
        this.alarmes[k].ack = true;
        if (!this.alarmes[k].ativa) delete this.alarmes[k];
        guardar("alarmes", this.alarmes);
        $("alarmes").innerHTML = lista(this.alarmes);
      }
    };
    addEventListener("pagehide", () => (this.ativo = false), { once: true });
    this.ciclo();
  }
  async ciclo() {
    try {
      await this.atualizar();
    } catch (e) {
      $("qualidade").textContent = "Falha de apresentação";
      console.error(e);
    }
    if (this.ativo) setTimeout(() => this.ciclo(), 800);
  }
  async atualizar() {
    let origem = "falha";
    try {
      const status = await obter("estado");
      origem = status.fonte;
      this.periodo = status.periodo_ms;
      if (status.foto?.instante) {
        this.foto = status.foto;
        guardar("foto", this.foto);
      }
    } catch {
      origem = "falha";
    }
    const idade = this.foto
      ? Math.max(0, Date.now() - Date.parse(this.foto.instante))
      : null;
    this.estado =
      origem === "pausada"
        ? "Aquisição pausada"
        : origem === "falha"
          ? "Falha"
          : idade === null
            ? "Sem amostra"
            : idade > 2 * this.periodo
              ? "Vencida"
              : "Boa";
    $("qualidade").textContent = "Qualidade · " + this.estado;
    $("ultima").textContent = this.foto
      ? "Última leitura · " +
        hora(this.foto.instante) +
        " UTC−03 · " +
        Math.floor(idade / 1000) +
        " s · amostra " +
        this.foto.id
      : "Aguardando a primeira aquisição";
    $("qualidade").parentElement.classList.toggle(
      "erro",
      this.estado !== "Boa",
    );
    projetar(this.alarmes, this.estado, this.foto);
    guardar("alarmes", this.alarmes);
    $("alarmes").innerHTML = lista(this.alarmes);
    $("atuais").innerHTML = indicadores(this.foto);
    for (const botao of $("controles").querySelectorAll("button")) {
      const alvo = botao.dataset.alvo,
        f = this.foto;
      const manual = ["bomba_1", "bomba_2", "valvula_saida"].includes(alvo);
      const bomba = ["bomba_1", "bomba_2"].includes(alvo);
      const bloqueio =
        this.estado !== "Boa"
          ? this.estado
          : !parent.document.querySelector("[data-tq-point]")
            ? "Aguardando canal de comando"
            : manual && f.modo_automatico
              ? "Atuação manual bloqueada em AUTO"
              : bomba &&
                  botao.dataset.v === "1" &&
                  (f.trip_pressao || f.trip_nivel)
                ? "Proteção ativa"
                : alvo === "rearme" && f.pressao_recalque > 5
                  ? "Rearme bloqueado · pressão > 5 bar"
                  : "";
      botao.disabled = Boolean(bloqueio);
      botao.title = bloqueio;
      if (alvo === "rearme")
        botao.parentElement.querySelector("label").textContent =
          bloqueio ||
          (f?.trip_pressao
            ? "Proteção retida · rearme disponível"
            : "Pressão sem retenção");
    }
    if (this.area === "tendencias" && Date.now() >= this.proxima) {
      this.proxima = Date.now() + 2500;
      try {
        const linhas = await obter("historico");
        $("graficos").innerHTML = tendencias(linhas, this.periodo);
        $("intervalo").textContent = linhas.length
          ? linhas.length +
            " amostras · " +
            hora(linhas[0].instante) +
            " a " +
            hora(linhas.at(-1).instante) +
            " UTC−03 · lacuna acima de " +
            (2 * this.periodo) / 1000 +
            " s"
          : "Sem amostras no intervalo";
      } catch {
        $("intervalo").textContent = "Histórico indisponível";
        $("graficos").replaceChildren();
      }
    }
    if (this.pedido) await this.feedback();
  }
  solicitar(botao) {
    const alvo = botao.dataset.alvo;
    if (botao.disabled) return;
    const valor = alvo === "setpoint_nivel" ? $("sp").value : botao.dataset.v;
    if (alvo === "setpoint_nivel" && (!valor || !$("sp").reportValidity()))
      return;
    const ponto = parent.document.querySelector("[data-tq-point]");
    if (!ponto) {
      $("retorno").textContent =
        "Indisponível · Ponto de comando desconectado.";
      return;
    }
    const id = crypto.randomUUID();
    this.pedido = { id, alvo, valor, t: Date.now() };
    guardar("pedido", this.pedido);
    $("retorno").textContent = "Pendente · " + alvo + " · solicitado " + valor;
    parent.mango.view.setPoint(
      Number(ponto.dataset.tqPoint),
      String(ponto.dataset.tqComponent),
      id + "|" + alvo + "|" + valor,
    );
  }
  async feedback() {
    const p = this.pedido;
    try {
      const e = await obter("intencao", p.id);
      if (this.pedido.id !== p.id || e?.intencao !== p.id)
        throw new Error("Intenção ausente");
      $("retorno").textContent =
        (rotulos[e.resultado] || "Pendente") +
        " · " +
        e.alvo +
        " · solicitado " +
        e.solicitado +
        (e.confirmado != null ? " · campo " + e.confirmado : "") +
        " · " +
        e.descricao;
    } catch {
      if (this.pedido.id !== p.id) return;
      $("retorno").textContent =
        (Date.now() - p.t > 3500
          ? "Resultado incerto · Aguardando retorno do campo."
          : "Pendente · Aguardando confirmação.") +
        " " +
        p.alvo +
        " · " +
        p.valor;
    }
  }
}

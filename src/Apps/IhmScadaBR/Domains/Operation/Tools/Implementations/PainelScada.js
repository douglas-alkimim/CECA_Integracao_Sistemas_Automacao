import { Painel } from "../Painel.js";
import { tags, indicadores, tendencias, hora } from "./graficos.js";
import { projetar, lista } from "./alarmes.js";

const $ = (id) => document.getElementById(id);
const API = (
  new URLSearchParams(globalThis.location?.search || "").get("api") ||
  globalThis.TQ_API_URL ||
  "http://127.0.0.1:8000"
).replace(/\/$/, "");
const rotulos = {
  pendente: "Pedido em andamento",
  confirmado: "Confirmado",
  recusado: "Recusado",
  indisponivel: "Campo indisponível",
  incerto: "Resultado incerto",
};
const alvos = {
  modo_automatico: "Modo HS-100",
  bomba_1: "Bomba P-101",
  bomba_2: "Bomba P-102",
  valvula_saida: "Válvula XV-102",
  setpoint_nivel: "Referência LIC-101.SP",
  rearme: "Rearme de pressão",
};
const canais = [
  ["modo_automatico", "HS-100", ["Manual", "Automático"]],
  ["bomba_1", "P-101", ["Desligar", "Ligar"]],
  ["bomba_2", "P-102", ["Desligar", "Ligar"]],
  ["valvula_saida", "XV-102", ["Fechar", "Abrir"]],
];
const ler = (chave, padrao) =>
  JSON.parse(sessionStorage.getItem("tq100-" + chave) || JSON.stringify(padrao));
const guardar = (chave, valor) =>
  sessionStorage.setItem("tq100-" + chave, JSON.stringify(valor));

async function obter(caminho) {
  const r = await fetch(API + caminho, {
    cache: "no-store",
    signal: AbortSignal.timeout(4500),
  });
  if (r.status === 204) return null;
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}

/** Adaptador REST do painel embarcado na sessão nativa do ScadaBR. */
export class PainelScada extends Painel {
  constructor() {
    super();
    this.foto = ler("foto", null);
    this.alarmes = ler("alarmes", {});
    this.pedido = ler("pedido", null);
    this.area =
      globalThis.location?.hash === "#tendencias" ? "tendencias" : "supervisao";
    this.estado = "Sem amostra";
    this.periodo = 2000;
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
      '<div class="bloco"><label for="sp">LIC-101.SP — %</label><input id="sp" type="number" min="20" max="90" step="0.1" value="60"> <button data-alvo="setpoint_nivel">Aplicar</button></div><div><label>Proteção de pressão</label><button data-alvo="rearme" data-v="1">Rearmar</button></div>';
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
      $("qualidade").textContent = "Qualidade — Falha de apresentação";
      console.error(e);
    }
    if (this.ativo) setTimeout(() => this.ciclo(), 800);
  }

  async fonteAtiva() {
    try {
      const r = await fetch("../../../data_sources.shtm", { cache: "no-store" });
      if (!r.ok) return true;
      const documento = new DOMParser().parseFromString(await r.text(), "text/html");
      const linha = Array.from(
        documento.querySelectorAll('tr[id^="dataSourceRow"]'),
      ).find((tr) => tr.textContent.includes("TQ-100 · Aquisição"));
      const icone = linha?.querySelector('img[onclick^="toggleDataSource("]');
      return !icone || (icone.getAttribute("src") || "").includes("database_go");
    } catch {
      return true;
    }
  }

  async atualizar() {
    let falha = false;
    let pausada = false;
    try {
      pausada = !(await this.fonteAtiva());
      const foto = await obter("/planta/medicoes/ultima");
      if (foto?.instante) {
        this.foto = foto;
        guardar("foto", this.foto);
      }
    } catch {
      falha = true;
    }
    const idade = this.foto
      ? Math.max(0, Date.now() - Date.parse(this.foto.instante))
      : null;
    this.estado = falha
      ? "Falha"
      : pausada
        ? "Aquisição pausada"
        : idade === null
          ? "Sem amostra"
          : idade > 2 * this.periodo
            ? "Aquisição pausada"
            : "Boa";
    $("qualidade").textContent = "Qualidade — " + this.estado;
    $("ultima").textContent = this.foto
      ? "Última atualização — " +
        hora(this.foto.instante) +
        " UTC−03 — " +
        Math.floor(idade / 1000) +
        " s atrás"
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
      const bloqueio = !f
        ? "Sem amostra"
        : this.estado !== "Boa"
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
                  ? "Rearme bloqueado — pressão > 5 bar"
                  : "";
      botao.disabled = Boolean(bloqueio);
      botao.title = bloqueio;
      if (alvo === "rearme")
        botao.parentElement.querySelector("label").textContent =
          bloqueio ||
          (f?.trip_pressao
            ? "Proteção retida — rearme disponível"
            : "Pressão sem retenção");
    }
    if (this.area === "tendencias" && Date.now() >= this.proxima) {
      this.proxima = Date.now() + 2500;
      try {
        const linhas = (await obter("/planta/medicoes/historico?quantidade=120")) || [];
        $("graficos").innerHTML = tendencias(linhas, this.periodo);
        $("intervalo").textContent = linhas.length
          ? linhas.length +
            " amostras — " +
            hora(linhas[0].instante) +
            " a " +
            hora(linhas.at(-1).instante) +
            " UTC−03 — lacuna acima de " +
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
        "Campo indisponível — ponto de comando desconectado.";
      return;
    }
    const id = crypto.randomUUID();
    this.pedido = { id, alvo, valor, t: Date.now() };
    guardar("pedido", this.pedido);
    $("retorno").textContent =
      "Pedido em andamento — " + (alvos[alvo] || alvo) + " — " + valor;
    parent.mango.view.setPoint(
      Number(ponto.dataset.tqPoint),
      String(ponto.dataset.tqComponent),
      id + "|" + alvo + "|" + valor,
    );
  }

  async feedback() {
    const p = this.pedido;
    try {
      const e = await obter("/planta/comandos/intencoes/" + encodeURIComponent(p.id));
      if (this.pedido.id !== p.id || !e) throw new Error("Intenção ausente");
      const nome = alvos[e.alvo] || e.alvo;
      $("retorno").textContent =
        (rotulos[e.resultado] || "Pedido em andamento") +
        " — " +
        nome +
        " — solicitado " +
        e.solicitado +
        (e.confirmado != null ? " — campo " + e.confirmado : "") +
        " — " +
        e.descricao;
    } catch {
      if (this.pedido.id !== p.id) return;
      $("retorno").textContent =
        (Date.now() - p.t > 3500
          ? "Resultado incerto — aguardando retorno do campo."
          : "Pedido em andamento — aguardando confirmação.") +
        " " +
        (alvos[p.alvo] || p.alvo);
    }
  }
}

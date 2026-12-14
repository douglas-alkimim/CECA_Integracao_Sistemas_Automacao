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
  const resposta = await fetch(API + caminho, {
    cache: "no-store",
    signal: AbortSignal.timeout(4500),
  });
  if (resposta.status === 204) return null;
  if (!resposta.ok) throw new Error(String(resposta.status));
  return resposta.json();
}

/** Aceita somente fotografias completas do contrato de supervisão. */
export function medicaoValida(foto) {
  if (!foto || foto.qualidade !== "boa" || !Number.isInteger(foto.id)) return false;
  if (typeof foto.instante !== "string" || !/(Z|[+-]\d\d:\d\d)$/.test(foto.instante)
      || !Number.isFinite(Date.parse(foto.instante))) return false;
  if (![0, 1].includes(foto.trip_nivel) || ![0, 1].includes(foto.trip_pressao)) return false;
  return tags.every(([chave, , , , minimo, maximo, estados]) => {
    const valor = foto[chave];
    return Number.isFinite(valor) && valor >= minimo && valor <= maximo
      && (!estados || Number.isInteger(valor));
  });
}

/** O DWR nativo informa se o Retriever está habilitado e sua cadência efetiva. */
function consultarFonte() {
  return new Promise((resolver, rejeitar) => {
    const caminho = new URL("dwr", parent.document.baseURI).pathname;
    // Na assinatura de createExportData o terceiro grupo é dataSources.
    const selecao = Array.from({length: 15}, (_, indice) => indice === 2);
    parent.dwr.engine._execute(caminho, "EmportDwr", "createExportData", 2,
      ...selecao, 0, false, false, {
        timeout: 3000,
        errorHandler: rejeitar,
        callback: (dados) => {
          try {
            const fonte = JSON.parse(dados).dataSources.find(item => item.xid === "DS_PLANTA_HTTP");
            if (!fonte || fonte.updatePeriodType !== "SECONDS" || !(fonte.updatePeriods > 0))
              throw new Error("Cadência inválida");
            resolver(fonte);
          } catch (erro) {
            rejeitar(erro);
          }
        },
      });
  });
}

/** Adaptador REST do painel embarcado na sessão nativa do ScadaBR. */
export class PainelScada extends Painel {
  constructor() {
    super();
    const anterior = ler("foto", null);
    this.foto = medicaoValida(anterior) ? anterior : null;
    this.alarmes = ler("alarmes", {});
    this.pedido = ler("pedido", null);
    this.area =
      globalThis.location?.hash === "#tendencias" ? "tendencias" : "supervisao";
    this.estado = "Sem amostra";
    this.periodo = Number(new URLSearchParams(location.search).get("periodo") || 5) * 1000;
    this.proximaConsultaFonte = 0;
    this.fonte = null;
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
    $("janela").onchange = () => { this.proxima = 0; };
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
    $("consultar").onclick = () => this.feedback();
    if (this.pedido?.mensagem) $("retorno").textContent = this.pedido.mensagem;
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

  /** A qualidade pertence ao Retriever, mesmo com outra estação gravando. */
  async atualizar() {
    let estado = "Sem amostra";
    try {
      if (Date.now() >= this.proximaConsultaFonte) {
        this.fonte = await consultarFonte();
        this.periodo = this.fonte.updatePeriods * 1000;
        this.proximaConsultaFonte = Date.now() + 2500;
      }
      if (!this.fonte.enabled) {
        estado = "Aquisição pausada";
      } else {
        const foto = await obter("/planta/medicoes/ultima?origem=scadabr");
        if (medicaoValida(foto)) {
          this.foto = foto;
          guardar("foto", foto);
          estado = Date.now() - Date.parse(foto.instante) > 2 * this.periodo ? "Vencida" : "Boa";
        } else if (foto !== null) {
          estado = "Dado inválido";
        }
      }
    } catch {
      estado = "Falha";
    }
    const idade = this.foto ? Math.max(0, Date.now() - Date.parse(this.foto.instante)) : null;
    this.estado = estado;
    $("qualidade").textContent = "Qualidade — " + this.estado;
    $("ultima").textContent = this.foto
      ? "Última amostra " + this.foto.id + " · " +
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
    $("titulo-atuais").textContent = estado === "Boa" ? "Valores atuais" : "Últimos valores válidos";
    $("atuais").innerHTML = indicadores(this.foto);
    $("balanco").textContent = this.foto
      ? "LT-101 " + this.foto.nivel.toFixed(1) + "% · Referência " + this.foto.setpoint_nivel.toFixed(1)
        + "% · " + (this.foto.modo_automatico ? "Automático" : "Manual")
      : "Sem medição válida";
    $("resumo").textContent = Object.values(this.alarmes)
      .map(alarme => "P" + alarme.prioridade + " · " + alarme.tag + " · " + alarme.condicao
        + (alarme.ativa ? " (ativo)" : " (normalizado)") + (alarme.ack ? " · reconhecido" : ""))
      .join("  |  ");
    this.atualizarControles();
    if (this.area === "tendencias" && Date.now() >= this.proxima) {
      this.proxima = Date.now() + 2500;
      try {
        let linhas = (await obter("/planta/medicoes/historico?quantidade=120")) || [];
        if (!linhas.every(medicaoValida)) throw new Error("Histórico inválido");
        const minutos = Number($("janela").value);
        if (minutos && linhas.length) {
          const limite = Date.parse(linhas.at(-1).instante) - minutos * 60000;
          linhas = linhas.filter(amostra => Date.parse(amostra.instante) >= limite);
        }
        $("graficos").innerHTML = tendencias(linhas, this.periodo);
        $("graficos").dataset.minutos = minutos;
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
    if (this.pedido && !this.pedido.encerrado) await this.feedback();
  }

  bloqueio(botao) {
    const foto = this.foto;
    const alvo = botao.dataset.alvo;
    if (this.pedido && !this.pedido.encerrado) return "Pedido em andamento";
    if (!foto || this.estado !== "Boa") return this.estado;
    if (Date.now() - Date.parse(foto.instante) > 2 * this.periodo) return "Vencida";
    if (!parent.document.querySelector("[data-tq-point]")) return "Aguardando canal de comando";
    const bomba = alvo === "bomba_1" || alvo === "bomba_2";
    if ((bomba || alvo === "valvula_saida") && foto.modo_automatico)
      return "Atuação manual bloqueada em AUTO";
    if (bomba && botao.dataset.v === "1" && (foto.trip_pressao || foto.trip_nivel))
      return "Proteção ativa";
    if (alvo === "rearme") {
      if (!foto.trip_pressao) return "Pressão sem retenção";
      if (foto.pressao_recalque > 5) return "Rearme bloqueado — pressão > 5 bar";
    }
    return "";
  }

  atualizarControles() {
    for (const botao of $("controles").querySelectorAll("button")) {
      const motivo = this.bloqueio(botao);
      botao.disabled = Boolean(motivo);
      botao.title = motivo;
      if (botao.dataset.alvo === "rearme")
        botao.parentElement.querySelector("label").textContent = motivo || "Proteção retida — rearme disponível";
    }
    $("consultar").hidden = !this.pedido?.incerto;
  }

  solicitar(botao) {
    const alvo = botao.dataset.alvo;
    if (botao.disabled || this.bloqueio(botao)) return;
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
    this.atualizarControles();
    $("retorno").textContent =
      "Pedido em andamento — " + (alvos[alvo] || alvo) + " — " + valor;
    parent.mango.view.setPoint(
      Number(ponto.dataset.tqPoint),
      String(ponto.dataset.tqComponent),
      id + "|" + alvo + "|" + valor,
    );
  }

  /** Correlaciona o retorno com a intenção original, sem repetir a escrita. */
  async feedback() {
    const pedido = this.pedido;
    try {
      const evento = await obter("/planta/comandos/intencoes/" + encodeURIComponent(pedido.id));
      if (this.pedido !== pedido) return;
      if (!evento || evento.intencao !== pedido.id || evento.alvo !== pedido.alvo ||
          evento.origem !== "scadabr" || evento.solicitado !== Number(pedido.valor) ||
          !Object.hasOwn(rotulos, evento.resultado))
        throw new Error("Retorno incompatível");
      const esperado = evento.alvo === "rearme" ? 0 : evento.solicitado;
      if (evento.resultado === "confirmado" && evento.confirmado !== esperado)
        throw new Error("Confirmação divergente");
      pedido.mensagem = rotulos[evento.resultado] + " — " + alvos[evento.alvo]
        + " — solicitado " + evento.solicitado
        + (evento.confirmado != null ? " — campo " + evento.confirmado : "")
        + " — " + evento.descricao + " · " + hora(evento.instante);
      pedido.encerrado = evento.resultado !== "pendente";
      pedido.incerto = evento.resultado === "incerto";
    } catch {
      if (this.pedido !== pedido || !pedido.incerto && pedido.encerrado) return;
    }
    if (!pedido.encerrado && Date.now() - pedido.t > 8000) {
      pedido.mensagem = "Resultado incerto — consulte o andamento de " + alvos[pedido.alvo];
      pedido.encerrado = pedido.incerto = true;
    }
    if (pedido.mensagem) $("retorno").textContent = pedido.mensagem;
    guardar("pedido", pedido);
    this.atualizarControles();
  }
}

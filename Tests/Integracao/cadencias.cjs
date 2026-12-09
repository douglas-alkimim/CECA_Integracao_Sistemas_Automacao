/** Mede as duas IHMs reais, o número de leituras FC04 no campo e a tabela SQLite. */
const assert = require("node:assert/strict");
const { execFile } = require("node:child_process");
const { promisify } = require("node:util");
const fs = require("node:fs/promises");
const path = require("node:path");
const { setTimeout: esperar } = require("node:timers/promises");
const { chromium } = require("playwright");

const raiz = path.resolve(__dirname, "../..");
const destino = path.join(raiz, "docs/aceite/integracao/cadencias");
const projeto = process.env.COMPOSE_PROJECT_NAME || "tq100-w003";
const backend = process.env.CAD_BACKEND || "http://127.0.0.1:19300";
const streamlit = process.env.CAD_STREAMLIT || "http://127.0.0.1:19301";
const scada = process.env.CAD_SCADA || "http://127.0.0.1:19302/ScadaBR";
const executar = promisify(execFile);
const bancoPython = `
import json, os, sqlite3, sys
from pathlib import Path
uri = Path(os.environ.get("TQ_DB_PATH", "dados/planta_nivel.db")).resolve().as_uri() + "?mode=ro"
with sqlite3.connect(uri, uri=True) as db:
    db.row_factory = sqlite3.Row
    db.execute("BEGIN")
    total, ultimo = db.execute("SELECT COUNT(*), COALESCE(MAX(id),0) FROM medicoes").fetchone()
    linhas = [] if sys.argv[1] == "resumo" else [dict(r) for r in db.execute(
        "SELECT * FROM medicoes WHERE id > ? ORDER BY id", (int(sys.argv[1]),))]
    print(json.dumps({"total":total,"ultimo":ultimo,"linhas":linhas}, ensure_ascii=True))
`;

async function compose(...args) {
  const r = await executar(
    "docker",
    ["compose", "-p", projeto, "-f", "Infrastructure/compose.yaml", ...args],
    { cwd: raiz, windowsHide: true, maxBuffer: 32 * 1024 * 1024 },
  );
  return r.stdout + r.stderr;
}

async function lerBanco(apos = "resumo") {
  return JSON.parse(
    (
      await compose(
        "exec",
        "-T",
        "backend",
        "python",
        "-c",
        bancoPython,
        String(apos),
      )
    ).trim(),
  );
}

async function lerLogs() {
  const texto = await compose(
    "logs",
    "--no-log-prefix",
    "--timestamps",
    "backend",
    "campo",
  );
  const http = [],
    campo = [];
  for (const linha of texto.replace(/\x1b\[[0-9;]*m/g, "").split(/\r?\n/)) {
    const pedido = linha.match(
      /"GET (\/planta\/medicoes\/atual[^ ]*) HTTP\/[\d.]+"\s+(\d+)/,
    );
    const passo = linha.match(/tq100\.campo aquisicao=(\d+)/);
    if (pedido)
      http.push({
        hora: linha.split(/\s/, 1)[0],
        url: pedido[1],
        status: Number(pedido[2]),
        origem: new URL(pedido[1], backend).searchParams.get("origem"),
      });
    if (passo)
      campo.push({ hora: linha.split(/\s/, 1)[0], numero: Number(passo[1]) });
  }
  return { http, campo };
}

async function marco(base) {
  // Uma coleta pode cruzar a leitura dos logs. Repetir a observação até as três
  // fontes descreverem a mesma fronteira, sem suspender a outra IHM.
  for (let i = 0; i < 12; i++) {
    const [logs, banco] = await Promise.all([lerLogs(), lerBanco()]);
    const m = {
      utc: new Date().toISOString(),
      pedidos: logs.http.length,
      passos: logs.campo.length,
      linhas: banco.total,
      ultimo: banco.ultimo,
      scadabr: logs.http.filter((x) => x.origem === "scadabr").length,
      streamlit: logs.http.filter((x) => x.origem === "streamlit").length,
    };
    if (
      !base ||
      (m.pedidos - base.pedidos === m.linhas - base.linhas &&
        m.passos - base.passos === m.linhas - base.linhas)
    )
      return m;
    await esperar(150);
  }
  throw new Error("Os contadores HTTP, SQLite e FC04 não convergiram.");
}

function etapa(nome, inicio, fim, origens) {
  const delta = {};
  for (const k of [
    "pedidos",
    "passos",
    "linhas",
    "ultimo",
    "scadabr",
    "streamlit",
  ])
    delta[k] = fim[k] - inicio[k];
  assert.equal(delta.pedidos, delta.passos, nome);
  assert.equal(delta.pedidos, delta.linhas, nome);
  assert.equal(delta.linhas, delta.ultimo, nome);
  assert.equal(delta.scadabr + delta.streamlit, delta.pedidos, nome);
  for (const k of ["scadabr", "streamlit"]) {
    if (origens.includes(k))
      assert.ok(delta[k] >= 2, nome + " / " + k + ": " + delta[k]);
    else assert.equal(delta[k], 0, nome + " / " + k);
  }
  return {
    nome,
    inicio: inicio.utc,
    fim: fim.utc,
    inicioLog: inicio.pedidos,
    fimLog: fim.pedidos,
    delta,
    primeiroId: delta.linhas ? inicio.ultimo + 1 : null,
    ultimoId: delta.linhas ? fim.ultimo : null,
  };
}

async function api(caminho) {
  const resp = await fetch(backend + caminho, {
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
  });
  assert.ok(resp.ok, caminho + " / " + resp.status);
  return resp.status === 204 ? null : resp.json();
}

async function iniciarScada(browser) {
  const c = await browser.newContext(),
    p = await c.newPage();
  await p.goto(scada + "/login.htm");
  await p.locator("#username").fill(process.env.SCADABR_USER || "admin");
  await p.locator("#password").fill(process.env.SCADABR_PASSWORD || "admin");
  await Promise.all([
    p.waitForURL((u) => !u.pathname.endsWith("login.htm")),
    p.locator("#submit").click(),
  ]);
  await p.goto(scada + "/data_sources.shtm");
  const icone = p
    .locator('tr[id^="dataSourceRow"]')
    .filter({ hasText: "TQ-100 · Aquisição" })
    .locator('img[onclick^="toggleDataSource("]');
  const ligada = async () =>
    /database_go/.test(await icone.getAttribute("src"));
  const inicial = await ligada();
  const status = async () =>
    (await p.request.get(scada + "/tq100.jsp?consulta=estado")).json();
  async function ativar(valor) {
    if ((await ligada()) !== valor) await icone.click();
    for (let i = 0; i < 40; i++) {
      if (
        (await ligada()) === valor &&
        ((await status()).fonte === "pausada") === !valor
      )
        return;
      await esperar(125);
    }
    throw new Error("Fonte ScadaBR não atingiu o estado pedido.");
  }
  return { c, inicial, ativar, periodo: (await status()).periodo_ms };
}

async function iniciarStreamlit(browser, segundos) {
  const c = await browser.newContext(),
    p = await c.newPage();
  await p.goto(streamlit);
  await p.getByText("Pausar aquisição", { exact: true }).waitFor();
  const seletor = p
    .getByTestId("stSelectbox")
    .filter({ has: p.getByText("Período de aquisição", { exact: true }) });
  await seletor.locator("[data-baseweb='select']").click();
  await p.getByRole("option", { name: segundos + " s", exact: true }).click();
  const rotulo = p.getByText("Pausar aquisição", { exact: true });
  const caixa = p.locator('[data-testid="stToggle"],[data-testid="stCheckbox"]').filter({
    hasText: "Pausar aquisição",
  }).locator('input[type="checkbox"]');
  async function ativar(valor) {
    for (let tentativa = 0; tentativa < 3; tentativa++) {
      if ((await caixa.isChecked()) === !valor) return;
      await rotulo.click();
      // O widget confirma após o rerender do Streamlit, que concorre com o fragmento.
      for (let i = 0; i < 16; i++) {
        await esperar(125);
        if ((await caixa.isChecked()) === !valor) return;
      }
    }
    throw new Error("Streamlit não confirmou a posição do controle de pausa.");
  }
  return { c, p, ativar };
}

async function main() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROMIUM_PATH || undefined,
  });
  let s, t;
  try {
    s = await iniciarScada(browser);
    const periodoST = s.periodo === 2000 ? 1 : 2;
    t = await iniciarStreamlit(browser, periodoST);
    await t.ativar(false);
    await s.ativar(false);
    await esperar(1000);
    const base = await marco(),
      etapas = [],
      maior = Math.max(s.periodo, periodoST * 1000);
    const janela = 2 * maior + 1100;
    const inicio = Date.now(),
      passivos = [];
    while (Date.now() - inicio < janela) {
      await Promise.all(
        [
          "/saude",
          "/planta/medicoes/ultima",
          "/planta/medicoes/historico?quantidade=2",
        ].map(api),
      );
      passivos.push(new Date().toISOString());
      await esperar(650);
    }
    let anterior = await marco(base);
    etapas.push(
      etapa("Ambas pausadas e consultas passivas", base, anterior, []),
    );
    async function isolada(nome, canal, origem, duracao) {
      await canal.ativar(true);
      await esperar(duracao);
      await canal.ativar(false);
      await esperar(500);
      const fim = await marco(base);
      etapas.push(etapa(nome, anterior, fim, [origem]));
      anterior = fim;
    }
    await isolada("Somente ScadaBR", s, "scadabr", 2 * s.periodo + 1200);
    await isolada(
      "Somente Streamlit",
      t,
      "streamlit",
      2 * periodoST * 1000 + 1500,
    );
    await s.ativar(true);
    await t.ativar(true);
    await esperar(janela);
    let fim = await marco(base);
    etapas.push(
      etapa("As duas IHMs ativas", anterior, fim, ["scadabr", "streamlit"]),
    );
    await t.ativar(false);
    await esperar(650);
    const transicao = await marco(base);
    await esperar(2 * s.periodo + 800);
    await s.ativar(false);
    await esperar(500);
    fim = await marco(base);
    etapas.push(
      etapa("ScadaBR continua após pausar Streamlit", transicao, fim, [
        "scadabr",
      ]),
    );
    const { linhas } = await lerBanco(base.ultimo);
    const historico = (
      await api("/planta/medicoes/historico?quantidade=5000")
    ).filter((x) => x.id > base.ultimo);
    assert.deepEqual(
      linhas,
      historico,
      "Os dados SQLite e a projeção REST devem coincidir por ID",
    );
    assert.equal(linhas.length, fim.ultimo - base.ultimo);
    for (const [i, linha] of linhas.entries()) {
      assert.equal(linha.id, base.ultimo + i + 1);
      assert.equal(linha.qualidade, "boa");
      assert.ok(Number.isFinite(Date.parse(linha.instante)));
      if (i) assert.ok(linha.instante >= linhas[i - 1].instante);
    }
    const logs = await lerLogs(),
      http = logs.http.slice(base.pedidos),
      campo = logs.campo.slice(base.passos);
    assert.equal(http.length, linhas.length);
    assert.equal(campo.length, linhas.length);
    assert.ok(
      http.every(
        (r) => r.status === 200 && ["scadabr", "streamlit"].includes(r.origem),
      ),
    );
    for (let i = 1; i < campo.length; i++)
      assert.equal(campo[i].numero, campo[i - 1].numero + 1);
    const periodosMs = { scadabr: s.periodo, streamlit: periodoST * 1000 };
    const medianasObservadasMs = {};
    for (const origem of Object.keys(periodosMs)) {
      const intervalos = [];
      for (const fase of etapas) {
        const horarios = logs.http.slice(fase.inicioLog, fase.fimLog)
          .filter(pedido => pedido.origem === origem).map(pedido => Date.parse(pedido.hora));
        for (let i = 1; i < horarios.length; i++) intervalos.push(horarios[i] - horarios[i-1]);
      }
      intervalos.sort((a,b) => a-b);
      const mediana = intervalos[Math.floor(intervalos.length / 2)];
      assert.ok(mediana >= 0.65*periodosMs[origem] && mediana <= 1.6*periodosMs[origem],
        "Cadência observada de "+origem+": "+mediana+" ms");
      medianasObservadasMs[origem] = mediana;
    }
    await fs.mkdir(destino, { recursive: true });
    await fs.writeFile(
      path.join(destino, "resultado.json"),
      JSON.stringify(
        {
          projeto,
          utc: new Date().toISOString(),
          periodosMs, medianasObservadasMs,
          janelaOciosaMinimaMs: janela,
          consultasPassivas: passivos,
          base,
          etapas,
          intervaloAoPausar: { inicio: etapas[3].fim, fim: transicao.utc },
          fim,
          http,
          campo,
          sqlite: linhas,
          historicoRestIgual: true,
        },
        null,
        2,
      ) + "\n",
    );
    console.table(etapas.map((e) => ({ etapa: e.nome, ...e.delta })));
  } finally {
    try {
      if (t) await t.c.close();
    } finally {
      try {
        if (s) await s.ativar(s.inicial);
      } finally {
        await browser.close();
      }
    }
  }
}
main().catch((erro) => {
  console.error(erro);
  process.exitCode = 1;
});

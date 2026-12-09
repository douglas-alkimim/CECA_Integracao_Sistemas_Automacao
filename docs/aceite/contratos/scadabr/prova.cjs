/** Ensaia o caminho do operador em dois ScadaBR independentes com o Chromium. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { setTimeout: esperar } = require("node:timers/promises");

const entrada = path.join(__dirname, "entrada.json");
const receptor = "http://127.0.0.1:19483";
const grupos = ["graphicalViews", "dataSources", "dataPoints", "publishers"];

async function salvar(nome, objeto) {
  await fs.writeFile(path.join(__dirname, nome), JSON.stringify(objeto, null, 2) + "\n");
}

async function acessar(browser, porta) {
  const contexto = await browser.newContext({ viewport: {width: 1110, height: 768} });
  const pagina = await contexto.newPage();
  const base = `http://127.0.0.1:${porta}/ScadaBR`;
  await pagina.goto(base + "/login.htm");
  await pagina.locator("#username").fill("admin");
  await pagina.locator("#password").fill(process.env.SCADABR_PASSWORD || "admin");
  await Promise.all([pagina.waitForURL(url => !url.pathname.endsWith("login.htm")), pagina.locator("#submit").click()]);
  await pagina.goto(base + "/emport.shtm");
  await pagina.waitForFunction(() => typeof window.EmportDwr !== "undefined");
  return { pagina, base };
}

async function dwr(pagina, metodo, argumentos) {
  return pagina.evaluate(({ metodo, argumentos }) => new Promise((resolve, reject) => {
    window.EmportDwr[metodo](...argumentos, {callback: resolve, errorHandler: reject});
  }), { metodo, argumentos });
}

async function exportar(pagina) {
  const selecao = [true, false, true, true, false, false, false, false, false, false, true,
                   false, false, false, false];
  const retorno = JSON.parse(await dwr(pagina, "createExportData", [2, ...selecao, 0, false, false]));
  return Object.fromEntries(grupos.map(chave => [chave, retorno[chave] || []]));
}

async function importar(pagina, projeto) {
  const inicio = await dwr(pagina, "importData", [JSON.stringify(projeto)]);
  assert.ok(inicio.data.importStarted, JSON.stringify(inicio));
  for (let i = 0; i < 60; i += 1) {
    const estado = await dwr(pagina, "importUpdate", []);
    assert.ok(!estado.data.cancelled && !estado.data.noImport, JSON.stringify(estado));
    if (estado.data.complete) return estado;
    await esperar(500);
  }
  throw new Error("Tempo de importação excedido");
}

function verificarExportacao(projeto, esperado) {
  for (const grupo of grupos) {
    assert.deepEqual(projeto[grupo].map(i => i.xid).sort(), esperado[grupo].map(i => i.xid).sort(), grupo);
  }
  assert.deepEqual(projeto.publishers[0].points, esperado.publishers[0].points);
  assert.equal(projeto.publishers[0].url, esperado.publishers[0].url);
  assert.equal(projeto.graphicalViews[0].viewComponents[1].script, esperado.graphicalViews[0].viewComponents[1].script);
}

async function evidencias() {
  return (await fetch(receptor + "/evidencias")).json();
}

async function aguardarAcoes(total) {
  for (let i = 0; i < 80; i += 1) {
    const estado = await evidencias();
    if (Object.keys(estado.aplicadas).length >= total) return estado;
    await esperar(250);
  }
  throw new Error("O receptor não observou as ações esperadas");
}

async function abrirVista(instancia, captura) {
  const { pagina, base } = instancia;
  await pagina.goto(base + "/views.shtm");
  const opcao = pagina.locator("option").filter({hasText: "TQ-100 bancada"});
  const id = await opcao.getAttribute("value");
  assert.match(id, /^\d+$/);
  // O editor nativo renova o cache da vista utilizado pelo long polling em 1.2.
  const editor = base + "/view_edit.shtm?viewId=" + id;
  await pagina.goto(editor);
  const resposta = await pagina.request.post(editor, {form: {save: 1}});
  assert.ok(resposta.ok());
  await pagina.goto(base + "/views.shtm?viewId=" + id);
  await pagina.getByText(/47[.,]25\s*%/).first().waitFor();
  const botao = pagina.getByRole("button", {name:"Solicitar rearme"});
  await botao.waitFor();
  await pagina.screenshot({path: path.join(__dirname, captura)});
  return botao;
}

async function main() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined, headless: true});
  try {
    const projeto = JSON.parse(await fs.readFile(entrada, "utf8"));
    const origem = await acessar(browser, 19481);
    const restaurado = await acessar(browser, 19482);
    const limpo = await exportar(restaurado.pagina);
    assert.equal(limpo.graphicalViews.some(v => v.xid === "GV_BANCADA"), false, "Use uma instância de restauração limpa.");
    console.log("Importando o ensaio na origem");
    const statusOrigem = await importar(origem.pagina, projeto);
    const instalado = await exportar(origem.pagina);
    verificarExportacao(instalado, projeto);
    await salvar("exportacao-origem.json", instalado);
    const botaoOrigem = await abrirVista(origem, "vista-origem.png");
    const antes = await evidencias();
    assert.equal(Object.keys(antes.aplicadas).length, 0);
    await fetch(receptor + "/ensaio/perder-proxima", {method:"POST"});
    await botaoOrigem.click();
    await aguardarAcoes(1);
    await botaoOrigem.click();
    const duas = await aguardarAcoes(2);
    const perdida = duas.chegadas.find(c => c.perdeu_resposta);
    assert.ok(perdida);
    assert.ok(duas.chegadas.some(c => c.id === perdida.id && !c.nova), "Reenvio sem repetir o efeito");
    console.log("Duas ações distintas de rearme chegaram ao receptor");

    console.log("Restaurando a exportação em outra base");
    const statusRestaurado = await importar(restaurado.pagina, instalado);
    const reexportado = await exportar(restaurado.pagina);
    verificarExportacao(reexportado, instalado);
    for (const grupo of grupos) {
      const porXid = (a, b) => a.xid.localeCompare(b.xid);
      assert.deepEqual([...reexportado[grupo]].sort(porXid), [...instalado[grupo]].sort(porXid));
    }
    await salvar("exportacao-restaurada.json", reexportado);
    const botaoRestaurado = await abrirVista(restaurado, "vista-restaurada.png");
    await botaoRestaurado.click();
    const fim = await aguardarAcoes(3);
    assert.ok(fim.leituras > 0);
    await salvar("resultado.json", {data: new Date().toISOString(), chromium: browser.version(),
      scadabr: "1.2", imagem: "cmdviegas/scadabr@sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9",
      bancoRestauracaoAntes: limpo, statusOrigem, statusRestaurado, ...fim});
    console.log("Reimportação, leitura, vista e comando confirmados.");
  } finally {
    await browser.close();
  }
}

main().catch(erro => { console.error(erro); process.exitCode = 1; });

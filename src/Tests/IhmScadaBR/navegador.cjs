/** Ensaio end-to-end nas telas nativas do ScadaBR após instalação e reimportação. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { setTimeout: esperar } = require("node:timers/promises");
const saida = path.resolve(__dirname, "../../../dist/verificacao/aceite/revisao/scadabr");
const controle = "http://127.0.0.1:19202/controle";
const alterar = async (objeto) =>
  (
    await fetch(controle, { method: "POST", body: JSON.stringify(objeto) })
  ).json();
const ler = async () => (await fetch(controle)).json();

async function abrir(browser, porta) {
  const c = await browser.newContext({
    viewport: { width: 1440, height: 1080 },
    timezoneId: "America/Sao_Paulo",
  });
  const p = await c.newPage();
  p.on("pageerror", (e) => console.error("Erro de página:", e.message));
  const base = "http://127.0.0.1:" + porta + "/ScadaBR";
  await p.goto(base + "/login.htm");
  await p.locator("#username").fill("admin");
  await p.locator("#password").fill("admin");
  await Promise.all([
    p.waitForURL((u) => u.pathname.endsWith("views.shtm")),
    p.locator("#submit").click(),
  ]);
  return p;
}

async function contem(loc, texto) {
  await loc.filter({ hasText: texto }).first().waitFor({ timeout: 25000 });
}

async function operar(p, detalhado) {
  const tela = p.frameLocator("iframe[title='TQ-100']");
  const captura = (nome) =>
    p.screenshot({ path: path.join(saida, nome + ".png") });
  const esperarBoa = () => contem(tela.locator("#qualidade"), "Boa");
  await esperarBoa();
  // Uma única entrada por documento deve ativar a interface desta vista.
  const entradas = await tela.locator('script[type="module"]').evaluateAll(
    scripts => scripts.map(script => new URL(script.src).pathname),
  );
  assert.equal(entradas.length, 1);
  assert.ok(entradas[0].endsWith("/uploads/main.js"));
  const reg = await tela
    .locator("[data-atual]")
    .evaluateAll((ns) =>
      ns.map((n) => ({ chave: n.dataset.atual, texto: n.innerText })),
    );
  assert.equal(reg.length, 9);
  await captura(detalhado ? "normal" : "restaurada");
  await tela.getByRole("button", { name: "Tendências", exact: true }).click();
  await tela.locator("[data-tendencia] svg circle").first().waitFor();
  const curvas = await tela
    .locator("[data-tendencia]")
    .evaluateAll((ns) =>
      ns.map((n) => ({
        chave: n.dataset.tendencia,
        pontos: n.querySelectorAll("circle").length,
      })),
    );
  assert.equal(curvas.length, 9);
  assert.ok(curvas.every((c) => c.pontos > 0));
  await captura(detalhado ? "tendencias" : "tendencias-restauradas");
  if (detalhado) {
    await alterar({ flags: { falha_hist: true } });
    await contem(tela.locator("#intervalo"), "Histórico indisponível");
    await esperarBoa();
    await alterar({ flags: { falha_hist: false } });
    await tela.locator("[data-tendencia] svg circle").first().waitFor();
  }
  await tela.getByRole("button", { name: "Supervisão", exact: true }).click();
  await esperarBoa();
  const comando = (alvo) => tela.locator('[data-alvo="' + alvo + '"]');
  const evento = (texto) => contem(tela.locator("#retorno"), texto);
  if (detalhado) {
    const cadastro = await p.context().newPage();
    await cadastro.goto(new URL("data_sources.shtm", p.url()).href);
    const fonte = cadastro
      .locator('tr[id^="dataSourceRow"]')
      .filter({ hasText: "TQ-100 · Aquisição" })
      .locator('img[onclick^="toggleDataSource("]');
    await fonte.click();
    await contem(tela.locator("#qualidade"), "Aquisição pausada");
    assert.ok(await comando("modo_automatico").first().isDisabled());
    await captura("pausa");
    await fonte.click();
    await esperarBoa();
    await cadastro.close();
    await alterar({ foto: { nivel: 91 } });
    await contem(tela.locator("#alarmes li"), "Nível ≥ 90%");
    const alarme = tela
      .locator("#alarmes li")
      .filter({ hasText: "Nível ≥ 90%" });
    await alarme.getByRole("button", { name: "Reconhecer" }).click();
    await contem(alarme, "reconhecido");
    assert.equal(await tela.locator("#alarmes li").filter({ hasText: "Nível ≥ 90%" }).count(), 1);
    await captura("alarme-reconhecido");
    await alterar({ foto: { nivel: 57.5 }, flags: { falha: true } });
    await contem(tela.locator("#qualidade"), /Falha|Vencida/);
    assert.ok(await comando("modo_automatico").first().isDisabled());
    await captura("falha");
    await alterar({ flags: { falha: false } });
    await esperarBoa();
    await captura("recuperacao");
    await alterar({ flags: { corrida_auto: true } });
    await comando("bomba_1").first().click();
    await evento("Recusado");
    assert.equal((await ler()).foto.bomba_1, 1);
    await captura("recusa-auto");
    await comando("modo_automatico").first().click();
    await evento("Confirmado");
    await comando("bomba_1").first().click();
    await evento(/Confirmado.*Bomba P-101/);
    await comando("bomba_2").first().click();
    await evento(/Confirmado.*Bomba P-102/);
    await comando("valvula_saida").last().click();
    await evento(/Confirmado.*Válvula XV-102/);
    await tela.locator("#sp").fill("63.5");
    await comando("setpoint_nivel").click();
    await evento(/Confirmado.*Referência LIC-101.SP/);
    await alterar({ foto: { trip_pressao: 1, pressao_recalque: 5.1 } });
    await contem(tela.locator("label"), "pressão > 5 bar");
    assert.ok(await comando("rearme").isDisabled());
    await captura("rearme-bloqueado");
    await alterar({ foto: { pressao_recalque: 4.9 }, flags: { perder: true } });
    await contem(tela.locator("label"), "Proteção retida — rearme disponível");
    await captura("rearme-disponivel");
    await comando("rearme").click();
    await evento("Resultado incerto");
    await captura("rearme-incerto");
    await contem(tela.locator("label"), "Pressão sem retenção");
    assert.ok(await comando("rearme").isDisabled());
    await tela.locator("#consultar").click();
    await evento("Resultado incerto");
    // Só uma nova retenção autoriza um segundo pulso, com outro UUID.
    await alterar({ foto: { trip_pressao: 1, pressao_recalque: 4.8 } });
    await contem(tela.locator("label"), "Proteção retida — rearme disponível");
    await comando("rearme").click();
    await evento(/Confirmado.*Rearme de pressão/);
    const fim = await ler(),
      pulsos = Object.values(fim.eventos).filter(
        (e) => e.alvo === "rearme" && e.id > qtdEventosInicial,
      );
    const incerto = pulsos.find((e) => e.resultado === "incerto");
    assert.ok(incerto);
    assert.equal(pulsos.length, 2);
    assert.ok(fim.chegadas.some((c) => c.id === incerto.intencao && !c.novo));
  } else {
    await comando("modo_automatico").first().click();
    await evento(/Confirmado.*Modo HS-100/);
  }
  return { atuais: reg, tendencias: curvas };
}

async function main() {
  const b = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || undefined,
    headless: true,
  });
  try {
    await alterar({
      foto: {
        nivel: 57.5,
        vazao_entrada: 14.25,
        vazao_saida: 0,
        pressao_recalque: 3.75,
        setpoint_nivel: 62.5,
        bomba_1: 1,
        bomba_2: 1,
        valvula_saida: 0,
        modo_automatico: 0,
        trip_nivel: 0,
        trip_pressao: 0,
      },
      flags: {
        perder: false,
        falha_hist: false,
        falha: false,
        corrida_auto: false,
      },
    });
    qtdEventosInicial = Object.keys((await ler()).eventos).length;
    await esperar(2400);
    const propria = await abrir(b, 19200);
    const principal = await operar(propria, true);
    const outra = await abrir(b, 19201);
    const restaurada = await operar(outra, false);
    await fs.writeFile(
      path.join(saida, "navegador.json"),
      JSON.stringify(
        {
          utc: new Date().toISOString(),
          versao: b.version(),
          resolucao: "1440x1080",
          principal,
          restaurada,
          stub: await ler(),
        },
        null,
        2,
      ),
    );
    console.log(
      "18 representações, confirmações, recusa, alarmes e perda de resposta verificadas.",
    );
  } finally {
    await b.close();
  }
}
let qtdEventosInicial;
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});

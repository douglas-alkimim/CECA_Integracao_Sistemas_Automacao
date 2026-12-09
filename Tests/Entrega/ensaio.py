"""Cronometra falas reais em pt-BR junto às operações de uma bancada restaurada."""

import argparse
import base64
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import wave

from playwright.sync_api import sync_playwright


RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "Tests" / "Integracao"))
from operador import Ensaio, agora


SINTESE = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voz = $s.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'pt-BR'
    } | Select-Object -First 1
    if (-not $voz) { throw 'Instale uma voz SAPI do Windows em português do Brasil.' }
    $s.SelectVoice($voz.VoiceInfo.Name)
    $s.Rate = 0
    $s.Volume = 100
    $blocos = Get-Content -LiteralPath $env:TQ_FALAS -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($bloco in $blocos) {
        $s.SetOutputToWaveFile($bloco.arquivo)
        $s.Speak([string]$bloco.fala)
        $s.SetOutputToNull()
    }
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
    Write-Output $voz.VoiceInfo.Name
} finally { $s.Dispose() }
"""


def salvar(caminho, dados):
    """Preserva evidências em JSON UTF-8 legível."""
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf8")


def ler_blocos(roteiro):
    """Extrai somente a fala em citação de cada um dos seis capítulos numerados."""
    blocos = []
    ativo = None
    for linha in roteiro.splitlines():
        if linha.startswith("## "):
            titulo = re.fullmatch(r"## ([1-6])\. (.+)", linha)
            ativo = None
            if titulo:
                ativo = {"numero": int(titulo[1]), "titulo": titulo[2], "fala": ""}
                blocos.append(ativo)
        elif ativo and linha.startswith("> "):
            ativo["fala"] += linha[2:] + " "
    if [b["numero"] for b in blocos] != list(range(1, 7)) or not all(b["fala"].strip() for b in blocos):
        raise ValueError("O roteiro precisa dos seis capítulos ordenados com citações para narrar.")
    return blocos


def sintetizar(saida, blocos):
    """Gera um WAV por fala usando a velocidade padrão da voz SAPI pt-BR."""
    for b in blocos:
        b["arquivo"] = str(saida / f"fala-{b['numero']:02}.wav")
    falas = saida / "falas.json"
    salvar(falas, blocos)
    comando = base64.b64encode(SINTESE.encode("utf-16le")).decode("ascii")
    processo = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", comando],
        env={**os.environ, "TQ_FALAS": str(falas)}, capture_output=True, check=False,
    )
    if processo.returncode:
        raise RuntimeError(processo.stderr.decode("utf8", errors="replace")[-3000:])
    return processo.stdout.decode("utf8").strip()


def tocar(pagina, bloco, saida, complemento):
    """Abre o cartão da exposição e inicia reprodução local integral a 1×."""
    wav = Path(bloco["arquivo"])
    with wave.open(str(wav), "rb") as audio:
        duracao = audio.getnframes() / audio.getframerate()
    cartao = saida / f"cartao-{bloco['numero']:02}.html"
    cartao.write_text(
        '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>TQ-100</title>'
        '<style>body{font:24px system-ui;max-width:48em;margin:3em auto;color:#243038}'
        'img{max-width:100%;max-height:68vh;object-fit:contain}h1{font-size:1.5em}</style>'
        f'<h1>{html.escape(bloco["titulo"])}</h1>{complemento}'
        f'<audio controls muted src="{wav.name}"></audio></html>', encoding="utf8",
    )
    pagina.goto(cartao.as_uri())
    pagina.locator("audio").evaluate("async a => {a.playbackRate=1; await a.play()}")
    return duracao


def fim_da_fala(pagina, duracao):
    """Confere o fim do áudio e a posição efetivamente alcançada no navegador."""
    pagina.wait_for_function("document.querySelector('audio').ended", timeout=int((duracao + 25) * 1000))
    lido = pagina.locator("audio").evaluate("a=>({posicao:a.currentTime,velocidade:a.playbackRate,fim:a.ended})")
    if not lido["fim"] or lido["velocidade"] != 1 or abs(lido["posicao"] - duracao) > 0.1:
        raise RuntimeError(f"Reprodução incompleta de áudio: {lido}")
    return lido


def conteudos(saida):
    """Prepara cartões portáteis que acompanham as falas do ensaio."""
    from shutil import copyfile

    foto = "sinotico.png"
    copyfile(RAIZ / "docs/aceite/integracao/telas/integrado-st-supervisao.png", saida / foto)
    return [
        f'<img src="{foto}" alt="Supervisão do TQ-100 na bancada integrada">',
        "<p>G(s) = 5/s</p><p>L[k+1] = sat(L[k] + (5/12) · (Qe − Qs))</p>"
        "<p>50 → 52,5 → 55 → 57,5 %</p>",
        "<ol><li>P-101 liga abaixo de SP − 8.</li><li>P-101 desliga acima de SP + 4.</li>"
        "<li>P-102 atua abaixo de SP − 20 e desliga ao alcançar SP.</li>"
        "<li>XV-102 fecha abaixo de 10 % e abre acima de 20 %.</li>"
        "<li>Proteção alta a partir de 95 %, liberação abaixo de 85 %.</li>"
        "<li>Pressão acima de 5 bar retém proteção até o rearme seguro.</li></ol>",
        "<p>Streamlit e ScadaBR ↔ REST ↔ FastAPI ↔ Modbus TCP ↔ equipamento</p>"
        "<p>FastAPI ↔ SQLAlchemy ↔ SQLite</p>",
        "<p>Operação das duas sessões no navegador. Nove indicações atuais e nove tendências por IHM.</p>",
        "<p>Leitura do histórico e dos eventos gravados no backend restaurado.</p>",
    ]


def conferir_persistencia(operador, inicial):
    """Recupera a amostra integral e os resultados dos cliques pela auditoria REST."""
    historico = operador.get("/planta/medicoes/historico?quantidade=5000")
    atual = next(a for a in historico if a["id"] == inicial["id"])
    if atual != inicial:
        raise RuntimeError(f"Medição {inicial['id']} mudou durante a apresentação.")
    eventos = {e["id"]: e for e in operador.get("/planta/eventos?quantidade=100")}
    comandos = operador.reg["comandos"]
    for cmd in comandos:
        if eventos[cmd["id"]] != cmd or cmd["resultado"] != "confirmado":
            raise RuntimeError(f"Evento divergente: {cmd['id']}")
    if {e["origem"].lower() for e in comandos} != {"streamlit", "scadabr"}:
        raise RuntimeError("A auditoria precisa conter comandos das duas origens.")
    return {"medicao_antes": inicial, "medicao_depois": atual, "eventos_confirmados": comandos}


def apresentar(cfg, browser, blocos, voz):
    """Executa os seis blocos e mede a exposição junto à operação da bancada."""
    saida = cfg.saida
    cfg.modo = "restauro"
    cfg.saida = saida / "operador"
    operador = Ensaio(cfg, browser)
    pagina = browser.new_page()
    cartoes = conteudos(saida)
    prova = {"voz": voz, "inicio": agora(), "blocos": [], "cronometro": "time.monotonic",
             "velocidade_sapi": 0, "chromium": browser.version, "limite_s": 1200,
             "roteiro_sha256": hashlib.sha256((RAIZ / "docs/apresentacao.md").read_bytes()).hexdigest()}
    inicio = time.monotonic()
    try:
        for bloco, cartao in zip(blocos, cartoes, strict=True):
            marco = time.monotonic()
            duracao = tocar(pagina, bloco, saida, cartao)
            numero = bloco["numero"]
            print(f"{agora()} · {numero}/6 · {bloco['titulo']} · áudio {duracao:.1f} s", flush=True)
            if numero == 1:
                inicial = operador.get("/planta/medicoes/historico?quantidade=1")[-1]
                acao = f"Sinótico e primeira medição da bancada, ID {inicial['id']}."
            elif numero == 5:
                operador.normal()
                operador.reg["resultado"] = "aprovado"
                acao = "Chromium exercitou 36 representações e controles nas duas IHMs."
                prova["representacoes"] = len(operador.reg["matriz"])
                if prova["representacoes"] != 36:
                    raise RuntimeError("Matriz de supervisão incompleta.")
            elif numero == 6:
                prova["persistencia"] = conferir_persistencia(operador, inicial)
                acao = "Recuperados os mesmos campos da medição inicial e os eventos dos dois operadores."
            else:
                acao = "Cartão técnico aberto durante a exposição."
            reproducao = fim_da_fala(pagina, duracao)
            prova["blocos"].append({"numero": numero, "titulo": bloco["titulo"], "wav": Path(bloco["arquivo"]).name,
                                    "segundos_wav": round(duracao, 3), "reproducao": reproducao,
                                    "segundos_decorridos": round(time.monotonic() - marco, 3), "acao": acao})
        if time.monotonic() - inicio > prova["limite_s"]:
            raise RuntimeError("A exposição excedeu vinte minutos.")
        prova["resultado"] = "aprovado"
    except Exception as exc:
        prova.update(resultado="falhou", erro=repr(exc))
        raise
    finally:
        prova.update(fim=agora(), segundos_decorridos=round(time.monotonic() - inicio, 3))
        salvar(saida / "apresentacao.json", prova)
        operador.fechar()
        pagina.close()
    segundos = prova["segundos_decorridos"]
    linhas = ["# Ensaio individual cronometrado", "",
              f"Exposição técnica de **{int(segundos // 60)} min {segundos % 60:.1f} s**. Limite de 20 min.",
              f"A voz Windows {voz} narrou seis blocos em pt-BR, com reprodução local a 1×. "
              "O Chromium operou as duas IHMs e as ações de campo durante a exposição. "
              "A síntese e a preparação da bancada antecederam a medição.", "",
              "| Bloco | Áudio | Tempo decorrido | Evidência |", "|---|---:|---:|---|"]
    for b in prova["blocos"]:
        linhas.append(f"| {b['numero']}. {b['titulo']} | [{b['segundos_wav']:.1f} s]({b['wav']}) "
                      f"| {b['segundos_decorridos']:.1f} s | {b['acao']} |")
    linhas.extend(["", "A [matriz de operação](operador/restauro.md) reúne as 36 representações e a "
                  "confirmação dos comandos. O [registro integral](apresentacao.json) guarda a medição "
                  "comparada, a auditoria e as posições finais do reprodutor por bloco."])
    (saida / "apresentacao.md").write_text("\n".join(linhas) + "\n", encoding="utf8")
    print(f"Ensaio aprovado em {segundos:.1f} s.", flush=True)


def principal():
    """Seleciona saída e instalação e permite testar previamente o áudio local."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--preflight", action="store_true", help="testa somente voz e reprodução com fala curta")
    parser.add_argument("--chromium", default=os.getenv("TQ_TEST_CHROMIUM") or os.getenv("CHROMIUM_PATH"))
    cfg = parser.parse_args()
    cfg.saida = cfg.saida.resolve()
    cfg.saida.mkdir(parents=True, exist_ok=True)
    cfg.api = os.getenv("TQ_TEST_API", "http://127.0.0.1:19400")
    cfg.streamlit = os.getenv("TQ_TEST_STREAMLIT", "http://127.0.0.1:19401")
    cfg.scada = os.getenv("TQ_TEST_SCADA", "http://127.0.0.1:19402/ScadaBR")
    blocos = ler_blocos((RAIZ / "docs/apresentacao.md").read_text(encoding="utf8"))
    if cfg.preflight:
        blocos = [{"numero": 0, "titulo": "Verificação de áudio", "fala": "Teste de reprodução em português."}]
    voz = sintetizar(cfg.saida, blocos)
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(headless=True, executable_path=cfg.chromium,
                                       args=["--autoplay-policy=no-user-gesture-required"])
        try:
            if cfg.preflight:
                pagina = navegador.new_page()
                duracao = tocar(pagina, blocos[0], cfg.saida, "")
                print(voz, fim_da_fala(pagina, duracao), flush=True)
            else:
                apresentar(cfg, navegador, blocos, voz)
        finally:
            navegador.close()


if __name__ == "__main__":
    principal()

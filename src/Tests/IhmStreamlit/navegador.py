"""Ensaio reproduzível do Streamlit real com duas sessões Chromium e API de bancada."""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright
from stub import Bancada, servidor

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "src/Apps/IhmStreamlit"


def executar(saida, executavel):
    """Executa tarefas de operador e grava as capturas e chamadas observadas.

    Args:
        saida: Diretório para evidências e capturas.
        executavel: Caminho opcional para o Chromium local.

    Raises:
        RuntimeError: O serviço da bancada falhou durante o ensaio.
    """
    saida.mkdir(parents=True, exist_ok=True)
    b = Bancada()
    http = servidor(b,19101)
    thread=Thread(target=http.serve_forever,daemon=True)
    thread.start()
    env = dict(os.environ, API_URL="http://127.0.0.1:19101", PYTHONDONTWRITEBYTECODE="1")
    log = (saida/"streamlit.log").open("w",encoding="utf8")
    processo=subprocess.Popen([sys.executable,"-B","-m","streamlit","run","main.py","--server.address=127.0.0.1","--server.port=19102","--server.headless=true"],cwd=APP,env=env,stdout=log,stderr=subprocess.STDOUT)
    rel={"tarefas":[], "matriz":{}, "inicio":datetime.now(timezone.utc).isoformat()}
    def coletas():
        """Conta somente as chamadas de aquisição recebidas.

        Returns:
            Total de requisições à rota de medição atual.
        """
        return sum("/medicoes/atual" in c["rota"] for c in b.chamadas)
    def marcar(tarefa, **valores):
        """Registra a tarefa e a quantidade de aquisições observada.

        Args:
            tarefa: Descrição da ação observada.
            **valores: Resultados associados a esta tarefa.
        """
        rel["tarefas"].append(dict(tarefa=tarefa,coletas=coletas(),**valores))
    def cadastro(p, rotulo, valor):
        """Seleciona uma opção de um campo do Streamlit.

        Args:
            p: Página do navegador que contém o controle.
            rotulo: Texto acessível do seletor.
            valor: Valor solicitado pelo operador.
        """
        controle = p.get_by_test_id("stSelectbox").filter(has=p.get_by_text(rotulo,exact=True))
        controle.locator("[data-baseweb='select']").click()
        p.get_by_role("option", name=valor,exact=True).click()
    def visivel(p, texto):
        """Espera o texto exato aparecer na tela.

        Args:
            p: Página do navegador que contém o controle.
            texto: Texto visível do elemento procurado.
        """
        expect(p.get_by_text(texto,exact=True).first).to_be_visible(timeout=18000)
    def escolher(p, texto):
        """Clica no primeiro controle com o texto informado.

        Args:
            p: Página do navegador que contém o controle.
            texto: Texto visível do elemento procurado.
        """
        p.get_by_text(texto,exact=True).first.click()
    def captura(p, nome):
        """Guarda uma imagem estável da tela ou do componente.

        Args:
            p: Página do navegador que contém o controle.
            nome: Nome da evidência sem extensão.
        """
        p.screenshot(path=str(saida/(nome+".png")),full_page=True, timeout=20000,animations="disabled")
    try:
        for _ in range(80):
            if processo.poll() is not None:
                raise RuntimeError("Streamlit encerrou. Consulte streamlit.log.")
            try:
                with urlopen("http://127.0.0.1:19102/_stcore/health",timeout=0.5) as r:
                    if r.status==200: break
            except OSError:
                time.sleep(0.25)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,executable_path=executavel)
            rel["navegador"]=browser.version
            primeira=browser.new_context(viewport={"width":1440,"height":1000},locale="pt-BR")
            p=primeira.new_page()
            p.goto("http://127.0.0.1:19102")
            visivel(p,"Indicadores atuais")
            expect(p.locator("[data-indicador]")).to_have_count(9)
            expect(p.get_by_role("img",name="Sinótico do TQ-100")).to_be_visible()
            valores=["57,5 %","14,25 m³/h","0 m³/h","3,75 bar","62,5 %","Ligada","Ligada","Fechada","Manual"]
            for i,expected in enumerate(valores):
                item=p.locator("[data-indicador]").nth(i)
                expect(item.locator("b")).to_have_text(expected)
                rel["matriz"][f"ST-A{i+1}"]={"tag":item.locator("small").first.inner_text(),"valor":expected,"captura":"indicadores.png"}
            captura(p,"normal")
            p.locator(".tq-grade").screenshot(path=str(saida/"indicadores.png"))
            escolher(p,"Pausar aquisição")
            time.sleep(0.8)
            a=coletas()
            escolher(p,"Tendências")
            visivel(p,"Tendências de processo")
            p.get_by_role("button",name="Consultar histórico").click()
            expect(p.locator("[data-tendencia]")).to_have_count(9)
            series_esperadas = [
                ["55 %","54 %","57,5 %"], ["10 m³/h","0 m³/h","14,25 m³/h"],
                ["4 m³/h","2 m³/h","0 m³/h"], ["2,1 bar","0,2 bar","3,75 bar"],
                ["60 %","60 %","62,5 %"], ["Ligada","Desligada","Ligada"],
                ["Desligada","Desligada","Ligada"], ["Aberta","Aberta","Fechada"],
                ["Automático","Manual","Manual"],
            ]
            for i,expected in enumerate(valores):
                item=p.locator("[data-tendencia]").nth(i)
                expect(item.locator("b")).to_have_text(expected)
                expect(item.locator("circle")).to_have_count(3)
                titulos=item.locator("circle title").all_text_contents()
                assert [s.split(" · ")[-1] for s in titulos]==series_esperadas[i]
                linha=item.locator('path[stroke="#344f60"]').get_attribute("d")
                assert ("H" in linha and "V" in linha) if i>=4 else ("L" in linha)
                fonte=item.locator("svg text").first.evaluate(
                    "(e) => parseFloat(getComputedStyle(e).fontSize)*e.getScreenCTM().a")
                assert fonte >= 11, f"Rótulo pequeno em {i}: {fonte:.1f} px"
                tag=rel["matriz"][f"ST-A{i+1}"]["tag"]
                rel["matriz"][f"ST-H{i+1}"]={"tag":tag,"amostras":titulos,"fonte_eixo_px":round(fonte,2),"captura":"tendencias.png"}
            p.locator(".tq-grade").screenshot(path=str(saida/"tendencias.png"))
            time.sleep(5.3)
            assert coletas()==a,(coletas(),a)
            marcar("Pausa, navegação e consulta passiva; nove atuais e nove tendências conferidos")
            b.historico="falha"
            p.get_by_role("button",name="Consultar histórico").click()
            visivel(p,"Histórico indisponível.")
            captura(p,"historico-indisponivel")
            b.historico="vazio"
            p.get_by_role("button",name="Consultar histórico").click()
            visivel(p,"Sem amostras no intervalo.")
            b.historico="ok"
            p.get_by_role("button",name="Consultar histórico").click()
            expect(p.locator("[data-tendencia]")).to_have_count(9)
            escolher(p,"Supervisão")
            b.atual=705
            escolher(p,"Pausar aquisição")
            cadastro(p,"Período de aquisição","1 s")
            expect(p.locator(".tq-al").filter(has_text="Nível ≥ 90%")).to_be_visible(timeout=15000)
            captura(p,"alarme")
            escolher(p,"Pausar aquisição")
            time.sleep(0.7)
            a=coletas()
            p.get_by_role("button",name="Reconhecer alarmes").click()
            expect(p.locator(".tq-al").filter(has_text="Intertravamento de nível ativo")).to_contain_text("reconhecido", timeout=12000)
            assert coletas()==a
            segunda=browser.new_context(viewport={"width":1440,"height":1000},locale="pt-BR")
            p2=segunda.new_page()
            p2.goto("http://127.0.0.1:19102")
            expect(p2.locator(".tq-al").first).to_be_visible(timeout=15000)
            a=coletas()
            time.sleep(5.8)
            assert a < coletas() <= a+4
            marcar("Reconhecimento e pausa da sessão A não alteram a sessão B",diferenca=coletas()-a)
            escolher(p2,"Pausar aquisição")
            time.sleep(0.7)
            a=coletas()
            time.sleep(2.2)
            assert a==coletas()
            segunda.close()
            escolher(p,"Pausar aquisição")
            b.erro="atual_lenta"
            visivel(p,"Falha de aquisição")
            expect(p.get_by_role("button",name="Enviar pedido")).to_be_disabled()
            for _ in range(5):
                expect(p.get_by_text("Comando bloqueado até obter uma leitura atual válida.",exact=True)).to_be_visible()
                expect(p.get_by_role("button",name="Enviar pedido")).to_be_disabled()
                time.sleep(0.5)
            captura(p,"falha")
            b.atual,b.erro=703,"vencida"
            visivel(p,"Vencida")
            expect(p.get_by_role("button",name="Enviar pedido")).to_be_disabled()
            b.erro=None
            visivel(p,"Boa")
            expect(p.get_by_role("button",name="Enviar pedido")).to_be_enabled()
            captura(p,"recuperacao")
            marcar("Falha explícita, vencimento e recuperação em ciclos de 1 s")
            cadastro(p,"Equipamento ou ação","Bomba P-101")
            b.comando="lento"
            p.get_by_role("button",name="Enviar pedido").click()
            visivel(p,"Pedido em andamento — aguardando resposta da supervisão.")
            visivel(p,"Confirmado")
            b.comando="recusa"
            p.get_by_role("button",name="Enviar pedido").click()
            visivel(p,"Recusado")
            captura(p,"recusa")
            b.atual=708
            cadastro(p,"Equipamento ou ação","Rearme de pressão")
            visivel(p,"Rearme exige proteção retida e pressão ≤ 5 bar.")
            expect(p.get_by_role("button",name="Enviar pedido")).to_be_disabled()
            b.atual=709
            expect(p.get_by_role("button",name="Enviar pedido")).to_be_enabled(timeout=15000)
            b.comando="perda"
            p.get_by_role("button",name="Enviar pedido").click()
            visivel(p,"Resultado incerto")
            p.get_by_role("button",name="Consultar andamento").click()
            visivel(p,"Resposta de campo perdida.")
            captura(p,"pulso-incerto")
            assert sum(e["rota"]=="/planta/comandos/rearme" for e in b.chamadas)==1
            marcar("Pedido pendente, confirmação, recusa e rearme com resposta perdida e consulta passiva")
            b.ajustes.clear()
            b.atual=701
            cadastro(p,"Equipamento ou ação","Bomba P-101")
            visivel(p,"Atuação disponível em modo manual.")
            expect(p.get_by_role("button",name="Enviar pedido")).to_be_disabled()
            marcar("Atuação em AUTO bloqueada com explicação")
            primeira.close()
            browser.close()
        rel["resultado"]="aprovado"
    finally:
        rel["fim"]=datetime.now(timezone.utc).isoformat()
        rel["chamadas"]=b.chamadas
        (saida/"navegador.json").write_text(json.dumps(rel,ensure_ascii=False,indent=2),encoding="utf8")
        processo.terminate()
        processo.wait(timeout=15)
        log.close()
        http.shutdown()
        http.server_close()
        thread.join()
    print(f"OK · {len(rel['matriz'])} gráficos · {len(b.chamadas)} chamadas · {rel['navegador']}")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida",type=Path,default=ROOT/"dist/verificacao/aceite/streamlit")
    parser.add_argument("--chromium",default=None,help="Caminho opcional de Chromium já instalado")
    args=parser.parse_args()
    executar(args.saida,args.chromium)

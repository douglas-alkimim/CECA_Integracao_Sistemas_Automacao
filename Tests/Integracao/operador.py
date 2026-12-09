"""Ensaio das duas IHMs já integradas, com comandos de operador e comparação com o histórico real."""
import argparse
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from playwright.sync_api import TimeoutError as TempoDeInteracao
from playwright.sync_api import expect, sync_playwright


LOCAL = ZoneInfo("America/Sao_Paulo")
ESTADOS = {"bomba_1": ("Desligada","Ligada"), "bomba_2": ("Desligada","Ligada"),
           "valvula_saida": ("Fechada","Aberta"), "modo_automatico": ("Manual","Automático")}
ALVOS_ST = {"modo_automatico":"Modo HS-100", "bomba_1":"Bomba P-101", "bomba_2":"Bomba P-102",
            "valvula_saida":"Válvula XV-102", "setpoint_nivel":"Referência LIC-101.SP", "rearme":"Rearme de pressão"}


def agora():
    """Obtém instante de observação com offset do ensaio."""
    return datetime.now(LOCAL).isoformat(timespec="milliseconds")


def valor_exibido(texto, chave):
    """Interpreta o número, a unidade ou o estado exibido ao operador."""
    texto = texto.strip()
    if chave in ESTADOS and texto in ESTADOS[chave]:
        return ESTADOS[chave].index(texto)
    return float(texto.split()[0].replace(",", "."))


def selecionar(pagina, rotulo, opcao):
    """Utiliza o seletor acessível da entrada Streamlit."""
    controle = pagina.get_by_test_id("stSelectbox").filter(has=pagina.get_by_text(rotulo,exact=True))
    controle.locator("[data-baseweb='select']").click()
    pagina.get_by_role("option", name=opcao, exact=True).click()


class Ensaio:
    """Coordena observações passivas e cliques reais no perfil acadêmico local."""

    def __init__(self, cfg, browser):
        self.cfg = cfg
        self.out = cfg.saida
        self.out.mkdir(parents=True,exist_ok=True)
        self.contexto = browser.new_context(viewport={"width":1440,"height":1080},
                                            locale="pt-BR", timezone_id="America/Sao_Paulo")
        self.st = self.contexto.new_page()
        self.sc = self.contexto.new_page()
        self.tela = self.sc.frame_locator('iframe[title="TQ-100"]')
        self.marco = time.monotonic()
        self.reg = {"modo":cfg.modo,"inicio":agora(),"navegador":browser.version,"janela":[1440,1080],
                    "tarefas":[],"matriz":{},"comandos":[]}
        self.catalogo = self.get("/planta/variaveis")
        assert len(self.catalogo)==9

    def get(self, caminho):
        """Obtém evidência de API em operação passiva para não criar amostras."""
        permitidos = ("/planta/variaveis","/planta/medicoes/historico","/planta/eventos","/planta/comandos/intencoes/")
        if not caminho.startswith(permitidos):
            raise ValueError(caminho)
        with urlopen(Request(self.cfg.api.rstrip("/")+caminho,headers={"Cache-Control":"no-store"}),timeout=8) as r:
            return json.load(r)

    def anotar(self, tarefa, **dados):
        self.reg["tarefas"].append({"tarefa":tarefa,"instante":agora(),**dados})

    def abrir(self):
        """Abre as duas sessões pelo mesmo caminho documentado para o operador."""
        self.st.goto(self.cfg.streamlit)
        self.sc.goto(self.cfg.scada.rstrip("/")+"/login.htm")
        self.sc.locator("#username").fill(os.getenv("SCADABR_USER","admin"))
        self.sc.locator("#password").fill(os.getenv("SCADABR_PASSWORD","admin"))
        self.sc.locator("#submit").click()
        self.sc.wait_for_url("**/views.shtm*",timeout=40000)
        selecionar(self.st,"Período de aquisição","2 s")
        self.boa()
        self.anotar("Sessões abertas com as duas supervisões exibindo qualidade Boa")

    def boa(self):
        expect(self.tela.locator("#qualidade")).to_contain_text("Boa",timeout=45000)
        expect(self.st.locator(".tq-cab strong").first).to_have_text("Boa",timeout=45000)

    def captura(self, objeto, nome):
        arquivo = self.cfg.modo+"-"+nome+".png"
        objeto.screenshot(path=str(self.out/arquivo), timeout=20000,animations="disabled")
        return arquivo

    def atuais(self, nome):
        """Correlaciona os nove valores lidos e o ID obtidos no mesmo instante do DOM."""
        if nome=="Streamlit":
            raiz = self.st.locator("body")
            expect(raiz.locator("[data-indicador]")).to_have_count(9,timeout=30000)
            ident, linhas=raiz.evaluate(r"""e=>[e.querySelector('.tq-cab').innerText.match(/nº\s*(\d+)/)[1],
                [...e.querySelectorAll('[data-indicador]')].map(n=>[n.dataset.indicador,n.querySelector('small').innerText,n.querySelector('b').innerText])]""")
            foto=self.captura(self.st.locator(".tq-grade"),"st-atuais")
        else:
            raiz=self.tela.locator("body")
            expect(raiz.locator("[data-atual]")).to_have_count(9)
            ident, linhas=raiz.evaluate(r"""e=>[e.querySelector('#ultima').innerText.match(/amostra\s*(\d+)/)[1],
                [...e.querySelectorAll('[data-atual]')].map(n=>[n.dataset.atual,n.querySelector('.tag').innerText,n.querySelector('strong').innerText])]""")
            foto=self.captura(self.tela.locator("#atuais"),"sc-atuais")
        registros=self.get("/planta/medicoes/historico?quantidade=5000")
        amostra=next(l for l in registros if l["id"]==int(ident))
        assert {linha[0] for linha in linhas}==set(self.catalogo)
        for k,tag,valor in linhas:
            assert self.catalogo[k]["tag"] in tag,(k,tag)
            assert abs(valor_exibido(valor,k)-amostra[k])<=0.0051,(nome,k,valor,amostra[k])
            self.reg["matriz"][f"{nome}/atual/{k}"]={"tag":self.catalogo[k]["tag"],"id":amostra["id"],"instante":amostra["instante"],
                "exibido":valor,"referencia":amostra[k],"captura":foto}
        self.anotar("Comparação de nove indicadores atuais",ihm=nome,id=amostra["id"])

    def tendencias(self, nome):
        """Compara cada ponto histórico visível com IDs e valores do histórico REST."""
        if nome=="Streamlit":
            self.st.get_by_text("Tendências",exact=True).first.click()
            raiz=self.st.locator(".tq-tendencias")
            expect(raiz.locator("[data-tendencia]")).to_have_count(9,timeout=25000)
            linhas=raiz.evaluate("""e=>[...e.querySelectorAll('[data-tendencia]')].map(n=>[
                n.dataset.tendencia,[...n.querySelectorAll('circle title')].map(t=>t.textContent)])""")
            foto=self.captura(raiz,"st-tendencias")
            hist=self.get("/planta/medicoes/historico?quantidade=5000")
            por_instante={}
            for amostra in hist:
                por_instante.setdefault(datetime.fromisoformat(amostra["instante"]),[]).append(amostra)
            for k,pontos in linhas:
                assert pontos
                ids=[]
                for ponto in pontos:
                    data,valor=ponto.split(" · ",1)
                    candidatos=por_instante[datetime.fromisoformat(data)]
                    validos=[a for a in candidatos if (not ids or a["id"]>ids[-1]) and abs(a[k]-valor_exibido(valor,k))<=0.0051]
                    assert validos,(k,data,valor,candidatos)
                    ids.append(validos[0]["id"])
                self._curva(nome,k,ids,foto,"Instante e valor de cada marcador")
            self.st.get_by_text("Supervisão",exact=True).first.click()
        else:
            self.tela.get_by_role("button",name="Tendências",exact=True).click()
            raiz=self.tela.locator("#graficos")
            expect(raiz.locator("[data-tendencia]")).to_have_count(9,timeout=35000)
            linhas=raiz.evaluate("""e=>[...e.querySelectorAll('[data-tendencia]')].map(n=>[n.dataset.tendencia,
                     [...n.querySelectorAll('circle')].map(c=>Number(c.getAttribute('cy'))),
                     [...n.querySelectorAll('svg text')].slice(-2).map(t=>t.textContent)])""")
            foto=self.captura(raiz,"sc-tendencias")
            hist=self.get("/planta/medicoes/historico?quantidade=5000")
            qtd=len(linhas[0][1])
            assert qtd>0
            def hora(a):
                return datetime.fromisoformat(a["instante"]).astimezone(LOCAL).strftime("%H:%M:%S")
            # Os círculos do ScadaBR não expõem IDs no DOM. Identificar o recorte
            # pelo par de horários e por todas as ordenadas dos nove sinais.
            janelas=[hist[i:i+qtd] for i in range(max(0,len(hist)-qtd-25),len(hist)-qtd+1)
                if [hora(hist[i]),hora(hist[i+qtd-1])]==linhas[0][2]]
            def coincide(janela):
                for k,ys,_ in linhas:
                    f=self.catalogo[k]
                    if len(ys)!=len(janela): return False
                    for y,amostra in zip(ys,janela):
                        esperado=91-68*(amostra[k]-f["min"])/(f["max"]-f["min"])
                        if abs(y-esperado)>0.01:return False
                return True
            encontradas=[janela for janela in janelas if coincide(janela)]
            assert len(encontradas)==1,(len(encontradas),qtd,linhas[0][2],len(hist))
            ids=[a["id"] for a in encontradas[0]]
            for k,_,_ in linhas:
                self._curva(nome,k,ids,foto,"Horários da janela e coordenadas dos marcadores na escala nativa")
            self.tela.get_by_role("button",name="Supervisão",exact=True).click()
        self.anotar("Nove tendências comparadas e retorno à supervisão",ihm=nome)

    def _curva(self,nome,k,ids,foto,metodo):
        self.reg["matriz"][f"{nome}/histórico/{k}"]={"tag":self.catalogo[k]["tag"],"primeiro_id":ids[0],"ultimo_id":ids[-1],
            "quantidade":len(ids),"ids_conferidos":ids,"comparacao":metodo,"captura":foto}

    def comandar(self,nome,alvo,valor):
        """Emite um clique, exige retorno em tela e concilia com auditoria passiva."""
        existentes={e["id"] for e in self.get("/planta/eventos?quantidade=50")}
        if nome=="Streamlit":
            selecionar(self.st,"Alvo",ALVOS_ST[alvo])
            if alvo=="setpoint_nivel":
                entrada=self.st.get_by_role("spinbutton")
                entrada.fill(str(valor))
                entrada.press("Enter")
            elif alvo in ESTADOS:
                self.st.get_by_test_id("stRadio").filter(has_text="Estado solicitado").get_by_text(
                    ESTADOS[alvo][valor],exact=True).click()
            enviar=self.st.get_by_role("button",name="Enviar pedido")
            expect(enviar).to_be_enabled(timeout=25000)
            enviar.click()
            expect(self.st.get_by_text("Confirmado",exact=True)).to_be_visible(timeout=20000)
        else:
            botao=self.tela.locator(f'[data-alvo="{alvo}"]')
            if alvo in ESTADOS: botao=self.tela.locator(f'[data-alvo="{alvo}"][data-v="{valor}"]')
            if alvo=="setpoint_nivel": self.tela.locator("#sp").fill(str(valor))
            expect(botao).to_be_enabled(timeout=30000)
            botao.click()
            expect(self.tela.locator("#retorno")).to_contain_text(f"Confirmado · {alvo}",timeout=45000)
        limite=time.monotonic()+25
        while time.monotonic()<limite:
            novos=[e for e in self.get("/planta/eventos?quantidade=50") if e["id"] not in existentes and
                   e["origem"]==nome.lower() and e["alvo"]==alvo and e["solicitado"]==valor]
            if len(novos)==1 and novos[0]["resultado"]=="confirmado": break
            time.sleep(0.3)
        else: raise AssertionError((nome,alvo,valor,"evento confirmado ausente",novos))
        ev=novos[0]
        assert ev["confirmado"]==(0 if alvo=="rearme" else valor)
        assert self.get("/planta/comandos/intencoes/"+ev["intencao"])["id"]==ev["id"]
        self.reg["comandos"].append(ev)
        self.anotar("Retorno confirmado na tela e na auditoria por UUID",ihm=nome,alvo=alvo,evento=ev["id"])
        return ev

    def pausar_fontes(self):
        """Confere mudança de estado das duas fontes e restaura a coleta nativa."""
        self.st.get_by_text("Pausar aquisição",exact=True).click()
        expect(self.st.locator(".tq-cab")).to_contain_text("Pausada")
        cadastro=self.contexto.new_page()
        try:
            cadastro.goto(self.cfg.scada.rstrip("/")+"/data_sources.shtm")
            fonte=cadastro.locator('tr[id^="dataSourceRow"]').filter(has_text="TQ-100 · Aquisição").locator('img[onclick^="toggleDataSource("]')
            fonte.click()
            try:
                expect(self.tela.locator("#qualidade")).to_contain_text("Aquisição pausada",timeout=20000)
                id_antes=self.get("/planta/medicoes/historico?quantidade=1")[-1]["id"]
                time.sleep(6)
                id_depois=self.get("/planta/medicoes/historico?quantidade=1")[-1]["id"]
                assert id_antes==id_depois,(id_antes,id_depois)
                self.anotar("Ambas as coletas pausadas, sem nova amostra em seis segundos",id=id_depois)
            finally:
                fonte.click()
        finally:
            cadastro.close()
            self.st.get_by_text("Pausar aquisição",exact=True).click()
        self.boa()

    def recusa_concorrente(self):
        """Troca o modo no ScadaBR e exerce a proteção sobre uma leitura MANUAL anterior."""
        selecionar(self.st,"Período de aquisição","10 s")
        selecionar(self.st,"Alvo",ALVOS_ST["bomba_1"])
        enviar=self.st.get_by_role("button",name="Enviar pedido")
        expect(enviar).to_be_enabled(timeout=20000)
        self.st.get_by_text("Pausar aquisição",exact=True).click()
        try:
            # A coleta voluntariamente pausada retém um curto intervalo de
            # validade. O outro operador muda o modo antes da próxima leitura.
            self.comandar("ScadaBR","modo_automatico",1)
            expect(enviar).to_be_enabled(timeout=3000)
            anteriores={e["id"] for e in self.get("/planta/eventos?quantidade=25")}
            enviar.click()
            expect(self.st.get_by_text("Recusado",exact=True)).to_be_visible(timeout=15000)
            recusas=[e for e in self.get("/planta/eventos?quantidade=25") if e["id"] not in anteriores
                     and e["origem"]=="streamlit" and e["alvo"]=="bomba_1" and e["resultado"]=="recusado"]
            assert len(recusas)==1,recusas
            self.reg["comandos"].append(recusas[0])
            self.anotar("Atuação recusada após outra IHM selecionar AUTO",evento=recusas[0]["id"],
                         motivo=recusas[0]["descricao"],captura=self.captura(self.st,"recusa-auto"))
        finally:
            self.st.get_by_text("Pausar aquisição",exact=True).click()
            selecionar(self.st,"Período de aquisição","2 s")

    def normal(self):
        """Executa matriz e comandos reais das duas origens em bancada normal."""
        self.abrir()
        for nome in ("Streamlit","ScadaBR"):
            self.atuais(nome)
            self.tendencias(nome)
        assert len(self.reg["matriz"])==36
        self.boa()
        self.comandar("Streamlit","modo_automatico",0)
        anterior=self.get("/planta/medicoes/historico?quantidade=1")[-1]["setpoint_nivel"]
        novo=62.5 if anterior!=62.5 else 61.5
        self.comandar("ScadaBR","setpoint_nivel",novo)
        if self.cfg.modo=="integrado":
            self.comandar("Streamlit","bomba_1",0)
            self.comandar("ScadaBR","valvula_saida",1)
            self.pausar_fontes()
            self.recusa_concorrente()
        self.comandar("ScadaBR","setpoint_nivel",anterior)
        self.comandar("Streamlit","modo_automatico",1)
        if self.cfg.modo=="integrado":
            selecionar(self.st,"Alvo","Bomba P-101")
            expect(self.st.get_by_role("button",name="Enviar pedido")).to_be_disabled(timeout=25000)
            expect(self.tela.locator('[data-alvo="bomba_1"]').first).to_be_disabled(timeout=25000)
            self.anotar("AUTO bloqueia atuação manual de bomba nas duas vistas")
        self.captura(self.st,"st-supervisao")
        self.captura(self.sc,"sc-supervisao")

    def fase(self,nome):
        """Entrega ao integrador o controle de cada perturbação fora das IHMs."""
        pronto=self.cfg.controle/(nome+".pronto")
        pronto.write_text(agora(),encoding="utf8")
        print("Aguardando",nome,flush=True)
        limite=time.monotonic()+self.cfg.espera
        while not (self.cfg.controle/(nome+".ok")).is_file():
            if time.monotonic()>limite: raise TimeoutError(nome)
            time.sleep(0.4)

    def recusa_scada(self):
        """Opera duas estações durante a janela entre amostras nativas."""
        botao=self.tela.locator('[data-alvo="bomba_1"][data-v="0"]')
        for tentativa in range(3):
            self.comandar("Streamlit","modo_automatico",0)
            expect(botao).to_be_enabled(timeout=20000)
            self.st.get_by_test_id("stRadio").filter(has_text="Estado solicitado").get_by_text(
                "Automático",exact=True).click()
            def identificador():
                return int(re.search(r"amostra\s*(\d+)",self.tela.locator("#ultima").inner_text())[1])
            anterior=identificador()
            fim=time.monotonic()+12
            while identificador()==anterior and time.monotonic()<fim:
                time.sleep(0.06)
            existentes={e["id"] for e in self.get("/planta/eventos?quantidade=50")}
            self.st.get_by_role("button",name="Enviar pedido").click()
            fim=time.monotonic()+6
            while time.monotonic()<fim:
                recentes=self.get("/planta/eventos?quantidade=8")
                if any(e["id"] not in existentes and e["origem"]=="streamlit" and
                       e["alvo"]=="modo_automatico" and e["confirmado"]==1 for e in recentes):
                    break
                time.sleep(0.04)
            else: raise AssertionError("O outro operador não confirmou AUTO antes do pedido de bomba.")
            try:
                botao.click(timeout=1400)
            except TempoDeInteracao:
                continue
            fim=time.monotonic()+18
            while time.monotonic()<fim:
                eventos=[e for e in self.get("/planta/eventos?quantidade=50") if e["id"] not in existentes
                         and e["origem"]=="scadabr" and e["alvo"]=="bomba_1"]
                if eventos and eventos[0]["resultado"] not in ("pendente","incerto"): break
                time.sleep(0.25)
            if eventos and eventos[0]["resultado"]=="recusado":
                ev=eventos[0]
                expect(self.tela.locator("#retorno")).to_contain_text("Recusado",timeout=20000)
                assert self.get("/planta/comandos/intencoes/"+ev["intencao"])["id"]==ev["id"]
                self.reg["comandos"].append(ev)
                self.anotar("Pedido nativo recusado após o outro operador selecionar AUTO",ihm="ScadaBR",
                             evento=ev["id"],tentativa=tentativa+1,captura=self.captura(self.sc,"recusa-scada"))
                return
        raise AssertionError("A recusa pela segunda origem não foi demonstrada nas janelas de coleta.")

    def alarmes(self):
        """Exerce reconhecimento, falha e recuperação com estímulos externos sincronizados."""
        if self.cfg.controle is None: raise ValueError("--controle é necessário em alarmes")
        self.cfg.controle.mkdir(parents=True,exist_ok=True)
        if any(self.cfg.controle.glob("*.ok")): raise ValueError("Usar uma pasta de controle nova.")
        self.abrir()
        self.recusa_scada()
        condicoes=(
            ("01-alto",("nível muito alto","proteção de nível"),("Nível ≥ 90%","Proteção de nível")),
            ("02-baixo",("nível baixo","desvio acima de 20"),("Nível < 20%","Desvio da referência")),
            ("03-pressao",("pressão alta","proteção de pressão"),("Pressão > 4,5 bar","Proteção de pressão")),
        )
        for fase,nomes_st,nomes_sc in condicoes:
            self.fase(fase)
            for stxt,sctxt in zip(nomes_st,nomes_sc):
                st_al=self.st.locator(".tq-al").filter(has_text=stxt).filter(has_text="Ativa")
                sc_al=self.tela.locator("#alarmes li").filter(has_text=sctxt).filter(has_text="Ativa")
                expect(st_al).to_be_visible(timeout=35000)
                expect(sc_al).to_be_visible(timeout=35000)
            sc_al.get_by_role("button",name="Reconhecer").click()
            self.st.get_by_role("button",name="Reconhecer ocorrências").click()
            expect(st_al).to_contain_text("reconhecida",timeout=15000)
            expect(sc_al).to_contain_text("reconhecida",timeout=15000)
            self.anotar("Ocorrências ativas e reconhecimento",fase=fase,streamlit=self.st.locator(".tq-al").all_inner_texts(),
                scadabr=self.tela.locator("#alarmes li").all_inner_texts(),capturas=[
                    self.captura(self.st,fase+"-st"),self.captura(self.tela.locator("#alarmes"),fase+"-sc")])
        self.fase("03b-retida")
        expect(self.tela.locator("label").filter(has_text="Proteção retida · rearme disponível")).to_be_visible(timeout=35000)
        self.comandar("ScadaBR","rearme",1)
        fim=time.monotonic()+30
        while time.monotonic()<fim:
            ultima=self.get("/planta/medicoes/historico?quantidade=1")[-1]
            if ultima["trip_pressao"]==0: break
            time.sleep(0.35)
        else: raise AssertionError("Trip de pressão não liberou na amostra posterior ao rearme.")
        self.anotar("Rearme de pressão em condição segura confirmado pelo campo",id=ultima["id"],
                     trip_pressao=ultima["trip_pressao"],captura=self.captura(self.sc,"rearme-seguro"))
        self.fase("04-falha")
        self.st.bring_to_front()
        self.st.get_by_text("Supervisão",exact=True).first.click()
        expect(self.st.locator(".tq-cab")).to_contain_text("Falha",timeout=35000)
        expect(self.tela.locator("#qualidade")).to_contain_text(re.compile("Falha|Vencida"),timeout=35000)
        expect(self.st.get_by_text("Comando bloqueado até obter uma leitura atual válida.",exact=True)).to_be_visible(timeout=25000)
        expect(self.st.get_by_role("button",name="Enviar pedido",exact=True)).to_be_disabled(timeout=25000)
        expect(self.tela.locator('[data-alvo="modo_automatico"]').first).to_be_disabled()
        self.anotar("Perda da aquisição, última leitura identificada e bloqueio de comandos",
                    capturas=[self.captura(self.st,"falha-st"),self.captura(self.sc,"falha-sc")])
        self.tendencias("Streamlit")
        self.tendencias("ScadaBR")
        self.anotar("Com o campo interrompido, as séries históricas continuam disponíveis nas duas IHMs")
        self.fase("04b-api")
        expect(self.st.locator(".tq-cab")).to_contain_text("Falha",timeout=35000)
        expect(self.tela.locator("#qualidade")).to_contain_text(re.compile("Falha|Vencida"),timeout=35000)
        expect(self.st.locator("[data-indicador]")).to_have_count(9)
        expect(self.tela.locator("#ultima")).to_contain_text("amostra")
        self.st.get_by_text("Tendências",exact=True).first.click()
        self.st.get_by_role("button",name="Consultar histórico").click()
        expect(self.st.get_by_text("Histórico indisponível.",exact=True)).to_be_visible(timeout=30000)
        self.tela.get_by_role("button",name="Tendências",exact=True).click()
        expect(self.tela.locator("#intervalo")).to_contain_text("Histórico indisponível",timeout=30000)
        self.anotar("Com a API interrompida, as duas IHMs distinguem histórico indisponível e mantêm a identificação da última leitura",
            streamlit=self.st.locator(".tq-cab").inner_text(),scadabr=self.tela.locator("#ultima").inner_text(),
            capturas=[self.captura(self.st,"api-indisponivel-st"),self.captura(self.sc,"api-indisponivel-sc")])
        self.st.get_by_text("Supervisão",exact=True).first.click()
        self.tela.get_by_role("button",name="Supervisão",exact=True).click()
        self.fase("05-retorno")
        self.boa()
        self.anotar("Duas leituras de qualidade boa recuperadas",
                    capturas=[self.captura(self.st,"retorno-st"),self.captura(self.sc,"retorno-sc")])
        self.atuais("Streamlit")
        self.atuais("ScadaBR")

    def fechar(self):
        """Grava o registro, inclusive no caso de divergência no ensaio."""
        self.reg.update(fim=agora(),duracao_segundos=round(time.monotonic()-self.marco,2))
        arq=self.out/(self.cfg.modo+".json")
        arq.write_text(json.dumps(self.reg,ensure_ascii=False,indent=2),encoding="utf8")
        self.relatorio()
        self.contexto.close()

    def relatorio(self):
        """Relaciona os gráficos, os IDs observados e a auditoria ao registro da rodada."""
        modo=self.cfg.modo
        linhas=[f"# Operação das IHMs · {modo}", "",
                f"Rodada de {self.reg['inicio']} a {self.reg['fim']}, com duração de {self.reg['duracao_segundos']:.2f} s. "
                f"Resultado registrado como **{self.reg.get('resultado','incompleto')}**.", "",
                f"O Chromium {self.reg['navegador']} operou as duas IHMs em 1440 × 1080. "
                f"Os IDs, valores e instantes usados para conferir cada representação estão no [registro da rodada]({modo}.json).","",
                "| Tag | Streamlit · atual | Streamlit · histórico | ScadaBR · atual | ScadaBR · histórico |",
                "|---|---|---|---|---|"]
        for chave,meta in self.catalogo.items():
            campos=[meta["tag"]]
            for ihm in ("Streamlit","ScadaBR"):
                for tipo in ("atual","histórico"):
                    v=self.reg["matriz"].get(f"{ihm}/{tipo}/{chave}")
                    if v is None:
                        campos.append("—")
                    elif tipo=="atual":
                        campos.append(f"[{v['exibido']} · ID {v['id']}]({v['captura']})")
                    else:
                        campos.append(f"[{v['quantidade']} pontos · IDs {v['primeiro_id']}–{v['ultimo_id']}]({v['captura']})")
            linhas.append("| "+" | ".join(campos)+" |")
        if self.reg["comandos"]:
            linhas.extend(["","| Origem | Alvo | Solicitado | Confirmado | Resultado | Evento |",
                           "|---|---|---:|---:|---|---:|"])
            for e in self.reg["comandos"]:
                confirmado="—" if e["confirmado"] is None else e["confirmado"]
                linhas.append(f"| {e['origem']} | {e['alvo']} | {e['solicitado']} | {confirmado} | {e['resultado']} | {e['id']} |")
        linhas.extend(["","## Tarefas observadas",""])
        for tarefa in self.reg["tarefas"]:
            capturas=tarefa.get("capturas",([tarefa["captura"]] if "captura" in tarefa else []))
            links=" ".join(f"[Captura {i+1}]({f})" for i,f in enumerate(capturas))
            linhas.append(f"- {tarefa['tarefa']}. {links}".rstrip())
        (self.out/(modo+".md")).write_text("\n".join(linhas)+"\n",encoding="utf8")

def principal():
    """Seleciona a bancada e a modalidade de comprovação."""
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo",required=True,choices=["integrado","restauro","alarmes"])
    p.add_argument("--controle",type=Path)
    p.add_argument("--espera",type=int,default=480)
    p.add_argument("--chromium",default=os.getenv("TQ_TEST_CHROMIUM") or os.getenv("CHROMIUM_PATH"))
    p.add_argument("--saida",type=Path,default=Path(os.getenv("TQ_TEST_OUT",Path(__file__).resolve().parents[2]/"docs/aceite/integracao/telas")))
    cfg=p.parse_args()
    cfg.api=os.getenv("TQ_TEST_API","http://127.0.0.1:19300")
    cfg.streamlit=os.getenv("TQ_TEST_STREAMLIT","http://127.0.0.1:19301")
    cfg.scada=os.getenv("TQ_TEST_SCADA","http://127.0.0.1:19302/ScadaBR")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=cfg.chromium)
        try:
            ensaio=Ensaio(cfg,browser)
            try:
                if cfg.modo=="alarmes": ensaio.alarmes()
                else: ensaio.normal()
                ensaio.reg["resultado"]="aprovado"
            except Exception as exc:
                ensaio.reg.update(resultado="falhou",erro=str(exc))
                ensaio.reg["tela_streamlit_na_falha"]=ensaio.st.locator("body").inner_text(timeout=4000)[-3500:]
                raise
            finally:
                ensaio.fechar()
        finally:
            browser.close()


if __name__=="__main__":
    principal()


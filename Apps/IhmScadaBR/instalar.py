"""Importa um projeto do TQ-100, conserva históricos e verifica a exportação nativa."""

import json
import os
from pathlib import Path
import time

from cliente_nativo import BASE_URL, GRUPOS_PROJETO, ClienteScadaBR, exportar_instancia, tem_flag


def configurar(arquivo, backend, periodo):
    """Adapta o projeto declarativo ao ambiente de implantação.

    Args:
        arquivo: Projeto original ou exportação nativa.
        backend: Origem HTTP acessível pelo supervisor.
        periodo: Cadência de aquisição em segundos.

    Returns:
        Dicionário importável pelo ScadaBR 1.2.

    Raises:
        ValueError: O período solicitado está fora da faixa de 1 a 3600 segundos.
    """
    projeto = json.loads(arquivo.read_text(encoding="utf-8-sig"))
    if not 1 <= periodo <= 3600:
        raise ValueError("O período deve estar entre 1 e 3600 segundos.")
    for fonte in projeto["dataSources"]:
        if fonte["type"] == "HTTP_RETRIEVER":
            fonte["url"] = backend.rstrip("/") + "/planta/medicoes/atual?origem=scadabr"
            fonte["updatePeriods"] = periodo
    for publicador in projeto["publishers"]:
        publicador["url"] = backend.rstrip("/") + "/planta/comandos/scadabr"
    return projeto


def importar(cliente, projeto):
    """Submete o JSON e espera a conclusão do importador nativo.

    Args:
        cliente: Sessão nativa autenticada.
        projeto: Objetos selecionados para importação.

    Raises:
        RuntimeError: O servidor recusou ou interrompeu a importação.
        TimeoutError: O processamento assíncrono ultrapassou o prazo.
    """
    inicio = cliente.dwr("EmportDwr", "importData", json.dumps(projeto, ensure_ascii=False))
    if not tem_flag(inicio, "importStarted"):
        raise RuntimeError(inicio[-1300:])
    for _ in range(120):
        retorno = cliente.dwr("EmportDwr", "importUpdate")
        if tem_flag(retorno, "complete"):
            return
        if tem_flag(retorno, "cancelled") or tem_flag(retorno, "noImport"):
            raise RuntimeError(retorno[-1300:])
        time.sleep(0.5)
    raise TimeoutError("O importador do ScadaBR excedeu 60 segundos.")


def vistas(cliente, projeto):
    """Atualiza o cache das vistas e define a supervisão como página inicial.

    Args:
        cliente: Cliente autenticado na instância ScadaBR da bancada.
        projeto: Objetos do projeto ScadaBR identificados por XID.

    Raises:
        RuntimeError: A instância nativa não confirmou a operação ou a integridade da configuração.
    """
    from html.parser import HTMLParser

    class Opcoes(HTMLParser):
        """Lê identificadores e rótulos do seletor de vistas do editor nativo."""
        def __init__(self):
            """Inicializa as dependências e os dados necessários à instância."""
            super().__init__()
            self.valor = None
            self.nomes = {}

        def handle_starttag(self, tag, attrs):
            """Inicia a identificação da opção no seletor de vistas.

            Args:
                tag: Nome da tag HTML recém-aberta.
                attrs: Pares de nome e valor dos atributos do elemento HTML.
            """
            if tag == "option":
                self.valor = dict(attrs).get("value")

        def handle_endtag(self, tag):
            """Encerra a leitura do texto de uma opção.

            Args:
                tag: Nome da tag HTML de fechamento.
            """
            if tag == "option":
                self.valor = None

        def handle_data(self, data):
            """Associa o texto exibido ao identificador da vista.

            Args:
                data: Texto recebido do analisador HTML.
            """
            if self.valor and self.valor.isdigit():
                self.nomes[data.strip()] = self.valor

    opcoes = Opcoes()
    opcoes.feed(cliente.texto("/views.shtm"))
    for vista in projeto["graphicalViews"]:
        identificador = opcoes.nomes[vista["name"]]
        editor = "/view_edit.shtm?viewId=" + identificador
        if vista["xid"] not in cliente.texto(editor):
            raise RuntimeError("O editor não encontrou " + vista["xid"])
        with cliente.abrir(editor, b"save=1") as resp:
            if not resp.geturl().endswith("/views.shtm?viewId=" + identificador):
                raise RuntimeError("Falha ao atualizar o cache " + vista["xid"])
        if vista["xid"] == "GV_PLANTA_SUP":
            cliente.dwr("MiscDwr", "setHomeUrl", BASE_URL + "/views.shtm?viewId=" + identificador)


def instalar():
    """Atualiza somente objetos TQ-100 e grava o JSON efetivamente exportado.

    Raises:
        RuntimeError: A instância nativa não confirmou a operação ou a integridade da configuração.
        ValueError: A configuração ou um valor obrigatório está fora do perfil esperado.
    """
    arquivo = Path(os.getenv("PROJECT_FILE", Path(__file__).with_name("projeto.json")))
    destino = Path(os.getenv("EXPORT_FILE", "/entrega/scadabr.json"))
    projeto = configurar(arquivo, os.getenv("BACKEND_URL", "http://backend:8000"), int(os.getenv("SCADABR_PERIODO", "5")))
    cliente = ClienteScadaBR()
    cliente.login()
    anterior = exportar_instancia(cliente)
    legada = next((s for s in anterior.get("dataSources", []) if s["xid"] == "DS_PLANTA_MODBUS"), None)
    if legada and legada["enabled"]:
        antigos = {p["xid"] for p in anterior.get("dataPoints", []) if p["dataSourceXid"] == legada["xid"]}
        if legada["type"] != "MODBUS_IP" or antigos - {"CMD_MODO","CMD_P101","CMD_P102","CMD_XV102","CMD_SETPOINT","CMD_REARME"}:
            raise ValueError("A fonte legada contém pontos alheios ao TQ-100. Conferir sua identificação.")
        # Uma importação não remove fontes que deixaram de figurar no projeto.
        importar(cliente, {"dataSources": [{**legada, "enabled": False}]})
    importar(cliente, projeto)
    vistas(cliente, projeto)
    real = exportar_instancia(cliente)
    if any(s["enabled"] and s["xid"] == "DS_PLANTA_MODBUS" for s in real.get("dataSources", [])):
        raise RuntimeError("Fonte legada continua ativa.")
    efetivo = {}
    for grupo in GRUPOS_PROJETO:
        previstos = {o["xid"]: o for o in projeto.get(grupo, [])}
        efetivo[grupo] = [o for o in real.get(grupo, []) if o["xid"] in previstos]
        if set(previstos) != {o["xid"] for o in efetivo[grupo]}:
            raise RuntimeError("Objetos ausentes no grupo " + grupo)
        for item in efetivo[grupo]:
            for chave in ("url", "enabled", "dataSourceXid", "points", "viewComponents", "backgroundFilename", "changesOnly", "sendSnapshot", "eventDetectors"):
                original = previstos[item["xid"]]
                if chave in original and chave in ("viewComponents", "eventDetectors"):
                    recebidos = item.get(chave, [])
                    if len(recebidos) != len(original[chave]) or any(
                        any(r.get(k) != v for k, v in p.items()) for r, p in zip(recebidos, original[chave])
                    ):
                        raise RuntimeError(f"{item['xid']} diverge em {chave}")
                elif chave in original and item.get(chave) != original[chave]:
                    raise RuntimeError(f"{item['xid']} diverge em {chave}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(efetivo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporario.replace(destino)
    print("Supervisão instalada e exportada:", destino)


if __name__ == "__main__":
    instalar()

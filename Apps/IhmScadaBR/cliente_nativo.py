"""Cliente autenticado do importador/exportador nativo do ScadaBR 1.2."""

import ast
import http.cookiejar
import json
import os
import re
import time
import urllib.parse
import urllib.request
from uuid import uuid4

BASE_URL = os.getenv("SCADABR_URL", "http://127.0.0.1:8080/ScadaBR").rstrip("/")
USUARIO = os.getenv("SCADABR_USER", "admin")
SENHA = os.getenv("SCADABR_PASSWORD", "admin")
TIMEOUT = int(os.getenv("SCADABR_TIMEOUT", "180"))
GRUPOS_PROJETO = ("graphicalViews", "dataSources", "dataPoints", "publishers", "watchLists")


class ClienteScadaBR:
    """Mesma sessão de login para a página, a importação e a preferência inicial."""

    def __init__(self):
        """Inicializa as dependências e os dados necessários à instância."""
        self.cookies = http.cookiejar.CookieJar()
        self.http = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))
        self.sessao_dwr = ""
        self.numero_chamada = 0

    def abrir(self, caminho, dados=None, headers=None):
        """Abre uma operação na instância identificada por SCADABR_URL.

        Args:
            caminho: Rota local do ScadaBR.
            dados: Corpo opcional do POST.
            headers: Cabeçalhos adicionais.

        Returns:
            Resposta HTTP cujo contexto deve ser fechado pelo chamador.
        """
        pedido = urllib.request.Request(BASE_URL + caminho, data=dados, headers=headers or {})
        return self.http.open(pedido, timeout=30)

    def texto(self, caminho):
        """Devolve em UTF-8 o corpo de uma leitura GET da sessão.

        Args:
            caminho: Recurso do ScadaBR relativo ao contexto da aplicação.

        Returns:
            Texto UTF-8 do recurso solicitado.
        """
        with self.abrir(caminho) as resposta:
            return resposta.read().decode("utf-8")

    def login(self):
        """Aguarda o Tomcat, autentica a sessão e devolve sua página inicial.

        Returns:
            Destino após o login e a inicialização da sessão DWR.

        Raises:
            RuntimeError: O servidor ficou indisponível ou recusou a autenticação.
        """
        limite = time.monotonic() + TIMEOUT
        while True:
            try:
                self.texto("/login.htm")
                break
            except OSError as erro:
                if time.monotonic() >= limite:
                    raise RuntimeError(f"ScadaBR indisponível em {BASE_URL}") from erro
                time.sleep(2)
        dados = urllib.parse.urlencode({"username": USUARIO, "password": SENHA}).encode()
        with self.abrir("/login.htm", dados) as resposta:
            if "logout" not in resposta.read().decode("utf-8").lower():
                raise RuntimeError(f"Falha ao entrar como {USUARIO}")
            destino = resposta.geturl()
        motor_dwr = self.texto("/dwr/engine.js")
        identificador = re.search(r'_origScriptSessionId\s*=\s*"([^"]+)"', motor_dwr)
        if not identificador:
            raise RuntimeError("O ScadaBR não forneceu uma sessão DWR")
        self.sessao_dwr = identificador[1] + uuid4().hex[:8]
        return destino

    def dwr(self, classe, metodo, *parametros):
        """Executa a chamada DWR usada pelas próprias telas do ScadaBR.

        Args:
            classe: Serviço registrado na distribuição.
            metodo: Operação exposta pelo serviço.
            *parametros: Booleanos, números inteiros ou strings na ordem da assinatura.

        Returns:
            Texto da resposta DWR com o resultado da operação.

        Raises:
            RuntimeError: O método remoto devolveu erro ou não forneceu callback.
        """
        cookie = next(cookie.value for cookie in self.cookies if cookie.name == "JSESSIONID")
        pagina = "/emport.shtm" if classe == "EmportDwr" else "/views.shtm"
        contexto = urllib.parse.urlsplit(BASE_URL).path
        linhas = [
            "callCount=1", f"page={contexto}{pagina}", f"httpSessionId={cookie}",
            f"scriptSessionId={self.sessao_dwr}", f"c0-scriptName={classe}",
            f"c0-methodName={metodo}", "c0-id=0",
        ]
        for indice, parametro in enumerate(parametros):
            if isinstance(parametro, bool):
                valor = "boolean:" + str(parametro).lower()
            elif isinstance(parametro, int):
                valor = "number:" + str(parametro)
            else:
                valor = "string:" + urllib.parse.quote(parametro, safe="")
            linhas.append(f"c0-param{indice}={valor}")
        linhas.append(f"batchId={self.numero_chamada}")
        self.numero_chamada += 1
        caminho = f"/dwr/call/plaincall/{classe}.{metodo}.dwr"
        headers = {"Content-Type": "text/plain; charset=utf-8", "Referer": BASE_URL + pagina}
        with self.abrir(caminho, ("\n".join(linhas) + "\n").encode(), headers) as resposta:
            texto = resposta.read().decode("utf-8")
        if "_remoteHandleCallback" not in texto or "_remoteHandleException" in texto:
            raise RuntimeError(f"Falha em {classe}.{metodo}: {texto[-600:]}")
        return texto


def tem_flag(resposta, nome):
    """Verifica o sinal booleano nativo do importador assíncrono.

    Args:
        resposta: Texto de retorno do runtime ScadaBR.
        nome: Nome da propriedade procurada.

    Returns:
        Verdadeiro quando a propriedade booleana retornada está ativa.
    """
    return re.search(rf"""["']?{nome}["']?\s*[=:]\s*true""", resposta) is not None


def exportar_instancia(cliente):
    """Lê a configuração instalada com os XIDs e as fontes reais dos pontos.

    Args:
        cliente: Cliente autenticado na instância ScadaBR da bancada.

    Returns:
        Projeto JSON retornado pelo exportador nativo.

    Raises:
        RuntimeError: A instância nativa não confirmou a operação ou a integridade da configuração.
    """
    # A ordem é a da assinatura Java de EmportDwr.createExportData.
    grupos = (
        "graphicalViews", "eventHandlers", "dataSources", "dataPoints", "scheduledEvents",
        "compoundEventDetectors", "pointLinks", "users", "pointHierarchy", "mailingLists",
        "publishers", "watchLists", "maintenanceEvents", "scripts", "pointValues",
    )
    selecao = [grupo in GRUPOS_PROJETO for grupo in grupos]
    resposta = cliente.dwr("EmportDwr", "createExportData", 2, *selecao, 0, False, False)
    # O DWR devolve o texto JSON dentro de uma string JavaScript, entre aspas.
    retorno = re.search(r"""_remoteHandleCallback\([^,]+,[^,]+,\s*("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')\s*\)""",
                        resposta, re.DOTALL)
    if not retorno:
        raise RuntimeError("O ScadaBR não retornou a exportação JSON")
    return json.loads(ast.literal_eval(retorno[1]))




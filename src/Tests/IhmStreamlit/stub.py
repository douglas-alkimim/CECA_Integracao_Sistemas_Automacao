"""Fornecedor REST descartável e observável para o teste isolado da IHM."""
import json
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import RLock
from urllib.parse import urlsplit

FIXTURES = Path(__file__).resolve().parents[1] / "Contratos" / "Telas" / "amostras.json"


class Bancada:
    """Estado privado de ensaio, separado dos contratos da aplicação real."""

    def __init__(self):
        """Carrega medições de referência e limpa o registro de chamadas."""
        dados = json.loads(FIXTURES.read_text(encoding="utf-8"))
        self.dados = {r["id"]: r for r in dados["amostras"] + [a["medicao"] for a in dados["alarmes"]]}
        self.atual = 703
        self.erro = None
        self.historico = "ok"
        self.comando = "ok"
        self.ajustes = {}
        self.eventos = {}
        self.chamadas = []
        self.trava = RLock()

    def medicao(self, ident, segundos=0):
        """Atualiza apenas o relógio dos vetores para testar a idade real.

        Args:
            ident: Identificador do vetor de referência.
            segundos: Idade a atribuir à amostra em segundos.

        Returns:
            Cópia do vetor com data, hora e idade ajustadas.
        """
        m = self.dados[ident].copy()
        if ident == self.atual:
            m.update(self.ajustes)
        agora = datetime.now(timezone(timedelta(hours=-3))) - timedelta(seconds=segundos)
        m.update(instante=agora.isoformat(), data=agora.date().isoformat(), hora=agora.strftime("%H:%M:%S"))
        return m

    def registrar(self, rota, metodo, **meta):
        """Anexa ao registro uma operação recebida pelo substituto.

        Args:
            rota: Caminho da operação REST.
            metodo: Método HTTP recebido.
            **meta: Informações adicionais para correlação.
        """
        self.chamadas.append(dict(instante=datetime.now(timezone.utc).isoformat(), rota=rota, metodo=metodo, **meta))


def servidor(bancada, porta):
    """Escuta em loopback com endereços de instrumentação restritos ao ensaio.

    Args:
        bancada: Estado compartilhado do substituto REST.
        porta: Porta TCP local de ensaio.

    Returns:
        Servidor HTTP local, ainda sem iniciar o laço de atendimento.
    """
    b = bancada

    class Handler(BaseHTTPRequestHandler):
        """Atende as rotas de teste de uma sessão Streamlit."""
        def log_message(self, fmt, *args):
            """Suprime o log HTTP padrão para preservar a saída do ensaio.

            Args:
                fmt: Formato de registro fornecido pelo servidor HTTP.
                *args: Argumentos posicionais recebidos pela operação.
            """
            pass

        def resposta(self, codigo, body):
            """Envia código e corpo JSON ao cliente HTTP.

            Args:
                codigo: Código de estado HTTP.
                body: Objeto a serializar no corpo da resposta.
            """
            payload = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            """Responde a uma aquisição, histórico ou consulta de pedido.

            Returns:
                Resultado do envio da resposta HTTP.
            """
            rota = urlsplit(self.path).path
            # Atraso só no caminho da aquisição; histórico continua responsivo.
            if rota == "/planta/medicoes/atual" and b.erro == "atual_lenta":
                import time
                time.sleep(2.4)
            with b.trava:
                b.registrar(self.path, "GET")
                if rota == "/planta/medicoes/atual":
                    if b.erro in ("atual","atual_lenta"):
                        return self.resposta(503, {})
                    return self.resposta(200, b.medicao(b.atual, 60 if b.erro == "vencida" else 0))
                if rota == "/planta/medicoes/historico":
                    if b.historico == "falha":
                        return self.resposta(503, {})
                    linhas = [] if b.historico == "vazio" else [b.medicao(701,10), b.medicao(702,5), b.medicao(b.atual)]
                    return self.resposta(200, linhas)
                if rota.startswith("/planta/comandos/intencoes/"):
                    evento = b.eventos.get(rota.split("/")[-1])
                    return self.resposta(200 if evento else 404, evento or {})
                self.resposta(404, {})

        def do_POST(self):
            """Recebe uma intenção e aplica a falha escolhida na bancada.

            Returns:
                Resultado do envio da resposta ao publicador.
            """
            import time
            rota = urlsplit(self.path).path
            corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            ident = self.headers.get("X-Intencao")
            with b.trava:
                b.registrar(rota, "POST", intencao=ident, origem=self.headers.get("X-Origem"), corpo=corpo)
                operacao = rota.split("/")[-1]
                if operacao == "equipamento":
                    alvo, valor = corpo["equipamento"], int(corpo["ligar"])
                elif operacao == "modo":
                    alvo, valor = "modo_automatico", int(corpo["automatico"])
                elif operacao == "setpoint":
                    alvo, valor = "setpoint_nivel", corpo["valor"]
                else:
                    alvo, valor = "rearme", 1
                if b.comando == "recusa":
                    return self.resposta(409, {"codigo":"conflito","descricao":"Modo alterado para automático.","intencao":ident})
                confirmado = 0 if operacao == "rearme" else valor
                if operacao == "rearme":
                    b.ajustes["trip_pressao"] = 0
                else:
                    b.ajustes[alvo] = valor
                resultado = "incerto" if b.comando == "perda" else "confirmado"
                evento = dict(id=len(b.eventos)+1, instante=datetime.now(timezone.utc).isoformat(), intencao=ident,
                              origem="streamlit", alvo=alvo, solicitado=valor, confirmado=confirmado if resultado=="confirmado" else None,
                              resultado=resultado, descricao="Resposta de campo perdida." if resultado=="incerto" else "Estado confirmado no campo.")
                b.eventos[ident]=evento
                if b.comando == "perda":
                    self.close_connection=True
                    return
                if b.comando == "lento":
                    time.sleep(1.3)
                self.resposta(200,evento)

    return ThreadingHTTPServer(("127.0.0.1", porta), Handler)

"""Backend REST de ensaio com estados e falhas controláveis, sem protocolo de campo."""

from datetime import datetime, timezone
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import socket
from urllib.parse import parse_qsl, urlsplit
from uuid import UUID


class Bancada(BaseHTTPRequestHandler):
    """Atende os quatro fluxos observáveis da IHM e os controles privados da bancada."""

    foto = dict(nivel=57.5, vazao_entrada=14.25, vazao_saida=0, pressao_recalque=3.75,
                setpoint_nivel=62.5, bomba_1=1, bomba_2=1, valvula_saida=0,
                modo_automatico=0, trip_nivel=0, trip_pressao=0)
    historico = []
    eventos = {}
    chegadas = []
    flags = {"falha": False, "falha_hist": False, "perder": False, "corrida_auto": False}

    def json(self, conteudo, codigo=200):
        """Devolve a situação HTTP e o JSON compatíveis com o contrato do backend.

        Args:
            conteudo: Resposta JSON a devolver à IHM.
            codigo: Código de estado HTTP.
        """
        dados = json.dumps(conteudo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Intencao, X-Origem")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(dados)

    def do_OPTIONS(self):
        """Responde ao preflight CORS do painel embarcado."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Intencao, X-Origem")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        """Diferencia aquisição, consulta ao histórico e confirmação correlacionada.

        Returns:
            Resultado do envio da resposta HTTP.
        """
        caminho = urlsplit(self.path).path
        if caminho == "/planta/medicoes/atual":
            if self.flags["falha"]:
                return self.json({}, 503)
            agora = datetime.now(timezone.utc)
            linha = dict(self.foto, id=len(self.historico) + 1, instante=agora.isoformat(),
                         data=str(agora.date()), hora=agora.strftime("%H:%M:%S"), qualidade="boa")
            self.historico.append(linha)
            return self.json(linha)
        if caminho == "/planta/medicoes/ultima":
            if self.flags["falha"]:
                return self.json({}, 503)
            if not self.historico:
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                return
            return self.json(self.historico[-1])
        if caminho == "/planta/medicoes/historico":
            return self.json({}, 503) if self.flags["falha_hist"] else self.json(self.historico[-120:])
        if caminho.startswith("/planta/comandos/intencoes/"):
            evento = self.eventos.get(caminho.rsplit("/", 1)[1])
            return self.json(evento) if evento else self.json({}, 404)
        if caminho == "/controle":
            return self.json({"foto": self.foto, "flags": self.flags, "amostras": len(self.historico),
                              "eventos": self.eventos, "chegadas": self.chegadas})
        self.send_error(404)

    def do_POST(self):
        """Controla o substituto e recebe formulários publicados pelo ScadaBR real.

        Returns:
            Resultado do envio da resposta ao publicador.
        """
        corpo = self.rfile.read(int(self.headers["Content-Length"])).decode()
        if self.path == "/controle":
            mudancas = json.loads(corpo)
            self.foto.update(mudancas.get("foto", {}))
            self.flags.update(mudancas.get("flags", {}))
            return self.json(mudancas)
        if self.path != "/planta/comandos/scadabr":
            return self.send_error(404)
        perder = False
        for nome, valor in parse_qsl(corpo):
            if nome != "intencao":
                return self.send_error(422)
            ident, alvo, bruto = valor.split("|")
            UUID(ident)
            novo = ident not in self.eventos
            self.chegadas.append(dict(id=ident, alvo=alvo, novo=novo, corpo=corpo))
            if not novo:
                continue
            pedido = float(bruto)
            if self.flags["corrida_auto"]:
                self.foto["modo_automatico"] = 1
                self.flags["corrida_auto"] = False
            incerto = alvo == "rearme" and self.flags["perder"]
            recusado = alvo in ("bomba_1", "bomba_2", "valvula_saida") and self.foto["modo_automatico"]
            if alvo == "rearme":
                self.foto["trip_pressao"] = 0
            elif not recusado:
                self.foto[alvo] = pedido
            self.eventos[ident] = dict(id=len(self.eventos)+1, intencao=ident,
                instante=datetime.now(timezone.utc).isoformat(), origem="scadabr", alvo=alvo,
                solicitado=pedido, confirmado=None if incerto or recusado else 0 if alvo == "rearme" else pedido,
                resultado="incerto" if incerto else "recusado" if recusado else "confirmado",
                descricao="Autoria do pulso sem confirmação." if incerto else "Equipamento em AUTO." if recusado else "Estado confirmado.")
            if incerto:
                self.flags["perder"] = False
                perder = True
        if perder:
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
            return
        return self.json({"recebido": True})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), Bancada).serve_forever()

"""Receptor descartável que mede as requisições reais do HTTP Sender do ScadaBR."""

import json
import socket
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl
from uuid import UUID


class Receptor(BaseHTTPRequestHandler):
    """Registra chegadas e efetiva cada identificador de intenção uma única vez."""

    leituras = 0
    chegadas = []
    aplicadas = {}
    perder_resposta = False

    def responder(self, objeto, status=200):
        """Envia uma resposta JSON com tamanho explícito."""
        dados = json.dumps(objeto, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        """Fornece leitura fixa de nível ou evidências acumuladas de teste."""
        if self.path == "/planta/medicoes/atual":
            Receptor.leituras += 1
            return self.responder({"nivel": 47.25})
        if self.path == "/evidencias":
            return self.responder({"leituras": self.leituras, "chegadas": self.chegadas,
                                   "aplicadas": self.aplicadas})
        self.send_error(404)

    def do_POST(self):
        """Aplica um comando válido e pode fechar o socket antes de responder."""
        if self.path == "/ensaio/perder-proxima":
            Receptor.perder_resposta = True
            return self.responder({"armado": True})
        if self.path != "/planta/comandos/scadabr":
            return self.send_error(404)
        bruto = self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")
        parametros = parse_qsl(bruto, keep_blank_values=True)
        intencoes = []
        try:
            for nome, valor in parametros:
                if nome != "intencao":
                    raise ValueError("Parâmetro inesperado")
                if not valor:
                    continue
                identificador, acao, argumento = valor.split("|")
                UUID(identificador)
                if (acao, argumento) != ("rearme", "1"):
                    raise ValueError("Comando inesperado")
                intencoes.append((identificador, acao, argumento))
        except ValueError:
            return self.responder({"motivo": "intencao invalida"}, 422)
        if not intencoes:
            self.send_response(204)
            self.end_headers()
            return
        perder_resposta = False
        for identificador, acao, argumento in intencoes:
            nova = identificador not in self.aplicadas
            self.aplicadas.setdefault(identificador, {"acao": acao, "valor": argumento})
            perder = nova and self.perder_resposta
            if perder:
                perder_resposta = True
                Receptor.perder_resposta = False
            self.chegadas.append({
                "utc": datetime.now(timezone.utc).isoformat(), "tipo": self.headers["Content-Type"],
                "corpo": bruto, "id": identificador, "nova": nova, "perdeu_resposta": perder,
            })
        if perder_resposta:
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
            return
        return self.responder({"recebidas": len(intencoes)})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), Receptor).serve_forever()

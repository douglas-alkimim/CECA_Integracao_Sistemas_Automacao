"""Executa os ensaios independentes de I003 com o Python do backend."""
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

from sqlalchemy import event as eventos_sql

from equipamento import Equipamento


RAIZ = Path(__file__).resolve().parents[2]
APLICACAO = RAIZ / "Apps/Backend"
LEGADO = RAIZ / "Tests/Contratos/Legado"
sys.path.insert(0, str(APLICACAO))
from Compositions.supervisao import ComposicaoSupervisao
from Domains.Supervisao.Tools.Implementations.sqlalchemy_historico import HistoricoSQLAlchemy


def porta_livre():
    """Obtém uma porta efêmera de loopback para o processo HTTP."""
    with socket.socket() as tomada:
        tomada.bind(("127.0.0.1", 0))
        return tomada.getsockname()[1]


class Migracao(unittest.TestCase):
    """Exercita a mudança de versão e compara dados por SQLite independente."""

    def test_rollback_e_eventos(self):
        """Interrompe a 12ª inserção, restaura o esquema v0 e repete duas vezes."""
        with tempfile.TemporaryDirectory() as pasta:
            base = Path(pasta) / "destino.db"
            shutil.copyfile(LEGADO / "planta_nivel_v0.db", base)
            evento = json.loads((LEGADO / "evento-de-ensaio.json").read_text(encoding="utf-8"))
            with closing(sqlite3.connect(base)) as db:
                db.execute("INSERT INTO eventos VALUES (:id,:data,:hora,:descricao)", evento)
                db.execute("UPDATE sqlite_sequence SET seq = 21 WHERE name = 'eventos'")
                db.commit()
            historico = HistoricoSQLAlchemy(base)
            self.addCleanup(historico.encerrar)

            def interromper(conn, cursor, sql, params, contexto, lote):
                if sql.startswith("INSERT INTO medicoes (") and params[0] == 12:
                    raise RuntimeError("interrupção da bancada")

            eventos_sql.listen(historico.engine, "before_cursor_execute", interromper)
            with self.assertRaisesRegex(RuntimeError, "interrupção"):
                historico.iniciar()
            eventos_sql.remove(historico.engine, "before_cursor_execute", interromper)
            with closing(sqlite3.connect(base)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (0,))
                self.assertEqual(db.execute("SELECT count(*), max(id) FROM medicoes").fetchone(), (25, 25))
                self.assertEqual(db.execute("SELECT descricao FROM eventos").fetchone(), (evento["descricao"],))
                self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'legado_v0_%'").fetchall(), [])
            historico.iniciar()
            historico.iniciar()
            conteudo = json.loads((LEGADO / "linhas-v0.json").read_text(encoding="utf-8"))
            with closing(sqlite3.connect(base)) as db:
                db.row_factory = sqlite3.Row
                anteriores = [dict(l) for l in db.execute("SELECT * FROM legado_v0_medicoes ORDER BY id")]
                self.assertEqual(anteriores, conteudo["medicoes"])
                for antigo, novo in zip(anteriores, db.execute("SELECT * FROM medicoes ORDER BY id"), strict=True):
                    for chave, valor in antigo.items():
                        if chave != "hora_simulada":
                            self.assertEqual(novo[chave], valor)
                    self.assertEqual(novo["instante"], f"{antigo['data']}T23{antigo['hora'][2:]}.000000Z")
                self.assertEqual(dict(db.execute("SELECT * FROM legado_v0_eventos").fetchone()), evento)
                self.assertEqual(db.execute("SELECT seq FROM sqlite_sequence WHERE name = 'eventos'").fetchone()[0], 21)
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            atual = historico.eventos(100)
            self.assertEqual(len(atual), 1)
            self.assertEqual((atual[0].id, atual[0].origem, atual[0].descricao), (17, "legado", evento["descricao"]))
            self.assertIsNone(atual[0].confirmado)
            historico.encerrar()

    def test_singleton_concorrente(self):
        """Confere a identidade da composição e de seus três casos sob concorrência."""
        with ThreadPoolExecutor(max_workers=16) as executor:
            instancias = list(executor.map(lambda _: ComposicaoSupervisao(), range(128)))
        self.assertEqual(len({id(i) for i in instancias}), 1)
        self.assertTrue(all(i.adquirir and i.consultar and i.comandar for i in instancias))


class FluxosHTTP(unittest.TestCase):
    """Inicia backend isolado e acessa o equipamento substituto por Modbus TCP."""

    @classmethod
    def setUpClass(cls):
        cls.pasta_app = tempfile.TemporaryDirectory()
        cls.app = Path(cls.pasta_app.name) / "app"
        shutil.copytree(APLICACAO, cls.app, ignore=shutil.ignore_patterns("__pycache__", "dados"))

    @classmethod
    def tearDownClass(cls):
        cls.pasta_app.cleanup()

    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.db = Path(self.pasta.name) / "bancada.db"
        self.campo = Equipamento()
        self.addCleanup(self.campo.server_close)
        fio = threading.Thread(target=self.campo.serve_forever, daemon=True)
        fio.start()
        self.addCleanup(self.campo.shutdown)
        self.porta = porta_livre()
        self.processo = None
        self.addCleanup(self.parar)
        self.iniciar()

    def iniciar(self, porta_campo=None):
        """Inicia somente o código do backend, em diretório sem apps irmãos."""
        ambiente = {**os.environ, "PYTHONPATH": "", "PYTHONDONTWRITEBYTECODE": "1",
                    "TQ_MODBUS_HOST": "127.0.0.1", "TQ_MODBUS_PORT": str(porta_campo or self.campo.server_address[1]),
                    "TQ_DB_PATH": str(self.db), "TQ_MODBUS_TIMEOUT": "0.6",
                    "TQ_API_PORT": str(self.porta), "TQ_API_HOST": "127.0.0.1"}
        if self._testMethodName == "test_concorrencia_e_historico":
            ambiente["TQ_LEGACY_DB"] = str(LEGADO / "planta_nivel_v0.db")
        else:
            ambiente.pop("TQ_LEGACY_DB", None)
        self.processo = subprocess.Popen([sys.executable, "-B", "main.py"], cwd=self.app, env=ambiente,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(160):
            if self.processo.poll() is not None:
                self.fail(self.processo.stderr.read().decode(errors="replace"))
            try:
                if self.http("/saude")[0] == 200:
                    return
            except (OSError, URLError):
                time.sleep(0.05)
        self.fail("Backend não iniciou.")

    def parar(self):
        """Encerra somente o processo privado desta bancada."""
        if self.processo is not None:
            self.processo.terminate()
            self.processo.wait(timeout=10)
            self.processo.stderr.close()
            self.processo = None

    def http(self, caminho, corpo=None, chave=None, form=False, origem="streamlit"):
        """Emite uma requisição HTTP real e preserva status, corpo e cabeçalhos."""
        headers = {}
        dados = None
        if corpo is not None:
            if form:
                dados = urlencode(corpo).encode()
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            else:
                dados = json.dumps(corpo).encode()
                headers.update({"Content-Type": "application/json", "X-Intencao": str(chave or uuid4()), "X-Origem": origem})
        req = Request(f"http://127.0.0.1:{self.porta}{caminho}", data=dados, headers=headers)
        try:
            resposta = urlopen(req, timeout=4)
        except HTTPError as erro:
            resposta = erro
        with resposta:
            conteudo = resposta.read()
            return resposta.status, json.loads(conteudo) if conteudo else None, resposta.headers

    def cmd(self, alvo, corpo, chave=None):
        """Encaminha um comando JSON para seu endpoint público."""
        return self.http("/planta/comandos/" + alvo, corpo, chave)[:2]

    def test_concorrencia_e_historico(self):
        """Confere as quatro aquisições simultâneas, persistência e consultas passivas."""
        with ThreadPoolExecutor(max_workers=4) as executor:
            respostas = list(executor.map(lambda o: self.http("/planta/medicoes/atual?origem=" + o), ["streamlit", "scadabr"] * 2))
        self.assertEqual(sorted(r[1]["id"] for r in respostas), [26, 27, 28, 29])
        self.assertTrue(all(r[0] == 200 and r[2]["Cache-Control"] == "no-store" for r in respostas))
        historico = self.http("/planta/medicoes/historico")[1]
        self.assertEqual(len(historico), 29)
        self.assertEqual([l["nivel"] for l in historico[-4:]], [50.5, 51, 51.5, 52])
        self.assertTrue(all("hora_simulada" not in l and len(l) == 16 for l in historico))
        for caminho in ("/saude", "/planta/variaveis", "/planta/eventos", "/planta/medicoes/ultima", "/planta/medicoes/historico"):
            self.assertEqual(self.http(caminho)[0], 200)
        self.assertEqual(self.campo.leituras, 4)
        self.parar()
        self.iniciar()
        self.assertEqual(self.http("/planta/medicoes/historico")[1], historico)
        self.assertEqual(hashlib.sha256((LEGADO / "planta_nivel_v0.db").read_bytes()).hexdigest(),
                         "e9ac7fd2b5e27e882ff98c8174bd55265473541c8eee181dbaa54cfc92ca3fac")

    def test_comandos_e_pulso(self):
        """Exercita comandos, recusa, repetições concorrentes e perda de eco do pulso."""
        self.assertEqual(self.http("/planta/medicoes/ultima")[0], 204)
        self.assertEqual(self.http("/planta/comandos/ultimo")[0], 422)
        self.assertEqual(self.http("/planta/comandos/ultimo?origem=scadabr")[0], 204)
        chave = str(uuid4())
        pedido = {"equipamento": "bomba_1", "ligar": True}
        recusado = self.cmd("equipamento", pedido, chave)
        self.assertEqual(recusado[0], 409)
        self.assertEqual(self.cmd("equipamento", pedido, chave), recusado)
        self.assertEqual(self.campo.escritas, 1)
        self.assertEqual(self.cmd("modo", {"automatico": False})[1]["confirmado"], 0)
        self.assertEqual(self.cmd("equipamento", pedido)[1]["confirmado"], 1)
        self.assertEqual(self.cmd("setpoint", {"valor": 62.5})[1]["confirmado"], 62.5)
        self.assertEqual(self.cmd("setpoint", {"valor": 62.54})[0], 422)
        self.assertEqual(self.cmd("modo", {"automatico": "false"})[0], 422)
        self.assertEqual(self.cmd("modo", {"automatico": False}, chave)[0], 409)
        self.campo.perder_escrita = True
        pulso = str(uuid4())
        with ThreadPoolExecutor(max_workers=4) as executor:
            respostas = list(executor.map(lambda _: self.cmd("rearme", {}, pulso), range(4)))
        self.assertTrue(all(s == 202 and e["resultado"] == "incerto" for s, e in respostas))
        self.assertEqual(self.campo.pulsos, 1)
        self.assertIn("passivo", respostas[0][1]["descricao"])
        self.parar()
        self.iniciar()
        self.assertEqual(self.cmd("rearme", {}, pulso)[0], 202)
        self.assertEqual(self.campo.pulsos, 1)
        resultado = self.cmd("rearme", {})
        self.assertEqual((resultado[0], resultado[1]["confirmado"], self.campo.pulsos), (200, 0, 2))
        self.assertEqual(self.campo.leituras, 0)
        passivas = self.campo.passivas
        reconciliado = self.http(f"/planta/comandos/intencoes/{pulso}")[1]
        self.assertEqual(reconciliado["resultado"], "incerto")
        self.assertIn("observado agora", reconciliado["descricao"])
        self.assertEqual(self.campo.passivas, passivas + 1)
        self.assertEqual(self.campo.pulsos, 2)
        req = Request(f"http://127.0.0.1:{self.porta}/planta/comandos/rearme", method="POST",
                      headers={"X-Intencao": str(uuid4()), "X-Origem": "operador"})
        with urlopen(req, timeout=3) as resposta:
            self.assertEqual(resposta.status, 200)
        self.assertEqual(self.campo.pulsos, 3)

    def test_lote_scadabr(self):
        """Valida o lote antes da primeira escrita, incluindo sentinela e UUID repetido."""
        caminho = "/planta/comandos/scadabr"
        pulso = str(uuid4()) + "|rearme|1"
        self.assertEqual(self.http(caminho, [("intencao", "")], form=True)[0], 204)
        registros = [("intencao", ""), ("intencao", pulso)]
        self.assertEqual(self.http(caminho, registros + [("intencao", "ruim")], form=True)[0], 422)
        self.assertEqual(self.campo.pulsos, 0)
        self.assertEqual(self.http(caminho, registros, form=True)[0], 200)
        self.assertEqual(self.http(caminho, registros, form=True)[1]["origem"], "scadabr")
        self.assertEqual(self.campo.pulsos, 1)
        bomba = str(uuid4()) + "|bomba_1|1"
        status, lote, _ = self.http(caminho, registros + [("intencao", bomba)], form=True)
        self.assertEqual((status, [i["status"] for i in lote]), (207, [200, 409]))
        self.assertEqual(self.campo.pulsos, 1)
        self.assertEqual(self.http(caminho, [("intencao", str(uuid4()) + "|rearme|1")], form=True)[0], 200)
        self.assertEqual(self.campo.pulsos, 2)

    def test_falhas_e_recuperacao(self):
        """Induz falhas reais de gravação, de auditoria e de acesso ao equipamento."""
        self.campo.invalido = True
        self.assertEqual(self.http("/planta/medicoes/atual")[0], 503)
        self.campo.invalido = False
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TRIGGER falha BEFORE INSERT ON medicoes BEGIN SELECT RAISE(ABORT,'ensaio'); END")
            db.commit()
            self.assertEqual(self.http("/planta/medicoes/atual")[0], 503)
            self.assertEqual(self.http("/planta/medicoes/historico")[1], [])
            db.execute("DROP TRIGGER falha")
            db.execute("CREATE TRIGGER falha BEFORE INSERT ON eventos BEGIN SELECT RAISE(ABORT,'ensaio'); END")
            db.commit()
            self.assertEqual(self.cmd("rearme", {})[0], 503)
            self.assertEqual(self.campo.pulsos, 0)
            db.execute("DROP TRIGGER falha")
            db.execute("CREATE TRIGGER falha BEFORE UPDATE ON eventos BEGIN SELECT RAISE(ABORT,'ensaio'); END")
            db.commit()
            chave = str(uuid4())
            self.assertEqual(self.cmd("rearme", {}, chave)[0], 202)
            self.assertEqual(self.campo.pulsos, 1)
            db.execute("DROP TRIGGER falha")
            db.commit()
        self.assertEqual(self.cmd("rearme", {}, chave)[1]["resultado"], "pendente")
        self.assertEqual(self.campo.pulsos, 1)
        self.assertEqual(self.http("/planta/medicoes/atual")[1]["id"], 1)
        self.campo.perder_passiva = True
        self.assertEqual(self.cmd("modo", {"automatico": False})[0], 202)
        self.parar()
        self.iniciar(porta_livre())
        chave = str(uuid4())
        falha = self.cmd("modo", {"automatico": False}, chave)
        self.assertEqual(falha[0], 503)
        self.assertEqual(self.http("/planta/medicoes/atual")[0], 503)
        self.assertEqual(len(self.http("/planta/medicoes/historico")[1]), 1)
        self.parar()
        self.iniciar()
        self.assertEqual(self.cmd("modo", {"automatico": False}, chave), falha)
        self.assertEqual(self.http("/planta/medicoes/atual")[1]["id"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

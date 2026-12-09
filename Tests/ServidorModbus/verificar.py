"""Ensaio unitário e TCP do equipamento, sem dependências de terceiros."""

import json
import os
import socket
import struct
import sys
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from random import Random
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "Apps/ServidorModbus"))

from Boundaries.tcp import Atendimento, ServidorTCP
from Compositions.planta import ComposicaoPlanta
from PlantaNivel.Entidades.tanque import Tanque, integrar


@contextmanager
def bancada(vazao=0):
    """Inicia uma instância dedicada e entrega porta e sonda privada ao ensaio."""
    with patch.object(ComposicaoPlanta, "_instancia", None, create=True):
        tanque = ComposicaoPlanta().operar._imagem._tanque
        tanque.nivel, tanque.vazao_fixa = 50.0, vazao
        with ServidorTCP(("127.0.0.1", 0), Atendimento) as servidor:
            tarefa = threading.Thread(target=servidor.serve_forever, kwargs={"poll_interval": 0.02})
            tarefa.start()
            try:
                yield servidor.server_address, tanque
            finally:
                servidor.shutdown()
                tarefa.join(2)


def pdu(porta, funcao, endereco, valor):
    """Faz uma transação TCP e verifica o envelope MBAP antes de devolver a PDU."""
    with socket.create_connection(porta, timeout=3) as cliente, cliente.makefile("rb") as leitura:
        cliente.sendall(struct.pack(">HHHBBHH", 19, 0, 6, 1, funcao, endereco, valor))
        transacao, protocolo, tamanho, unidade = struct.unpack(">HHHB", leitura.read(7))
        if (transacao, protocolo, unidade) != (19, 0, 1):
            raise AssertionError("Identificador, protocolo ou unidade estão incorretos.")
        return leitura.read(tamanho - 1)


class Equipamento(unittest.TestCase):
    """Avalia as leis físicas e as operações observadas por clientes independentes."""

    def test_modelo(self):
        """Compara a equação com todos os sinais e saturações do oráculo."""
        vetor = json.loads((RAIZ / "Tests/Contratos/degrau.json").read_text(encoding="utf-8"))
        for caso in vetor["casos"]:
            nivel = caso["inicial"]
            for vazao, esperado in zip(caso["vazao_liquida"], caso["esperado"], strict=True):
                nivel = integrar(nivel, vazao)
                self.assertAlmostEqual(nivel, esperado, delta=vetor["tolerancia_ponto_percentual"])

    def test_automacao(self):
        """Exercita abaixo, no limiar e acima em cada guarda e banda de retorno."""
        casos = [
            ("bomba_1", 52, False, (True, False, False)),
            ("bomba_1", 64, True, (True, True, False)),
            ("bomba_2", 40, False, (True, False, False)),
            ("bomba_2", 60, True, (True, False, False)),
            ("valvula", 10, True, (False, True, True)),
            ("valvula", 20, False, (False, False, True)),
            ("trip_nivel", 95, False, (False, True, True)),
            ("trip_nivel", 85, True, (False, True, True)),
        ]
        for atributo, limiar, anterior, esperados in casos:
            for delta, esperado in zip((-0.1, 0, 0.1), esperados):
                with self.subTest(atributo=atributo, limiar=limiar, delta=delta):
                    t = Tanque(Random(42), nivel=limiar + delta)
                    setattr(t, atributo, anterior)
                    t.controle()
                    self.assertEqual(getattr(t, atributo), esperado)
        for p, esperado in [(4.99, False), (5, False), (5.01, True)]:
            for modo in (True, False):
                t = Tanque(Random(0), pressao=p, bomba_1=True, bomba_2=True, automatico=modo)
                t.controle()
                self.assertEqual(t.trip_pressao, esperado)
                if esperado:
                    self.assertFalse(t.bomba_1 or t.bomba_2)
                    t.pressao = 4
                    t.controle()
                    self.assertTrue(t.trip_pressao)

    def test_snapshot_sob_concorrencia(self):
        """Cinco clientes recebem fotografias completas e distintas do mesmo fluxo."""
        with bancada(6.0) as (porta, tanque):
            tanque.automatico = False
            tanque.bomba_1 = True
            tanque.aleatorio.gauss = lambda media, desvio: media
            def ler(_):
                dados = pdu(porta, 4, 0, 10)
                self.assertEqual(dados[:2], bytes([4, 20]))
                nivel, entrada, saida, pressao, sp, bits = struct.unpack(">4fHH", dados[2:])
                self.assertEqual((entrada, saida, sp), (6.0, 0.0, 600))
                self.assertAlmostEqual(pressao, 1.6 + 0.025 * nivel, places=5)
                self.assertEqual(bits, 5)
                return nivel
            with ThreadPoolExecutor(5) as executor:
                recebidos = sorted(executor.map(ler, range(12)))
            self.assertEqual(recebidos, [50 + n * 2.5 for n in range(1, 13)])
            self.assertEqual(tanque.passos, 12)

    def test_ocio_equilibrio_e_saturacao(self):
        """Contagem privada distingue avanço mesmo com leitura em regime permanente."""
        for nivel, vazao in [(50, 0), (100, 6)]:
            with bancada(vazao) as (porta, tanque):
                tanque.nivel = nivel
                threading.Event().wait(0.1)
                self.assertEqual(tanque.passos, 0)
                for funcao, endereco, valor in [(4,0,1),(4,0,9),(4,8,2),(1,0,3),(2,0,5),(3,0,1),(6,0,605)]:
                    self.assertEqual(pdu(porta, funcao, endereco, valor)[0], funcao)
                self.assertEqual(tanque.passos, 0)
                for _ in range(3):
                    self.assertEqual(pdu(porta, 4, 0, 10)[:2], bytes([4,20]))
                self.assertEqual((tanque.passos, tanque.nivel), (3, nivel))

    def test_protocolo_e_comando(self):
        """Comprova recusas, transferência, confirmação de SP e segurança no equipamento."""
        with bancada() as (porta, t):
            def testar(funcao, endereco, valor, hex_esperado):
                self.assertEqual(pdu(porta, funcao, endereco, valor), bytes.fromhex(hex_esperado))
            testar(4,9,2,"84 02")
            testar(3,1,1,"83 02")
            testar(4,0,0,"84 03")
            testar(16,0,1,"90 01")
            testar(5,12,0xFF00,"85 02")
            testar(5,0,123,"85 03")
            testar(5,0,0xFF00,"85 06")
            testar(6,0,901,"86 03")
            testar(6,0,625,"06 0000 0271")
            testar(5,10,0,"05 000a 0000")
            testar(5,0,0xFF00,"05 0000 ff00")
            testar(4,8,2,"04 04 0271 0005")
            t.pressao = 6
            t.protecoes()
            testar(1,0,1,"01 01 00")
            testar(2,0,1,"02 01 00")
            testar(5,0,0xFF00,"85 06")
            testar(5,11,0xFF00,"85 06")
            t.pressao = 5
            testar(5,11,0xFF00,"05 000b ff00")
            testar(1,11,1,"01 01 00")
            testar(4,8,2,"04 04 0271 0004")
            testar(1,0,1,"01 01 00")
            testar(2,0,1,"02 01 00")
            t.nivel = 95
            t.protecoes()
            with ThreadPoolExecutor(4) as pool:
                disputas = pool.map(lambda _: pdu(porta, 5, 1, 0xFF00), range(8))
                self.assertEqual(set(disputas), {bytes.fromhex("85 06")})
            self.assertEqual(t.passos, 0)

    def test_publicacao_da_composicao(self):
        """Falha anterior à montagem permite retry e construção única sob contenção."""
        class ComposicaoEnsaio(ComposicaoPlanta):
            pass
        with patch.dict(os.environ, TQ_CENARIO="incorreto"):
            with self.assertRaises(ValueError):
                ComposicaoEnsaio()
        self.assertNotIn("_instancia", ComposicaoEnsaio.__dict__)
        with patch.dict(os.environ, TQ_CENARIO="normal"), ThreadPoolExecutor(12) as pool:
            casos = list(pool.map(lambda _: ComposicaoEnsaio().operar, range(100)))
        self.assertTrue(all(caso is casos[0] for caso in casos))
        self.assertIsNot(casos[0], ComposicaoPlanta().operar)


if __name__ == "__main__":
    unittest.main(verbosity=2)

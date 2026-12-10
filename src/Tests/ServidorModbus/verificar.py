"""Ensaios do equipamento TQ-100 com servidor e cliente `pymodbus`."""

import json
import os
import socket
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from random import Random
from unittest.mock import patch

from pymodbus.client import ModbusTcpClient
from pymodbus.pdu import ExceptionResponse

RAIZ = Path(__file__).resolve().parents[3]
APLICACAO = RAIZ / "src/Apps/ServidorModbus"
sys.path.insert(0, str(APLICACAO))

from Composition.Composition_Plant import Composition_Plant
from Domains.LevelPlant.Entities.Entity_Tank import Entity_Tank, integrar


def porta_livre():
    """Obtém uma porta efêmera de loopback para o servidor de ensaio."""
    with socket.socket() as tomada:
        tomada.bind(("127.0.0.1", 0))
        return tomada.getsockname()[1]


@contextmanager
def bancada(intervalo="0.20", cenario="normal"):
    """Inicia o servidor real em subprocesso e entrega a porta efêmera."""
    porta = porta_livre()
    ambiente = {chave: valor for chave, valor in os.environ.items() if not chave.startswith("TQ_")}
    ambiente.update({
        "TQ_MODBUS_HOST": "127.0.0.1",
        "TQ_MODBUS_PORT": str(porta),
        "TQ_SIM_INTERVAL": intervalo,
        "TQ_CENARIO": cenario,
        "TQ_SEMENTE": "42",
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    processo = subprocess.Popen(
        [sys.executable, "-B", "-m", "Boundaries.ModbusTcp.server"],
        cwd=APLICACAO,
        env=ambiente,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        for _ in range(200):
            if processo.poll() is not None:
                raise RuntimeError(processo.stderr.read().decode(errors="replace"))
            try:
                with socket.create_connection(("127.0.0.1", porta), timeout=0.1):
                    break
            except OSError:
                time.sleep(0.02)
        else:
            raise RuntimeError("Servidor Modbus não iniciou.")
        yield porta
    finally:
        processo.terminate()
        processo.wait(timeout=10)
        processo.stderr.close()


def cliente(porta):
    """Cria um cliente Modbus TCP sem repetição automática."""
    return ModbusTcpClient("127.0.0.1", port=porta, timeout=1, retries=0)


class Equipamento(unittest.TestCase):
    """Avalia as leis físicas e as operações observadas por `pymodbus`."""

    def test_modelo(self):
        """Compara a equação com todos os sinais e saturações do oráculo."""
        vetor = json.loads((RAIZ / "src/Tests/Contratos/degrau.json").read_text(encoding="utf-8"))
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
                    t = Entity_Tank(Random(42), nivel=limiar + delta)
                    setattr(t, atributo, anterior)
                    t.controle()
                    self.assertEqual(getattr(t, atributo), esperado)
        for p, esperado in [(4.99, False), (5, False), (5.01, True)]:
            for modo in (True, False):
                t = Entity_Tank(Random(0), pressao=p, bomba_1=True, bomba_2=True, automatico=modo)
                t.controle()
                self.assertEqual(t.trip_pressao, esperado)
                if esperado:
                    self.assertFalse(t.bomba_1 or t.bomba_2)
                    t.pressao = 4
                    t.controle()
                    self.assertTrue(t.trip_pressao)

    def test_autonomia_sem_leitura(self):
        """Duas leituras próximas não avançam; após o intervalo a fotografia muda."""
        with bancada("0.25") as porta:
            c = cliente(porta)
            try:
                self.assertTrue(c.connect())
                primeira = c.read_input_registers(0, count=10, slave=1)
                segunda = c.read_input_registers(0, count=10, slave=1)
                self.assertEqual(primeira.registers, segunda.registers)
                time.sleep(0.45)
                terceira = c.read_input_registers(0, count=10, slave=1)
                self.assertNotEqual(segunda.registers, terceira.registers)
            finally:
                c.close()

    def test_protocolo_e_comando(self):
        """Comprova leituras, recusas, modo manual, SP e rearme."""
        with bancada("0.20") as porta:
            c = cliente(porta)
            try:
                self.assertTrue(c.connect())
                for funcao in (
                    lambda: c.read_coils(0, count=3, slave=1),
                    lambda: c.read_discrete_inputs(0, count=5, slave=1),
                    lambda: c.read_holding_registers(0, count=1, slave=1),
                    lambda: c.read_input_registers(0, count=10, slave=1),
                ):
                    self.assertFalse(funcao().isError())
                self.assertEqual(c.read_input_registers(0, count=10, slave=1).registers[8], 600)
                recusa = c.write_coil(0, True, slave=1)
                self.assertIsInstance(recusa, ExceptionResponse)
                self.assertEqual(c.write_coil(10, False, slave=1).isError(), False)
                self.assertEqual(c.write_coil(0, True, slave=1).isError(), False)
                self.assertEqual(c.write_coil(0, False, slave=1).isError(), False)
                self.assertEqual(c.write_register(0, 625, slave=1).isError(), False)
                self.assertEqual(c.read_holding_registers(0, count=1, slave=1).registers, [625])
                self.assertEqual(c.write_coil(11, True, slave=1).isError(), False)
            finally:
                c.close()

    def test_rearme_bloqueado_por_pressao(self):
        """Com pressão acima de 5 bar, o rearme é recusado pelo equipamento."""
        with bancada("0.20", "pressao") as porta:
            c = cliente(porta)
            try:
                self.assertTrue(c.connect())
                self.assertEqual(c.read_input_registers(0, count=10, slave=1).registers[9] & 0x20, 0x20)
                resposta = c.write_coil(11, True, slave=1)
                self.assertIsInstance(resposta, ExceptionResponse)
            finally:
                c.close()

    def test_publicacao_da_composicao(self):
        """Falha anterior à montagem permite retry e construção única sob contenção."""
        class ComposicaoEnsaio(Composition_Plant):
            pass

        with patch.object(Composition_Plant, "_instancia", None, create=True):
            with patch.dict(os.environ, TQ_CENARIO="incorreto"):
                with self.assertRaises(ValueError):
                    ComposicaoEnsaio()
            self.assertNotIn("_instancia", ComposicaoEnsaio.__dict__)
            with patch.dict(os.environ, TQ_CENARIO="normal", TQ_SIM_INTERVAL="1.0"):
                with ThreadPoolExecutor(12) as pool:
                    casos = list(pool.map(lambda _: ComposicaoEnsaio().operar, range(100)))
            self.assertTrue(all(caso is casos[0] for caso in casos))
            self.assertIsNot(casos[0], Composition_Plant().operar)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Ensaios do equipamento TQ-100 com servidor e cliente `pymodbus`."""

import json
import os
import socket
import struct
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from random import Random
from unittest.mock import patch

import yaml
from pymodbus.client import ModbusTcpClient
from pymodbus.pdu import ExceptionResponse

RAIZ = Path(__file__).resolve().parents[3]
APLICACAO = RAIZ / "src/Apps/ServidorModbus"
sys.path.insert(0, str(APLICACAO))

from Composition.Composition_Plant import Composition_Plant
from Domains.LevelPlant.Entities.Entity_Tank import Entity_Tank
from Domains.LevelPlant.Tools.Implementations.Tool_AtomicImage import Tool_AtomicImage


def porta_livre():
    """Obtém uma porta efêmera de loopback para o servidor de ensaio.

    Returns:
        Número da porta de loopback reservada temporariamente.
    """
    with socket.socket() as tomada:
        tomada.bind(("127.0.0.1", 0))
        return tomada.getsockname()[1]


@contextmanager
def bancada(intervalo="0.20", cenario="normal"):
    """Inicia o servidor real em subprocesso e entrega a porta efêmera.

    Args:
        intervalo: Segundos reais por período no equipamento de ensaio.
        cenario: Condição inicial privada do servidor.

    Yields:
        Porta do servidor pronto para receber requisições.

    Raises:
        RuntimeError: O serviço da bancada falhou durante o ensaio.
    """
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
        [sys.executable, "-B", "main.py"],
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
    """Cria um cliente Modbus TCP sem repetição automática.

    Args:
        porta: Porta TCP local de ensaio.

    Returns:
        Cliente pymodbus apontado à porta de teste.
    """
    return ModbusTcpClient("127.0.0.1", port=porta, timeout=1, retries=0)


class Equipamento(unittest.TestCase):
    """Avalia as leis físicas e as operações observadas por `pymodbus`."""

    def test_modelo(self):
        """Compara a equação com todos os sinais e saturações do oráculo."""
        vetor = json.loads((RAIZ / "src/Tests/Contratos/degrau.json").read_text(encoding="utf-8"))
        for caso in vetor["casos"]:
            nivel = caso["inicial"]
            for vazao, esperado in zip(caso["vazao_liquida"], caso["esperado"], strict=True):
                nivel = Entity_Tank(Random(42)).calcular_proximo_nivel(nivel, vazao, 0)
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
                    t.aplicar_regras_automaticas()
                    self.assertEqual(getattr(t, atributo), esperado)
        for p, esperado in [(4.99, False), (5, False), (5.01, True)]:
            for modo in (True, False):
                t = Entity_Tank(Random(0), pressao=p, bomba_1=True, bomba_2=True, modo_automatico=modo)
                t.aplicar_regras_automaticas()
                self.assertEqual(t.trip_pressao, esperado)
                if esperado:
                    self.assertFalse(t.bomba_1 or t.bomba_2)
                    t.pressao = 4
                    t.aplicar_regras_automaticas()
                    self.assertTrue(t.trip_pressao)

    def test_tempo_sob_demanda(self):
        """Duas estações compartilham o tempo e a escrita não retroage."""
        instante = 100
        tanque = Entity_Tank(Random(42), modo_automatico=False, valvula=False)
        imagem = Tool_AtomicImage(tanque, 1, lambda: instante)
        instante += 10
        self.assertEqual(tanque.passos, 0)
        imagem.write(5, 0, 0xFF00)
        self.assertEqual((tanque.passos, tanque.nivel), (10, 55))
        instante += 3
        with ThreadPoolExecutor(10) as grupo:
            fotos = list(grupo.map(lambda _: imagem.read(4, 0, 10), range(50)))
        self.assertEqual(len(set(fotos)), 1)
        self.assertEqual(tanque.passos, 13)
        self.assertGreater(tanque.nivel, 55)
        self.assertEqual(imagem.read(4, 8, 2), fotos[0][8:])

    def test_protecao_e_operacao_manual(self):
        """Permite parar e fechar a válvula com nível alto, bloqueando partidas."""
        with bancada("60", "alto") as porta:
            with cliente(porta) as campo:
                self.assertFalse(campo.write_coil(10, False, slave=1).isError())
                self.assertFalse(campo.write_coil(0, False, slave=1).isError())
                self.assertFalse(campo.write_coil(2, False, slave=1).isError())
                self.assertEqual(campo.write_coil(0, True, slave=1).exception_code, 6)

    def test_leitura_por_tempo(self):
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
                self.assertEqual(recusa.exception_code, 6)
                self.assertEqual(c.read_input_registers(9, count=2, slave=1).exception_code, 2)
                self.assertEqual(c.write_register(0, 901, slave=1).exception_code, 3)
                self.assertEqual(c.write_registers(0, [620], slave=1).exception_code, 1)
                self.assertEqual(c.read_holding_registers(0, count=1, slave=1).registers, [600])
                self.assertEqual(c.write_coil(10, False, slave=1).isError(), False)
                self.assertEqual(c.write_coil(0, True, slave=1).isError(), False)
                self.assertEqual(c.write_coil(0, False, slave=1).isError(), False)
                self.assertEqual(c.write_register(0, 625, slave=1).isError(), False)
                self.assertEqual(c.read_holding_registers(0, count=1, slave=1).registers, [625])
                self.assertTrue(c.write_coil(11, True, slave=1).bits[0])
                self.assertFalse(c.read_coils(11, count=1, slave=1).bits[0])
            finally:
                c.close()

    def test_pdu_e_unidade(self):
        """Compara recusas byte a byte e rejeita unidade fora do mapa."""
        vetores = json.loads((RAIZ / "src/Tests/Contratos/campo.json").read_text(encoding="utf-8"))
        casos = [(item["pdu"], item["resposta"]) for item in vetores["consultas"]
                 if bytes.fromhex(item["resposta"])[0] >= 128]
        casos.extend([("05 00 0a 00 01", "85 03"), ("04 00 00 00 00", "84 03"),
                      ("05 00 0b ff 00", "05 00 0b ff 00")])
        with bancada("60") as porta, socket.create_connection(("127.0.0.1", porta), timeout=2) as canal:
            with canal.makefile("rb") as leitor:
                for numero, (pedido, esperado) in enumerate(casos):
                    canal.sendall(struct.pack(">HHHB", numero, 0, 6, 1) + bytes.fromhex(pedido))
                    retorno = bytes.fromhex(esperado)
                    cabecalho = struct.pack(">HHHB", numero, 0, len(retorno) + 1, 1)
                    self.assertEqual(leitor.read(len(cabecalho + retorno)), cabecalho + retorno)
                canal.settimeout(0.3)
                canal.sendall(bytes.fromhex("00 01 00 00 00 06 02 04 00 00 00 0a"))
                with self.assertRaises(socket.timeout):
                    canal.recv(1)

    def test_tanque_vazio(self):
        """Não cria saída de água em tanque vazio com válvula aberta."""
        tanque = Entity_Tank(Random(42), nivel=0, modo_automatico=False)
        for _ in range(20):
            tanque.simular_passo()
            self.assertEqual((tanque.nivel, tanque.vazao_saida), (0, 0))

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

    def test_configuracao_privada(self):
        """Impede que o arquivo da planta antecipe o contador de tempo interno."""
        class Bancada(Composition_Plant):
            """Instância descartável para o teste de configuração."""

        original = yaml.safe_load((RAIZ / "src/Config/planta.yaml").read_text(encoding="utf-8"))
        for invalido in (
            {"tanque": {**original["tanque"], "passos": 100}},
            {"semente": 0.1},
            {"segundos_por_passo": True},
        ):
            with patch.object(yaml, "safe_load", return_value=original | invalido), self.assertRaises(ValueError):
                Bancada()

    def test_publicacao_da_composicao(self):
        """Falha anterior à montagem permite retry e construção única sob contenção."""
        class ComposicaoEnsaio(Composition_Plant):
            """Separa a instância da bancada da composição padrão."""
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

"""Testes de contrato, concorrência e transições da IHM (biblioteca padrão)."""
import ast
import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

from stub import Bancada, servidor

APP = Path(__file__).resolve().parents[2] / "Apps" / "IhmStreamlit"
sys.path.insert(0, str(APP))

from Boundaries.Browser.estado import Session
from Boundaries.Browser.coleta import agendar, recolher
from Composition.Composition_Operation import Composition_Operation
from Exceptions.Exception_Unavailable import Exception_Unavailable
from Domains.Operation.DTOs.DTO_Request import DTO_Request
from Domains.Operation.Tools.Implementations.Tool_RestClient import Tool_RestClient


class TesteOperacao(unittest.TestCase):
    """Verifica efeitos observáveis de uma sessão de operação."""

    @classmethod
    def setUpClass(cls):
        """Prepara os recursos compartilhados da classe de testes."""
        cls.b = Bancada()
        cls.http = servidor(cls.b, 19103)
        cls.worker = Thread(target=cls.http.serve_forever, daemon=True)
        cls.worker.start()
        cls.api = Tool_RestClient("http://127.0.0.1:19103")

    @classmethod
    def tearDownClass(cls):
        """Libera os recursos da classe após o último ensaio."""
        cls.http.shutdown()
        cls.http.server_close()
        cls.worker.join()

    def setUp(self):
        """Isola a bancada e registra a limpeza do teste."""
        self.b.erro = None
        self.b.historico = self.b.comando = "ok"
        self.b.ajustes.clear()

    def test_coleta_e_historico_independentes(self):
        """Verifica a recuperação da leitura e a consulta independente de séries."""
        m = self.api.adquirir()
        self.assertEqual((m.nivel, m.vazao_entrada, m.pressao_recalque), (57.5,14.25,3.75))
        self.b.historico = "falha"
        with self.assertRaises(Exception_Unavailable):
            self.api.historico()
        self.assertEqual(self.api.adquirir().id, 703)
        self.b.historico, self.b.erro = "ok", "atual"
        self.assertEqual([m.id for m in self.api.historico()], [701,702,703])
        with self.assertRaises(Exception_Unavailable):
            self.api.adquirir()

    def test_pedidos(self):
        """Confere confirmação, recusa e perda de resposta sem reenvio."""
        for alvo, valor in (("modo_automatico",0),("bomba_1",1),("bomba_2",0),("valvula_saida",1),("setpoint_nivel",62.5),("rearme",1)):
            with self.subTest(alvo=alvo):
                p = DTO_Request(str(uuid4()),alvo,valor)
                self.assertEqual(self.api.enviar(p).resultado, "confirmado")
                self.assertEqual(self.api.consultar(p).confirmado, 0 if alvo=="rearme" else valor)
        p = DTO_Request(str(uuid4()),"rearme",1)
        self.b.comando="perda"
        self.assertEqual(self.api.enviar(p).resultado,"incerto")
        self.assertEqual(self.api.consultar(p).resultado,"incerto")
        self.assertEqual(sum(c.get("intencao")==p.intencao for c in self.b.chamadas),1)
        self.b.comando="recusa"
        self.assertEqual(self.api.enviar(DTO_Request(str(uuid4()),"bomba_1",1)).resultado,"recusado")

    def test_falha_de_inicializacao_nao_publica_singleton_parcial(self):
        """Exige nova tentativa segura após configuração inválida."""
        from unittest.mock import patch
        class OutraComposicao(Composition_Operation):
            """Isola a construção concorrente em uma subclasse de teste."""
            pass
        with patch.dict(os.environ, API_URL="invalido"):
            with self.assertRaises(ValueError):
                OutraComposicao()
        with ThreadPoolExecutor(12) as pool:
            instancias = list(pool.map(lambda _: OutraComposicao(),range(100)))
        self.assertEqual(len({id(c) for c in instancias}),1)
        self.assertIsNot(instancias[0],Composition_Operation())

    def test_agenda_isolada_e_ciclo_dos_alarmes(self):
        """Compara sessões, pausa, idade, reconhecimento e normalização."""
        uc = Composition_Operation().operacao
        s, outro = Session(), Session()
        self.assertTrue(s.venceu(10))
        self.assertFalse(s.venceu(14.9))
        self.assertTrue(outro.venceu(13))
        s.programar(14, 5, True)
        self.assertFalse(s.venceu(100))
        self.assertEqual(s.qualidade(datetime.now(timezone.utc)), "Aquisição pausada")
        s.programar(101, 5, False)
        s.ultima = Tool_RestClient._medicao(self.b.medicao(705))
        agora = s.ultima.instante
        s.alarmes = uc.avaliar_alarmes(s.alarmes, s.ultima, s.qualidade(agora), s.pausada, agora)
        self.assertEqual(len(s.alarmes),3)
        for alarme in s.alarmes.values():
            self.assertTrue(alarme.valor)
            self.assertTrue(alarme.limite)
            self.assertTrue(alarme.acao)
        s.alarmes = uc.reconhecer(s.alarmes)
        self.assertTrue(s.alarmes["trip_nivel"].reconhecido)
        s.falha_atual=True
        s.alarmes = uc.avaliar_alarmes(s.alarmes, s.ultima, s.qualidade(agora), s.pausada, agora)
        self.assertTrue(s.alarmes["trip_nivel"].ativo)
        s.falha_atual=False
        s.ultima=Tool_RestClient._medicao(self.b.medicao(706))
        s.alarmes = uc.avaliar_alarmes(s.alarmes, s.ultima, s.qualidade(s.ultima.instante), s.pausada, s.ultima.instante)
        self.assertNotIn("trip_nivel",s.alarmes)
        self.assertFalse(s.alarmes["aquisicao"].ativo)
        self.assertEqual(s.qualidade(s.ultima.instante+timedelta(seconds=10)), "Boa")
        self.assertEqual(s.qualidade(s.ultima.instante+timedelta(seconds=11)), "Vencida")

    def test_isolamento_do_dominio(self):
        """Impede dependências externas ao contrato REST e laços em casos de uso."""
        arquivos = list((APP/"Domains/Operation/UseCases").glob("*.py"))
        for arquivo in arquivos:
            arvore=ast.parse(arquivo.read_text(encoding="utf8"))
            self.assertFalse(any(isinstance(n,(ast.For,ast.While,ast.comprehension)) for n in ast.walk(arvore)))
        for arquivo in APP.rglob("*.py"):
            for n in ast.walk(ast.parse(arquivo.read_text(encoding="utf8"))):
                if isinstance(n,(ast.Import,ast.ImportFrom)):
                    nome=n.module if isinstance(n,ast.ImportFrom) else n.names[0].name
                    self.assertNotIn(nome.split(".")[0], {"sqlalchemy","sqlite3","pyModbusTCP","Apps","Backend","servidor"})

    def test_falha_antes_do_envio(self):
        """Impede envio do pedido enfileirado depois de perder a aquisição."""
        from concurrent.futures import Future
        from unittest.mock import Mock

        operacao = Composition_Operation().operacao
        estado = Session(trabalho=Future(), tipo_trabalho="aquisicao", enviar_pedido=True)
        estado.pedido = DTO_Request(str(uuid4()), "modo_automatico", 0)
        estado.trabalho.set_exception(Exception_Unavailable("Aquisição indisponível."))
        recolher(estado)
        espiao = Mock(wraps=operacao)
        agendar(estado, espiao, False, 11)
        espiao.comandar.assert_not_called()
        self.assertEqual(estado.retorno.resultado, "recusado")

    def test_um_trabalho_por_sessao_mesmo_em_timeout_e_pausa(self):
        """Um worker lento não cria outro pedido nem inicia coleta após pausa."""
        from unittest.mock import Mock
        liberar = Event()
        entrou = Event()
        foto = Tool_RestClient._medicao(self.b.medicao(703))
        def lenta():
            """Retém a aquisição até a liberação pelo teste.

            Returns:
                Fotografia preparada pelo teste.
            """
            entrou.set()
            self.assertTrue(liberar.wait(3))
            return foto
        operacao = Mock()
        operacao.adquirir.side_effect = lenta
        operacao.historico.return_value = (foto,)
        estado = Session()
        agendar(estado,operacao,True,10)
        self.assertTrue(entrou.wait(2))
        primeiro = estado.trabalho
        agendar(estado,operacao,True,20)
        self.assertIs(estado.trabalho,primeiro)
        estado.programar(20,2,True)
        liberar.set()
        primeiro.result(2)
        recolher(estado)
        self.assertEqual(estado.ultima,foto)
        agendar(estado,operacao,True,22)
        estado.trabalho.result(2)
        recolher(estado)
        agendar(estado,operacao,True,30)
        self.assertIsNone(estado.trabalho)
        operacao.adquirir.assert_called_once()
        operacao.historico.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)

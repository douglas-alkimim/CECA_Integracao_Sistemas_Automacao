"""Audita os fontes locais do TQ-100 e ensaia regressões arquiteturais em memória."""
import ast
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


APPS = Path(__file__).resolve().parents[2] / "Apps"
PYTHON = ("ServidorModbus", "Backend", "IhmStreamlit")
TODOS = {*PYTHON, "IhmScadaBR"}
REPETICAO = (ast.For, ast.AsyncFor, ast.While, ast.comprehension)
RECURSOS = {"Session", "Connection", "Engine", "Socket", "socket", "Tanque", "Campo", "Portal", "Request"}


def imports(no, modulo=""):
    """Extrai dependências em qualquer bloco, incluindo TYPE_CHECKING e helpers.

    Args:
        no: Módulo Python já analisado por AST.
        modulo: Caminho pontuado do módulo para resolver imports relativos.

    Returns:
        Conjunto de módulos e possíveis alvos importados por nome.
    """
    nomes = set()
    for item in ast.walk(no):
        if isinstance(item, ast.Import):
            nomes.update(a.name for a in item.names)
        if isinstance(item, ast.ImportFrom):
            prefixo = modulo.split(".")[:-item.level] if item.level else []
            if item.module:
                prefixo.append(item.module)
            origem = ".".join(prefixo)
            if origem:
                nomes.add(origem)
                nomes.update(origem + "." + a.name for a in item.names)
    return nomes


def restricoes(app, caminho, arvore, modulos):
    """Confere regras locais de fronteira, ferramentas, assinaturas e visibilidade.

    Args:
        app: Dono do arquivo.
        caminho: Nome relativo à raiz dessa aplicação.
        arvore: AST do módulo, preservando imports e anotações.
        modulos: Índice dos módulos próprios por aplicação.

    Returns:
        Conjunto de regras violadas.
    """
    partes = Path(caminho).parts
    dependencias = imports(arvore, ".".join(Path(caminho).with_suffix("").parts))
    violacoes = set()
    for nome in dependencias:
        componentes = nome.split(".")
        if componentes[0] in TODOS or (componentes[0] == "Apps" and len(componentes) > 1):
            violacoes.add("APP-01")
        if nome not in modulos[app] and any(nome in modulos[outra] for outra in PYTHON if outra != app):
            violacoes.add("APP-01")
        if "Tools" in partes and {"UseCases", "Boundaries", "Composition", "Compositions"}.intersection(componentes):
            violacoes.add("TOOL-03")
        if "UseCases" in partes and "Implementations" in componentes:
            violacoes.add("UC-01")
        if "Boundaries" in partes and {"Tools", "Implementations", "Entidades"}.intersection(componentes):
            violacoes.add("BND-01")
        if "Boundaries" in partes and "UseCases" in componentes:
            indice = componentes.index("UseCases")
            if len(componentes) > indice + 2 and componentes[indice + 1] in ("Private", "Privados"):
                violacoes.add("VIS-01")
        if "DTOs" in partes and ({"Tools", "Entidades", "Implementations"}.intersection(componentes)
                                   or componentes[0] in ("sqlalchemy", "socket", "fastapi", "streamlit")):
            violacoes.add("DATA-02")

    for no in ast.walk(arvore):
        if isinstance(no, ast.Attribute) and ast.unparse(no) in ("sys.path.insert", "sys.path.append"):
            violacoes.add("APP-01")
        if "UseCases" in partes:
            if isinstance(no, REPETICAO):
                violacoes.add("UC-02")
            if isinstance(no, ast.Call) and ast.unparse(no.func).split(".")[-1] in {"map", "filter", "reduce", "forEach"}:
                violacoes.add("UC-02")
            if isinstance(no, ast.FunctionDef) and not no.name.startswith("_"):
                if no.returns is None or any(a.annotation is None for a in no.args.args if a.arg != "self"):
                    violacoes.add("PERFIL-TIPOS")
        if "DTOs" in partes and isinstance(no, ast.AnnAssign):
            if RECURSOS.intersection(re.findall(r"\w+", ast.unparse(no.annotation))):
                violacoes.add("DATA-02")
    return violacoes


def verificar_ciclos(grafo):
    """Obtém ordem topológica dos nós e falha com o ciclo encontrado."""
    return tuple(TopologicalSorter(grafo).static_order())


def implementar_python():
    """Lê fontes próprios, compila ASTs em memória e forma o grafo de imports."""
    fontes = {}
    modulos = {}
    for app in PYTHON:
        fontes[app] = {}
        for arquivo in sorted((APPS / app).rglob("*.py")):
            relativo = arquivo.relative_to(APPS / app)
            fontes[app][relativo] = ast.parse(arquivo.read_text(encoding="utf-8-sig"), filename=str(relativo))
        modulos[app] = {".".join(c.with_suffix("").parts) for c in fontes[app]}
    return fontes, modulos


class Auditoria(unittest.TestCase):
    """Verificações complementares à inspeção das chamadas e do ciclo de vida."""

    def test_grafo_e_restricoes_python(self):
        """Inclui imports dentro de helpers e vínculos de tipo no grafo."""
        fontes, modulos = implementar_python()
        for app, arquivos in fontes.items():
            grafo = {}
            for caminho, arvore in arquivos.items():
                modulo = ".".join(caminho.with_suffix("").parts)
                grafo[modulo] = imports(arvore, modulo) & modulos[app]
                with self.subTest(app=app, arquivo=str(caminho)):
                    self.assertEqual(restricoes(app, caminho, arvore, modulos), set())
            self.assertEqual(set(verificar_ciclos(grafo)), modulos[app])

    def test_vinculos_nominais_python(self):
        """Exige base de interface na raiz Tools e a subpasta da concreta."""
        fontes, _ = implementar_python()
        pares = {"ServidorModbus": {"ImagemAtomica": "InterfaceImagem"},
                 "Backend": {"ClienteModbus": "Campo", "HistoricoSQLAlchemy": "Historico"},
                 "IhmStreamlit": {"ClienteRest": "Portal", "DetectorAlarmes": "AvaliacaoAlarmes"}}
        for app, ferramentas in pares.items():
            classes = {classe.name: (arquivo, classe) for arquivo, arvore in fontes[app].items()
                       for classe in arvore.body if isinstance(classe, ast.ClassDef)}
            for ferramenta, porta in ferramentas.items():
                with self.subTest(app=app, concreta=ferramenta):
                    arquivo, concreta = classes[ferramenta]
                    interface, abstrata = classes[porta]
                    self.assertEqual(arquivo.parent, interface.parent / "Implementations")
                    self.assertEqual(interface.parent.name, "Tools")
                    self.assertIn(porta, {ast.unparse(b) for b in concreta.bases})
                    self.assertIn("ABC", {ast.unparse(b) for b in abstrata.bases})
                    exigidas = {n.name for n in abstrata.body if isinstance(n, ast.FunctionDef)}
                    fornecidas = {n.name for n in concreta.body if isinstance(n, ast.FunctionDef)}
                    self.assertTrue(exigidas <= fornecidas, exigidas - fornecidas)

    def test_scadabr_declaracoes_e_grafo(self):
        """Confere as arestas Java/JS e a identidade dos canais nativos."""
        raiz = APPS / "IhmScadaBR"
        projeto = json.loads((raiz / "projeto.json").read_text(encoding="utf-8"))
        self.assertTrue(any(s["type"] == "HTTP_RETRIEVER" for s in projeto["dataSources"]))
        self.assertTrue(any(p["type"] == "HTTP_SENDER" for p in projeto["publishers"]))
        grafo_js = {}
        for arquivo in (raiz / "recursos").rglob("*.js"):
            fonte = arquivo.read_text(encoding="utf-8")
            relativo = arquivo.relative_to(raiz)
            deps = re.findall(r"""from\s+["'](\.[^"']+)["']""", fonte)
            grafo_js[relativo] = {(arquivo.parent / dep).resolve().relative_to(raiz) for dep in deps}
            if "UseCases" in relativo.parts:
                self.assertNotRegex(fonte, r"\b(for|while|map|reduce|forEach)\s*\(")
                self.assertFalse(deps)
            if arquivo.name == "PainelScada.js":
                self.assertRegex(fonte, r"class\s+PainelScada\s+extends\s+Painel\b")
        self.assertTrue(set().union(*grafo_js.values()) <= grafo_js.keys())
        verificar_ciclos(grafo_js)
        grafo_java = {}
        for arquivo in (raiz / "java").rglob("*.java"):
            fonte = arquivo.read_text(encoding="utf-8")
            identificador = ".".join(arquivo.relative_to(raiz / "java").with_suffix("").parts)
            grafo_java[identificador] = set(re.findall(r"import\s+(tq[.\w]+);", fonte))
            if arquivo.name == "CanaisScada.java":
                self.assertRegex(fonte, r"class\s+CanaisScada\s+implements\s+Canal\b")
            if "UseCases" in arquivo.parts:
                self.assertNotRegex(fonte, r"\b(for|while|stream|forEach)\s*\(")
                self.assertNotIn("Tools.Implementations", fonte)
        self.assertTrue(set().union(*grafo_java.values()) <= grafo_java.keys())
        verificar_ciclos(grafo_java)

    def test_contraexemplos_em_memoria(self):
        """Rejeita regressões inseridas só em strings, sem tocar no código entregue."""
        _, modulos = implementar_python()
        casos = [
            ("UseCases/a.py", "def agir(self) -> list[int]: return [i for i in [1]]", "UC-02"),
            ("UseCases/a.py", "def agir(self) -> list[int]: return list(map(str, [1]))", "UC-02"),
            ("UseCases/a.py", "from Domains.Supervisao.Tools.Implementations.modbus_tcp import ClienteModbus", "UC-01"),
            ("Tools/Implementations/a.py", "from Domains.Supervisao.UseCases.comandar import ComandarEquipamento", "TOOL-03"),
            ("Boundaries/a.py", "from Domains.Supervisao.Tools.campo import Campo", "BND-01"),
            ("Boundaries/a.py", "from Domains.Supervisao.UseCases.Privados.interno import Acao", "VIS-01"),
            ("DTOs/a.py", "class Foto:\n  segredo: 'list[Session]'", "DATA-02"),
            ("Boundaries/a.py", "if TYPE_CHECKING:\n from PlantaNivel.Entidades.tanque import Tanque", "APP-01"),
        ]
        for caminho, fonte, regra in casos:
            with self.subTest(regra=regra):
                self.assertIn(regra, restricoes("Backend", caminho, ast.parse(fonte), modulos))
        with self.assertRaises(CycleError):
            verificar_ciclos({"A": {"B"}, "B": {"C"}, "C": {"A"}})

    @unittest.skipUnless(importlib.util.find_spec("sqlalchemy"), "Executar com o ambiente do backend para o ensaio de lifecycle.")
    def test_backend_falha_retry_e_lifecycle(self):
        """Provoca falha de construção e verifica exposição pública e liberação do arquivo."""
        programa = """
import inspect, os, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import get_type_hints
from Compositions.supervisao import ComposicaoSupervisao as C
with tempfile.TemporaryDirectory() as pasta:
    banco = Path(pasta) / 'aceite.db'
    os.environ.update(TQ_DB_PATH=str(banco), TQ_MODBUS_PORT='valor-invalido')
    os.environ.pop('TQ_LEGACY_DB', None)
    try:
        C()
    except ValueError:
        pass
    else:
        raise AssertionError('Configuração inválida aceita')
    assert C not in C._instancias and not banco.exists()
    os.environ['TQ_MODBUS_PORT'] = '1502'
    class D(C): pass
    with ThreadPoolExecutor(16) as pool:
        grafos = list(pool.map(lambda _: C(), range(128)))
    grafo = grafos[0]
    assert all(g is grafo for g in grafos) and D() is not grafo
    assert not inspect.signature(C).parameters
    assert set(vars(grafo)) == {'adquirir', 'consultar', 'comandar'}
    assert all('.UseCases.' in type(c).__module__ for c in vars(grafo).values())
    for caso in vars(grafo).values():
        for nome, metodo in inspect.getmembers(type(caso), inspect.isfunction):
            if not nome.startswith('_'):
                assert 'return' in get_type_hints(metodo)
    grafo.consultar.iniciar()
    assert grafo.consultar.saude() == {'estado':'pronto'}
    grafo.consultar.encerrar()
    banco.rename(banco.with_suffix('.fechado'))
"""
        subprocess.run([sys.executable, "-B", "-c", programa], cwd=APPS / "Backend", check=True)

    @unittest.skipUnless(shutil.which("node"), "Ensaio do navegador precisa de Node.js com módulos ES.")
    def test_composicao_js(self):
        """Usa a composição real em um contexto ES sem DOM ou comunicação de rede."""
        programa = """
import {Composicao} from './composicao.js';
globalThis.sessionStorage = {getItem: () => '{invalido'};
globalThis.location = {hash: ''};
let falhou = false;
try { Composicao.instancia(); } catch (erro) { falhou = erro instanceof SyntaxError; }
if (!falhou) throw new Error('A falha de leitura não interrompeu a construção');
globalThis.sessionStorage.getItem = () => null;
const identidades = await Promise.all(Array.from({length:100}, () => Promise.resolve().then(() => Composicao.instancia())));
if (new Set(identidades).size !== 1 || typeof identidades[0].abrir.executar !== 'function')
  throw new Error('Falha de publicação do grafo de apresentação');
"""
        subprocess.run([shutil.which("node"), "--input-type=module", "-e", programa],
                       cwd=APPS / "IhmScadaBR/recursos", check=True)

    def test_workers_streamlit_por_sessao(self):
        """Observa duas sessões com chamadas pendentes, uma falha isolada e fim das threads."""
        programa = """
from datetime import datetime, timezone
from threading import Event, current_thread
from types import SimpleNamespace
from Boundaries.coleta import agendar, recolher
from Boundaries.estado import Sessao
from Domains.Operacao.DTOs.dados import Indisponivel
class Operacao:
    def __init__(self, id_amostra, falhar):
        self.id = id_amostra
        self.falhar = falhar
        self.entrou, self.liberar = Event(), Event()
        self.chamadas = 0
    def adquirir(self):
        self.chamadas += 1
        self.thread = current_thread()
        self.entrou.set()
        if not self.liberar.wait(3):
            raise AssertionError('O render não liberou a bancada')
        if self.falhar:
            raise Indisponivel('Tempo de leitura excedido')
        return SimpleNamespace(id=self.id, instante=datetime.now(timezone.utc))
a, b = Sessao(), Sessao()
op_a, op_b = Operacao(40, True), Operacao(41, False)
for sessao, op in ((a, op_a), (b, op_b)):
    agendar(sessao, op, True, 10)
    assert op.entrou.wait(2)
    primeiro = sessao.trabalho
    for instante in (15, 25, 40):
        agendar(sessao, op, True, instante)
        recolher(sessao)
        assert sessao.trabalho is primeiro and op.chamadas == 1
assert a.trabalho is not b.trabalho and op_a.thread is not op_b.thread
for op in (op_a, op_b):
    op.liberar.set()
    op.thread.join(2)
    assert not op.thread.is_alive()
assert a.ultima is None and b.ultima is None # A thread de rede só completa o Future.
recolher(a)
assert a.falha_atual and not b.falha_atual and b.ultima is None
recolher(b)
assert b.ultima.id == 41 and not b.falha_atual and a.ultima is None
assert a.trabalho is None and b.trabalho is None
assert a.consultar_historico and b.consultar_historico
"""
        subprocess.run([sys.executable, "-B", "-c", programa], cwd=APPS / "IhmStreamlit", check=True)

    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "Ensaio da extensão precisa de um JDK.")
    def test_composicao_java(self):
        """Compila a composição real com um substituto do adaptador nativo e induz falha."""
        raiz = APPS / "IhmScadaBR/java"
        substituto = """
package tq.Operacao.Tools.Implementations;
import tq.Operacao.Tools.Canal;
import tq.Operacao.Resposta;
public class CanaisScada implements Canal {
    public static int construcoes;
    public CanaisScada(String url) { if (++construcoes == 1) throw new IllegalArgumentException("ensaio"); }
    public Resposta estado(int id) { return null; }
    public Resposta historico() { return null; }
    public Resposta intencao(String id) { return null; }
}
"""
        sonda = """
import tq.Composicao;
import tq.Operacao.Tools.Implementations.CanaisScada;
import java.util.concurrent.*;
public class Sonda {
    public static void main(String[] args) throws Exception {
        try { Composicao.instancia(); throw new AssertionError(); } catch (IllegalArgumentException esperada) { }
        ExecutorService pool = Executors.newFixedThreadPool(12);
        try {
            java.util.List<Future<Composicao>> respostas = new java.util.ArrayList<>();
            for(int i=0;i<100;i++) respostas.add(pool.submit(Composicao::instancia));
            for(Future<Composicao> r: respostas)
                if(r.get() != respostas.get(0).get() || r.get().consultar == null) throw new AssertionError();
            if(CanaisScada.construcoes != 2) throw new AssertionError();
        } finally { pool.shutdownNow(); }
    }
}
"""
        with tempfile.TemporaryDirectory() as pasta:
            temp = Path(pasta)
            (temp / "CanaisScada.java").write_text(substituto, encoding="utf-8")
            (temp / "Sonda.java").write_text(sonda, encoding="utf-8")
            fontes = [str(p) for p in raiz.rglob("*.java") if p.name != "CanaisScada.java"]
            subprocess.run([shutil.which("javac"), "-encoding", "UTF-8", "-d", str(temp),
                            *fontes, str(temp / "CanaisScada.java"), str(temp / "Sonda.java")], check=True)
            subprocess.run([shutil.which("java"), "-cp", str(temp), "Sonda"], check=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Verifica a atualização das vistas sem conectar ao ScadaBR."""

import json
import os
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch


SRC = Path(__file__).resolve().parents[2]
SCADA = SRC / "Apps/IhmScadaBR"
sys.path[:0] = [str(SCADA), str(SRC / "Scripts")]
import exportar
import instalar


class Inicializacao(unittest.TestCase):
    """Exercita a verificação que antecede a abertura das duas IHMs."""

    def setUp(self):
        """Prepara uma cópia instalada com os endereços da versão anterior."""
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.pasta = Path(temporario.name)
        projeto = SCADA / "Config/projeto.json"
        self.esperado = json.loads(projeto.read_text(encoding="utf-8"))
        self.instalado = deepcopy(self.esperado)
        for vista in self.instalado["graphicalViews"]:
            html = vista["viewComponents"][0]
            html["content"] = html["content"].replace(":8000&periodo=5#", ":18000#")
        ambiente = {"PROJECT_FILE": str(projeto), "EXPORT_FILE": str(self.pasta / "scadabr.json")}
        self.enterContext(patch.dict(os.environ, ambiente))
        self.enterContext(patch.object(sys, "argv", ["exportar.py", "--inicializar"]))
        self.enterContext(patch.object(exportar, "ClienteScadaBR"))
        self.enterContext(patch.object(instalar, "projeto_configurado", return_value=self.esperado))
        self.leitura = self.enterContext(patch.object(exportar, "exportar_instancia", return_value=self.instalado))
        self.importacao = self.enterContext(patch.object(instalar, "importar"))
        self.completa = self.enterContext(patch.object(instalar, "instalar"))

    def test_vistas_antigas(self):
        """Confere a cópia, o escopo da importação e a segunda partida sem escrita."""
        self.leitura.side_effect = [self.instalado, self.esperado, self.esperado]
        exportar.main()
        exportar.main()
        self.importacao.assert_called_once()
        self.assertEqual(self.importacao.call_args.args[1], {"graphicalViews": self.esperado["graphicalViews"]})
        self.completa.assert_not_called()
        copia, = self.pasta.glob("vistas-antes-*.json")
        self.assertEqual(json.loads(copia.read_text(encoding="utf-8")), {"graphicalViews": self.instalado["graphicalViews"]})

    def test_edicao_local(self):
        """Bloqueia ambas as atualizações se uma vista tiver conteúdo personalizado."""
        self.instalado["graphicalViews"][1]["viewComponents"][0]["content"] += "<p>Local</p>"
        with self.assertRaisesRegex(RuntimeError, "GV_PLANTA_HIST"):
            exportar.main()
        self.importacao.assert_not_called()
        self.completa.assert_not_called()

    def test_fonte_divergente(self):
        """Uma diferença no Retriever impede a gravação até das vistas válidas."""
        self.instalado["dataSources"][0]["updatePeriods"] += 1
        with self.assertRaisesRegex(RuntimeError, "updatePeriods"):
            exportar.main()
        self.importacao.assert_not_called()
        self.completa.assert_not_called()

    def test_releitura_divergente(self):
        """Exige confirmação nativa mesmo após o retorno do importador."""
        with self.assertRaisesRegex(RuntimeError, "não confirmou"):
            exportar.main()
        self.importacao.assert_called_once()


if __name__ == "__main__":
    unittest.main()

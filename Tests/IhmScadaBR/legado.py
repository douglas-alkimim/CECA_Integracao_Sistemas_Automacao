"""Prepara a cópia legada e compara o histórico nativo dos mesmos XIDs após atualização."""

import ast
import json
from pathlib import Path
import re
import sys
import time

from cliente_nativo import ClienteScadaBR, exportar_instancia
from instalar import importar


PROVAS = Path(__file__).resolve().parents[2] / "docs/aceite/scadabr"


def valores(cliente):
    """Exporta a seleção de pontos e seus valores pelo mesmo DWR da interface."""
    grupos = [False] * 15
    grupos[3] = grupos[14] = True
    retorno = cliente.dwr("EmportDwr", "createExportData", 2, *grupos, 5000, False, False)
    texto = re.search(r"""_remoteHandleCallback\([^,]+,[^,]+,\s*("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')\s*\)""", retorno, re.S)
    return json.loads(ast.literal_eval(texto[1]))


def main(preparar):
    """Importa o original com endereço do substituto ou compara a prova anterior."""
    cliente = ClienteScadaBR()
    cliente.login()
    prova = PROVAS / "legado-valores.json"
    if preparar:
        projeto = json.loads(Path(__file__).with_name("legado.json").read_text(encoding="utf-8-sig"))
        fonte = projeto["dataSources"][0]
        fonte.update(url="http://backend:8000/planta/medicoes/atual?origem=scadabr", updatePeriods=2)
        importar(cliente, projeto)
        time.sleep(6)
        antes = valores(cliente)
        dados = antes.get("pointValues", [])
        if not dados:
            raise AssertionError("O ScadaBR ainda não registrou os valores do projeto legado.")
        prova.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")
        print("Exportação de valores legados:", len(dados))
    else:
        referencia = json.loads(prova.read_text(encoding="utf-8"))
        depois = valores(cliente)["pointValues"]
        # A identidade das medições é ponto, instante e valor, independentemente da ordem da exportação.
        def triplas(grupos):
            return {(v["pointXid"], v["timestamp"], str(v["value"])) for v in grupos}
        originais = triplas(referencia)
        assert originais and originais <= triplas(depois), "Valores antigos ausentes."
        fonte = next(f for f in exportar_instancia(cliente)["dataSources"] if f["xid"] == "DS_PLANTA_MODBUS")
        assert not fonte["enabled"]
        (PROVAS / "migracao.json").write_text(json.dumps({"medicoes_preservadas":len(originais),
            "fonte_arquivada":fonte["xid"],"habilitada":fonte["enabled"]},indent=2), encoding="utf-8")
        print("Preservadas", len(originais), "medições legadas.")


if __name__ == "__main__":
    main(sys.argv[1] == "preparar")

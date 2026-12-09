"""Exporta os objetos qualificados a partir da configuração efetiva do ScadaBR."""

import json
import os
import sys
from pathlib import Path

# Ferramenta administrativa executada na própria imagem do importador.
sys.path.insert(0, "/app")
from cliente_nativo import ClienteScadaBR, GRUPOS_PROJETO, exportar_instancia


def main() -> None:
    """Grava atomicamente a exportação nativa dos XIDs do TQ-100.

    Raises:
        RuntimeError: A instância nativa não confirmou a operação ou a integridade da configuração.
    """
    cliente = ClienteScadaBR()
    cliente.login()
    real = exportar_instancia(cliente)
    modelo = json.loads(Path(os.environ["PROJECT_FILE"]).read_text(encoding="utf-8-sig"))
    if "--inicializar" in sys.argv:
        presentes = {(grupo, o["xid"]) for grupo in GRUPOS_PROJETO for o in real.get(grupo, [])}
        previstos = {(grupo, o["xid"]) for grupo in GRUPOS_PROJETO for o in modelo.get(grupo, [])}
        legado_ativo = any(o["xid"] == "DS_PLANTA_MODBUS" and o["enabled"] for o in real.get("dataSources", []))
        if previstos <= presentes and not legado_ativo:
            print("As vistas e os pontos do TQ-100 já estão instalados.")
            return
        from instalar import instalar
        instalar()
        return
    entrega = {}
    for grupo in GRUPOS_PROJETO:
        xids = {objeto["xid"] for objeto in modelo.get(grupo, [])}
        objetos = [objeto for objeto in real.get(grupo, []) if objeto["xid"] in xids]
        if len(objetos) != len(xids):
            raise RuntimeError(f"A configuração efetiva perdeu objetos em {grupo}.")
        entrega[grupo] = objetos
    destino = Path(os.environ["EXPORT_FILE"])
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(entrega, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporario.replace(destino)
    print("Exportação da instância em", destino)


if __name__ == "__main__":
    main()

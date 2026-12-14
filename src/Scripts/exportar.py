"""Exporta os objetos qualificados a partir da configuração efetiva do ScadaBR."""

import json
import os
import re
import sys
from pathlib import Path
from time import time_ns

# Ferramenta administrativa executada na própria imagem do importador.
sys.path.insert(0, "/app")
from cliente_nativo import ClienteScadaBR, GRUPOS_PROJETO, exportar_instancia


def vista_sem_parametros(vista):
    """Compara uma vista sem os parâmetros de implantação do painel TQ-100.

    Args:
        vista: Vista nativa instalada ou prevista pelo projeto.

    Returns:
        Cópia da vista que preserva o HTML, os scripts e os demais atributos.
    """
    componentes = []
    for original in vista["viewComponents"]:
        componente = original.copy()
        if componente.get("type") == "HTML":
            # Versões anteriores informavam apenas api. Parâmetros desconhecidos
            # ou mudanças no restante da vista ainda exigem revisão manual.
            componente["content"] = re.sub(
                r'(?<=src="uploads/Boundaries/Browser/painel\.html\?)'
                r'api=https?://[^"&#?\s<>]+(?:&periodo=\d+)?(?=#(?:supervisao|tendencias)")',
                "api",
                componente.get("content", ""),
            )
        componentes.append(componente)
    return {**vista, "viewComponents": componentes}


def atualizar_vistas(cliente, alteracoes):
    """Salva as vistas anteriores, importa só as afetadas e confere a releitura.

    Args:
        cliente: Sessão autenticada no ScadaBR.
        alteracoes: Pares de vistas instaladas e previstas, já validados.

    Raises:
        OSError: A cópia de segurança não pôde ser gravada.
        RuntimeError: O ScadaBR não confirmou a atualização.
    """
    from instalar import importar

    pasta = Path(os.environ["EXPORT_FILE"]).parent
    pasta.mkdir(parents=True, exist_ok=True)
    copia = pasta / f"vistas-antes-{time_ns()}.json"
    anteriores = {"graphicalViews": [atual for atual, _ in alteracoes]}
    with copia.open("x", encoding="utf-8") as arquivo:
        json.dump(anteriores, arquivo, indent=2, ensure_ascii=False)
    print("Vistas anteriores salvas em", copia)

    previstas = [item for _, item in alteracoes]
    importar(cliente, {"graphicalViews": previstas})
    efetivas = {v["xid"]: v for v in exportar_instancia(cliente)["graphicalViews"]}
    for vista in previstas:
        if efetivas.get(vista["xid"]) != vista:
            raise RuntimeError(f"O ScadaBR não confirmou a vista {vista['xid']}. Confira {copia.name}.")
    print("Parâmetros das vistas atualizados.")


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
        from instalar import instalar, projeto_configurado

        esperado = projeto_configurado()
        instalados = {(grupo, item["xid"]): item for grupo in GRUPOS_PROJETO for item in real.get(grupo, [])}
        divergencias = []
        alteracoes = []
        for grupo in GRUPOS_PROJETO:
            for item in esperado.get(grupo, []):
                atual = instalados.get((grupo, item["xid"]))
                if atual is None:
                    continue
                for chave in ("url", "updatePeriods", "dataSourceXid", "enabled", "points"):
                    if chave in item and item[chave] != atual.get(chave):
                        divergencias.append(item["xid"] + "." + chave)
                if grupo == "graphicalViews" and item["viewComponents"] != atual.get("viewComponents"):
                    if (
                        item["xid"] in {"GV_PLANTA_SUP", "GV_PLANTA_HIST"}
                        and "viewComponents" in atual
                        and vista_sem_parametros(atual) == vista_sem_parametros(item)
                    ):
                        alteracoes.append((atual, item))
                    else:
                        divergencias.append(item["xid"] + ".viewComponents")
        # Valide o projeto todo antes de gravar a primeira vista.
        if divergencias:
            raise RuntimeError("Configuração diferente. Exporte antes de importar. " + ", ".join(divergencias))
        if all((grupo, item["xid"]) in instalados for grupo in GRUPOS_PROJETO for item in esperado.get(grupo, [])):
            if alteracoes:
                atualizar_vistas(cliente, alteracoes)
            print("Projeto instalado e verificado.")
            return
        if alteracoes:
            raise RuntimeError("Projeto incompleto com vistas divergentes. Exporte antes de importar.")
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

"""Construção do grafo concreto usado pelas rotas FastAPI."""

import json
import math
import yaml
import os
from pathlib import Path
from threading import Lock

from Domains.Supervision.Tools.Implementations.Tool_PymodbusClient import Tool_PymodbusClient
from Domains.Supervision.Tools.Implementations.Tool_SqliteHistory import Tool_SqliteHistory
from Domains.Supervision.UseCases.UseCase_AcquireMeasurement import UseCase_AcquireMeasurement
from Domains.Supervision.UseCases.UseCase_CommandEquipment import UseCase_CommandEquipment
from Domains.Supervision.UseCases.UseCase_ConsultSupervision import UseCase_ConsultSupervision


class Composition_Supervision:
    """Monta e publica o grafo completo sob o mesmo lock de construção."""

    _instancias = {}
    _construcao = Lock()

    def __new__(cls):
        """Monta o grafo sob exclusão mútua e publica a composição completa.

        Returns:
            Instância completa da composition, compartilhada pelo mesmo tipo e processo.

        Raises:
            ValueError: Mapa ou parâmetros de conexão e persistência inválidos.
        """
        with cls._construcao:
            if cls not in cls._instancias:
                instancia = super().__new__(cls)
                raiz = Path(__file__).resolve().parents[1]
                catalogo = json.loads((raiz / "Contracts/catalogo.json").read_text(encoding="utf-8"))
                pasta = raiz.parent / "Config" if raiz.name == "app" else raiz.parents[1] / "Config"
                try:
                    config = yaml.safe_load((pasta / "backend.yaml").read_text(encoding="utf-8"))
                    # O container recebe só o mapa publicado. Na árvore local usamos o mesmo arquivo.
                    contrato = (
                        pasta / "map.v2.json"
                        if raiz.name == "app"
                        else raiz.parent / "ServidorModbus/Contracts/Modbus/map.v2.json"
                    )
                    mapa = json.loads(contrato.read_text(encoding="utf-8"))
                    if type(config["porta"]) is not int or type(config["unidade"]) is not int:
                        raise ValueError("Porta e unidade devem ser inteiras.")
                    if type(config["timeout"]) not in (float, int):
                        raise ValueError("O timeout deve ser numérico.")
                    host = os.getenv("TQ_MODBUS_HOST", config["host"])
                    porta = int(os.getenv("TQ_MODBUS_PORT") or config["porta"])
                    timeout = float(os.getenv("TQ_MODBUS_TIMEOUT", config["timeout"]))
                    unidade = int(os.getenv("TQ_MODBUS_UNIT") or config["unidade"])
                    if not (
                        host.strip()
                        and 1 <= porta <= 65535
                        and 1 <= unidade <= 247
                        and 0 < timeout < math.inf
                    ):
                        raise ValueError("Confira endereço, porta, unidade e timeout em backend.yaml.")
                    # A pasta Data fica ao lado de Config, mesmo com outro diretório de execução.
                    caminho = pasta.parent / os.environ.get("TQ_DB_PATH", config["banco"])
                except (yaml.YAMLError, KeyError, TypeError, ValueError, AttributeError) as erro:
                    raise ValueError("Confira backend.yaml, o mapa e os parâmetros de conexão.") from erro
                historico = Tool_SqliteHistory(caminho.resolve())
                campo = Tool_PymodbusClient(host, porta, timeout, catalogo, mapa, unidade)
                guarda = Lock()
                instancia.adquirir = UseCase_AcquireMeasurement(campo, historico, guarda)
                instancia.comandar = UseCase_CommandEquipment(campo, historico, guarda)
                instancia.consultar = UseCase_ConsultSupervision(historico, catalogo)
                cls._instancias[cls] = instancia
            return cls._instancias[cls]

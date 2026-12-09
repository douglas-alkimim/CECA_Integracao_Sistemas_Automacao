"""Construção do grafo concreto usado pelas rotas FastAPI."""
import json
import os
from pathlib import Path
from threading import Lock

from Domains.Supervisao.Tools.Implementations.modbus_tcp import ClienteModbus
from Domains.Supervisao.Tools.Implementations.sqlalchemy_historico import HistoricoSQLAlchemy
from Domains.Supervisao.UseCases.adquirir import AdquirirMedicao
from Domains.Supervisao.UseCases.comandar import ComandarEquipamento
from Domains.Supervisao.UseCases.consultar import ConsultarSupervisao


class ComposicaoSupervisao:
    """Monta e publica o grafo completo sob o mesmo lock de construção."""

    _instancias = {}
    _construcao = Lock()

    def __new__(cls):
        """Monta o grafo sob exclusão mútua e publica a composição completa.

        Returns:
            Instância completa da composition, compartilhada pelo mesmo tipo e processo.

        Raises:
            ValueError: Porta ou timeout configurado com valor não numérico.
        """
        with cls._construcao:
            if cls not in cls._instancias:
                instancia = super().__new__(cls)
                raiz = Path(__file__).resolve().parents[1]
                catalogo = json.loads((raiz / "Contracts/catalogo.json").read_text(encoding="utf-8"))
                caminho = Path(os.environ.get("TQ_DB_PATH", raiz / "dados/planta_nivel.db")).resolve()
                origem = os.environ.get("TQ_LEGACY_DB")
                historico = HistoricoSQLAlchemy(caminho, Path(origem).resolve() if origem else None)
                campo = ClienteModbus(os.getenv("TQ_MODBUS_HOST", "127.0.0.1"), int(os.getenv("TQ_MODBUS_PORT", "1502")),
                                      float(os.getenv("TQ_MODBUS_TIMEOUT", "2.0")), catalogo)
                guarda = Lock()
                instancia.adquirir = AdquirirMedicao(campo, historico, guarda)
                instancia.comandar = ComandarEquipamento(campo, historico, guarda)
                instancia.consultar = ConsultarSupervisao(historico, catalogo)
                cls._instancias[cls] = instancia
            return cls._instancias[cls]

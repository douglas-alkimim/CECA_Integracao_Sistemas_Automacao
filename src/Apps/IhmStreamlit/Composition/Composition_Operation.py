"""Montagem e publicação atômica do grafo concreto de operação."""

import os
from pathlib import Path
import yaml
from threading import Lock
from urllib.parse import urlsplit
from Domains.Operation.Tools.Implementations.Tool_RestClient import Tool_RestClient
from Domains.Operation.Tools.Implementations.Tool_AlarmDetector import Tool_AlarmDetector
from Domains.Operation.UseCases.UseCase_OperateSupervision import UseCase_OperateSupervision


class Composition_Operation:
    """Grafo por classe concreta e processo, sem dados de sessões de operador."""

    _instancias = {}
    _trava = Lock()

    def __new__(cls):
        """Publica apenas uma composição cuja configuração e montagem concluíram.

        Returns:
            Instância completa da composition, compartilhada pelo mesmo tipo e processo.

        Raises:
            ValueError: A configuração ou um valor obrigatório está fora do perfil esperado.
        """
        with cls._trava:
            if cls not in cls._instancias:
                raiz = Path(__file__).resolve().parents[1]
                pasta = raiz.parent / "Config" if raiz.name == "ihm" else raiz.parents[1] / "Config"
                try:
                    config = yaml.safe_load((pasta / "streamlit.yaml").read_text(encoding="utf-8"))
                    url = os.getenv("API_URL", config["api"])
                    if type(config["periodo"]) is not int or config["periodo"] not in (1, 2, 5, 10):
                        raise ValueError("Período do Streamlit deve ser 1, 2, 5 ou 10 segundos.")
                    partes = urlsplit(url)
                    if (
                        partes.scheme not in {"http", "https"}
                        or not partes.hostname
                        or partes.query
                        or partes.fragment
                    ):
                        raise ValueError("API_URL deve conter a URL base HTTP da supervisão.")
                except (yaml.YAMLError, KeyError, TypeError, ValueError, AttributeError) as erro:
                    raise ValueError("Confira a URL e o período de streamlit.yaml e API_URL.") from erro
                instancia = super().__new__(cls)
                instancia.operacao = UseCase_OperateSupervision(
                    Tool_RestClient(url), Tool_AlarmDetector(), config["periodo"]
                )
                cls._instancias[cls] = instancia
            return cls._instancias[cls]

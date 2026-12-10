"""Montagem e publicação atômica do grafo concreto de operação."""
import os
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
                url = os.getenv("API_URL", "http://127.0.0.1:8000")
                partes = urlsplit(url)
                if partes.scheme not in {"http", "https"} or not partes.hostname or partes.query or partes.fragment:
                    raise ValueError("API_URL deve conter a URL base HTTP da supervisão.")
                instancia = super().__new__(cls)
                instancia.operacao = UseCase_OperateSupervision(Tool_RestClient(url), Tool_AlarmDetector())
                cls._instancias[cls] = instancia
            return cls._instancias[cls]


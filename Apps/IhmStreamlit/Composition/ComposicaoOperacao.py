"""Montagem e publicação atômica do grafo concreto de operação."""
import os
from threading import Lock
from urllib.parse import urlsplit
from Domains.Operacao.Tools.Implementations.ClienteRest import ClienteRest
from Domains.Operacao.Tools.Implementations.DetectorAlarmes import DetectorAlarmes
from Domains.Operacao.UseCases.OperarSupervisao import OperarSupervisao


class ComposicaoOperacao:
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
                instancia.operacao = OperarSupervisao(ClienteRest(url), DetectorAlarmes())
                cls._instancias[cls] = instancia
            return cls._instancias[cls]


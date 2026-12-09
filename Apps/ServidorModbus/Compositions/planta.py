"""Montagem concreta do equipamento no processo servidor."""

import os
from random import Random
from threading import Lock

from PlantaNivel.Entidades.tanque import Tanque
from PlantaNivel.Tools.Implementations.imagem_atomica import ImagemAtomica
from PlantaNivel.UseCases.operar_campo import OperarCampo


class ComposicaoPlanta:
    """Publica um grafo completo por classe concreta e processo."""

    _lock = Lock()

    def __new__(cls):
        """Monta o grafo sob exclusão mútua e publica a composição completa.

        Returns:
            Instância completa da composition, compartilhada pelo mesmo tipo e processo.

        Raises:
            ValueError: A configuração ou um valor obrigatório está fora do perfil esperado.
        """
        with cls._lock:
            anterior = cls.__dict__.get("_instancia")
            if anterior is not None:
                return anterior
            instancia = super().__new__(cls)
            cenario = os.getenv("TQ_CENARIO", "normal")
            semente = os.getenv("TQ_SEMENTE")
            tanque = Tanque(Random(int(semente) if semente is not None else None))
            if cenario in ("alto", "alto-estavel"):
                tanque.nivel = 97.0
                tanque.trip_nivel = True
                if cenario == "alto-estavel":
                    tanque.vazao_fixa = 0.0
            elif cenario == "baixo-estavel":
                tanque.nivel = 8.0
                tanque.vazao_fixa = 0.0
            elif cenario in ("pressao", "pressao-persistente"):
                tanque.pressao = 6.0
                tanque.trip_pressao = True
                tanque.pressao_de_ensaio_por = 2 if cenario == "pressao" else None
            elif cenario == "retida":
                tanque.trip_pressao = True
            elif cenario != "normal":
                raise ValueError("Cenário do equipamento desconhecido. Consulte o README do servidor.")
            instancia.operar = OperarCampo(ImagemAtomica(tanque))
            # Publicar somente depois de resolver toda a configuração.
            cls._instancia = instancia
            return instancia

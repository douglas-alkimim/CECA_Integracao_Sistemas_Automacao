"""Montagem concreta do equipamento no processo servidor."""

import math
import os
from pathlib import Path
from random import Random
from threading import Lock

import yaml

from Domains.LevelPlant.Entities.Entity_Tank import Entity_Tank
from Domains.LevelPlant.Tools.Implementations.Tool_AtomicImage import Tool_AtomicImage
from Domains.LevelPlant.UseCases.UseCase_OperateField import UseCase_OperateField


class Composition_Plant:
    """Publica um grafo completo por classe concreta e processo."""

    _lock = Lock()

    def __new__(cls):
        """Monta o grafo sob exclusão mútua e publica a composição completa.

        Returns:
            Instância completa da composição, compartilhada pelo mesmo tipo e processo.

        Raises:
            ValueError: A configuração ou um valor obrigatório está fora do perfil esperado.
        """
        with cls._lock:
            anterior = cls.__dict__.get("_instancia")
            if anterior is not None:
                return anterior
            instancia = super().__new__(cls)
            cenario = os.getenv("TQ_CENARIO", "normal")
            raiz = Path(__file__).resolve().parents[1]
            pasta = raiz.parent / "Config" if raiz.name == "app" else raiz.parents[1] / "Config"
            try:
                config = yaml.safe_load((pasta / "planta.yaml").read_text(encoding="utf-8"))
                if type(config["semente"]) is not int or type(config["segundos_por_passo"]) not in (int, float):
                    raise ValueError("A semente deve ser inteira e o passo deve ser numérico.")
                intervalo = float(os.getenv("TQ_SIM_INTERVAL") or config["segundos_por_passo"])
                semente = int(os.getenv("TQ_SEMENTE", config["semente"]))
                parametros = config["tanque"]
                medidas = (
                    "capacidade_m3",
                    "minutos_por_passo",
                    "nivel",
                    "nivel_desejado",
                    "limite_nivel",
                    "liberar_nivel",
                    "limite_pressao",
                )
                # O YAML descreve condições iniciais. Contadores e falhas de ensaio são privados.
                estados = ("bomba_1", "bomba_2", "valvula", "modo_automatico")
                if set(parametros) != set(medidas + estados):
                    raise ValueError("Campos inválidos em tanque.")
                for chave in medidas:
                    if type(parametros[chave]) not in (int, float):
                        raise ValueError(chave)
                tanque = Entity_Tank(Random(semente), **parametros)
            except (yaml.YAMLError, KeyError, TypeError, ValueError) as erro:
                raise ValueError("Verifique os campos de planta.yaml e o intervalo de ensaio.") from erro
            if not (
                math.isfinite(intervalo)
                and intervalo > 0
                and 0 < tanque.capacidade_m3 < math.inf
                and 0 < tanque.minutos_por_passo < math.inf
                and 0 <= tanque.nivel <= 100
                and 20 <= tanque.nivel_desejado <= 90
                and 0 <= tanque.liberar_nivel < tanque.limite_nivel <= 100
                and 0 < tanque.limite_pressao <= 8
                and all(
                    type(valor) is bool
                    for valor in (tanque.bomba_1, tanque.bomba_2, tanque.valvula, tanque.modo_automatico)
                )
            ):
                raise ValueError("Confira capacidade, tempos, estados e limites em planta.yaml.")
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
            tanque.verificar_protecoes()
            tanque.atualizar_indicacoes()
            instancia.operar = UseCase_OperateField(Tool_AtomicImage(tanque, intervalo))
            # Publicar somente depois de resolver toda a configuração.
            cls._instancia = instancia
            return instancia

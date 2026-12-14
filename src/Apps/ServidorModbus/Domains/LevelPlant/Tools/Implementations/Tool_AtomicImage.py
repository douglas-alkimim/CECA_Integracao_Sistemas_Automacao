"""Publicação atômica da imagem Modbus descrita em Contracts."""

import logging
from time import monotonic
from threading import Lock

from pymodbus.constants import Endian
from pymodbus.payload import BinaryPayloadBuilder

from Domains.LevelPlant.Entities.Entity_Tank import Entity_Tank
from Domains.LevelPlant.Tools.InterTool_FieldImage import InterTool_FieldImage
from Exceptions.Exception_FieldError import Exception_FieldError
from Exceptions.Exception_RejectedRequest import Exception_RejectedRequest


class Tool_AtomicImage(InterTool_FieldImage):
    """Mantém a entidade e copia a resposta antes de soltar o bloqueio."""

    def __init__(self, tanque: Entity_Tank, intervalo=1.0, relogio=monotonic) -> None:
        """Inicializa a imagem atômica sobre a entidade do tanque.

        Args:
            intervalo: Segundos reais por período.
            relogio: Fonte monotônica de segundos, substituível no teste.
            tanque: Entidade que contém o estado e as proteções do TQ-100.
        """
        self._tanque = tanque
        self._trava = Lock()
        self._intervalo = intervalo
        self._relogio = relogio
        self._inicio = relogio()

    def _atualizar(self) -> None:
        """Recupera todos os intervalos completos, dentro da trava da imagem."""
        # Origem fixa mantém a fração de tempo entre acessos de clientes distintos.
        passo_esperado = int((self._relogio() - self._inicio) / self._intervalo)
        while self._tanque.passos < passo_esperado:
            self._tanque.simular_passo()

    def _registradores(self) -> tuple[int, ...]:
        """Codifica a fotografia corrente nas dez palavras do mapa.

        Returns:
            Dez palavras de 16 bits da mesma fotografia de campo.
        """
        tanque = self._tanque
        construtor = BinaryPayloadBuilder(byteorder=Endian.BIG, wordorder=Endian.BIG)
        for valor in (tanque.nivel, tanque.vazao_entrada, tanque.vazao_saida, tanque.pressao):
            construtor.add_32bit_float(valor)
        estados = (
            tanque.bomba_1,
            tanque.bomba_2,
            tanque.valvula,
            tanque.modo_automatico,
            tanque.trip_nivel,
            tanque.trip_pressao,
        )
        mascara = sum(int(ativo) << bit for bit, ativo in enumerate(estados))
        return (*construtor.to_registers(), round(tanque.nivel_desejado * 10), mascara)

    def read(self, funcao: int, endereco: int, quantidade: int) -> tuple[int, ...]:
        """Lê um intervalo atualizado no instante do acesso.

        Args:
            funcao: Código da função de leitura Modbus.
            endereco: Endereço inicial relativo a zero.
            quantidade: Quantidade de bits ou palavras.

        Returns:
            Cópia imutável do intervalo solicitado.

        Raises:
            Exception_FieldError: Função, endereço ou quantidade inválidos.
        """
        if funcao not in (1, 2, 3, 4):
            raise Exception_FieldError(1)
        if not 1 <= quantidade <= (2000 if funcao <= 2 else 125):
            raise Exception_FieldError(3)
        fim = endereco + quantidade
        if endereco < 0 or fim > {1: 12, 2: 5, 3: 1, 4: 10}[funcao]:
            raise Exception_FieldError(2)
        if funcao == 1 and endereco < 10 and fim > 3:
            raise Exception_FieldError(2)
        with self._trava:
            self._atualizar()
            tanque = self._tanque
            atuadores = (tanque.bomba_1, tanque.bomba_2, tanque.valvula)
            if funcao == 1:
                if endereco >= 10:
                    return (tanque.modo_automatico, False)[endereco - 10 : fim - 10]
                return atuadores[endereco:fim]
            if funcao == 2:
                return (*atuadores, tanque.trip_nivel, tanque.trip_pressao)[endereco:fim]
            if funcao == 3:
                return (round(tanque.nivel_desejado * 10),)
            logging.getLogger("tq100.campo").info("leitura=%d", tanque.passos)
            return self._registradores()[endereco:fim]

    def write(self, funcao: int, endereco: int, valor: int) -> tuple[int, int]:
        """Aplica uma escrita e suas guardas sob o mesmo lock da leitura.

        Args:
            funcao: Função de escrita FC05 ou FC06.
            endereco: Endereço Modbus inicial relativo a zero.
            valor: Palavra codificada de coil ou holding register.

        Returns:
            Endereço e valor ecoados.

        Raises:
            Exception_FieldError: Pedido inválido ou atuação recusada por modo ou proteção.
        """
        if funcao not in (5, 6):
            raise Exception_FieldError(1)
        if funcao == 6:
            if endereco != 0:
                raise Exception_FieldError(2)
            if not 200 <= valor <= 900:
                raise Exception_FieldError(3)
        elif endereco not in (0, 1, 2, 10, 11):
            raise Exception_FieldError(2)
        elif valor not in (0, 0xFF00):
            raise Exception_FieldError(3)

        with self._trava:
            # O comando recebido agora não altera os períodos anteriores.
            self._atualizar()
            tanque = self._tanque
            try:
                if funcao == 6:
                    tanque.nivel_desejado = valor / 10
                elif endereco == 10:
                    tanque.modo_automatico = bool(valor)
                elif endereco == 11:
                    if valor:
                        tanque.rearmar()
                else:
                    tanque.atuar(("bomba_1", "bomba_2", "valvula")[endereco], bool(valor))
            except Exception_RejectedRequest as erro:
                raise Exception_FieldError(6) from erro
            tanque.atualizar_indicacoes()
            return endereco, valor

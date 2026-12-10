"""Publicação atômica da imagem Modbus descrita em Contracts."""

import logging
from threading import Lock

from pymodbus.constants import Endian
from pymodbus.payload import BinaryPayloadBuilder

from Domains.LevelPlant.Entities.Entity_Tank import Entity_Tank
from Domains.LevelPlant.Tools.InterTool_FieldImage import InterTool_FieldImage
from Exceptions.Exception_FieldError import Exception_FieldError
from Exceptions.Exception_RejectedRequest import Exception_RejectedRequest


class Tool_AtomicImage(InterTool_FieldImage):
    """Mantém a entidade e copia a resposta antes de soltar o bloqueio."""

    def __init__(self, tanque: Entity_Tank) -> None:
        """Inicializa a imagem atômica sobre a entidade do tanque.

        Args:
            tanque: Entidade que contém o estado e as proteções do TQ-100.
        """
        self._tanque = tanque
        self._trava = Lock()

    def _registradores(self) -> tuple[int, ...]:
        """Codifica a fotografia corrente nas dez palavras do mapa.

        Returns:
            Dez palavras de 16 bits da mesma fotografia de campo.
        """
        t = self._tanque
        construtor = BinaryPayloadBuilder(byteorder=Endian.BIG, wordorder=Endian.BIG)
        for valor in (t.nivel, t.entrada, t.saida, t.pressao):
            construtor.add_32bit_float(valor)
        estados = (t.bomba_1, t.bomba_2, t.valvula, t.automatico, t.trip_nivel, t.trip_pressao)
        mascara = sum(int(ativo) << bit for bit, ativo in enumerate(estados))
        return (*construtor.to_registers(), t.referencia, mascara)

    def read(self, funcao: int, endereco: int, quantidade: int) -> tuple[int, ...]:
        """Lê um intervalo sem evoluir a planta.

        Args:
            funcao: Código da função de leitura Modbus.
            endereco: Endereço inicial relativo a zero.
            quantidade: Quantidade de bits ou palavras.

        Returns:
            Cópia imutável do intervalo solicitado.

        Raises:
            Exception_FieldError: Função, endereço ou quantidade inválidos.
        """
        limite = 2000 if funcao <= 2 else 125
        if not 1 <= quantidade <= limite:
            raise Exception_FieldError(3)
        t = self._tanque
        if funcao == 1:
            pontos = {0: t.bomba_1, 1: t.bomba_2, 2: t.valvula, 10: t.automatico, 11: False}
            try:
                return tuple(int(pontos[i]) for i in range(endereco, endereco + quantidade))
            except KeyError as erro:
                raise Exception_FieldError(2) from erro
        if funcao == 2:
            dados = (int(t.bomba_1), int(t.bomba_2), int(t.valvula), int(t.trip_nivel), int(t.trip_pressao))
            if endereco + quantidade > len(dados):
                raise Exception_FieldError(2)
            return dados[endereco:endereco + quantidade]
        tamanho = {3: 1, 4: 10}[funcao]
        if endereco + quantidade > tamanho:
            raise Exception_FieldError(2)
        if funcao == 3:
            dados = (t.referencia,)
        else:
            dados = self._registradores()
            logging.getLogger("tq100.campo").info("leitura=%d", t.passos)
        return dados[endereco:endereco + quantidade]

    def write(self, funcao: int, endereco: int, valor: int) -> tuple[int, int]:
        """Aplica uma escrita e suas guardas sob o mesmo lock da leitura.

        Args:
            funcao: Função de escrita FC05 ou FC06.
            endereco: Endereço Modbus inicial relativo a zero.
            valor: Palavra codificada de coil ou holding register.

        Returns:
            Endereço e valor ecoados.

        Raises:
            Exception_FieldError: Endereço, valor ou função inválidos.
            Exception_RejectedRequest: O modo ou uma proteção recusou a atuação.
        """
        t = self._tanque
        if funcao == 6:
            if endereco != 0:
                raise Exception_FieldError(2)
            if not 200 <= valor <= 900:
                raise Exception_FieldError(3)
            t.referencia = valor
            t.protecoes()
            return endereco, valor
        if endereco not in (0, 1, 2, 10, 11):
            raise Exception_FieldError(2)
        if valor not in (0x0000, 0xFF00):
            raise Exception_FieldError(3)
        ligado = bool(valor)
        try:
            if endereco == 10:
                t.automatico = ligado
            elif endereco == 11:
                if ligado:
                    t.rearmar()
            else:
                atributo = ("bomba_1", "bomba_2", "valvula")[endereco]
                t.atuar(atributo, ligado)
        except Exception_RejectedRequest as erro:
            raise Exception_FieldError(6) from erro
        t.protecoes()
        return endereco, valor

    def pode_escrever(self, funcao: int, endereco: int) -> bool:
        """Informa se uma escrita passaria pelas guardas operacionais.

        Args:
            funcao: Código da função de escrita Modbus.
            endereco: Endereço relativo a zero.

        Returns:
            Verdadeiro quando a escrita pode ser tentada.
        """
        t = self._tanque
        if funcao == 6:
            return endereco == 0
        if funcao != 5 or endereco not in (0, 1, 2, 10, 11):
            return False
        if endereco in (0, 1, 2):
            return not (t.automatico or t.trip_nivel or t.trip_pressao)
        if endereco == 11:
            return t.pressao <= 5
        return True

    def advance(self) -> None:
        """Avança a planta em um passo de cinco minutos simulados."""
        self._tanque.advance()

"""Publicação e confirmação atômicas da imagem Modbus descrita em Contracts."""

import logging
import struct
from threading import Lock

from PlantaNivel.Entidades.tanque import Tanque
from PlantaNivel.Tools.imagem import InterfaceImagem
from excecoes import ErroCampo, PedidoRecusado


class ImagemAtomica(InterfaceImagem):
    """Mantém a entidade e copia a resposta antes de soltar o bloqueio."""

    def __init__(self, tanque: Tanque):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            tanque: Entidade que contém o estado e as proteções do tanque.
        """
        self._tanque = tanque
        self._trava = Lock()

    def _registradores(self) -> tuple[int, ...]:
        """Codifica a fotografia atual nas dez palavras em ordem de rede.

        Returns:
            Dez palavras de 16 bits da mesma fotografia de campo.
        """
        t = self._tanque
        flutuantes = struct.pack(">4f", t.nivel, t.entrada, t.saida, t.pressao)
        estados = (t.bomba_1, t.bomba_2, t.valvula, t.automatico, t.trip_nivel, t.trip_pressao)
        mascara = sum(int(ativo) << bit for bit, ativo in enumerate(estados))
        return (*struct.unpack(">8H", flutuantes), t.referencia, mascara)

    def _ler(self, funcao: int, endereco: int, quantidade: int) -> tuple[int, ...]:
        """Valida todo o intervalo antes de decidir se é uma aquisição.

        Args:
            funcao: Código da função de leitura Modbus.
            endereco: Endereço Modbus inicial, relativo a zero.
            quantidade: Quantidade de bits ou palavras do intervalo.

        Returns:
            Bits ou palavras do intervalo solicitado em uma tupla imutável.

        Raises:
            ErroCampo: Função, endereço, valor ou condição operacional incompatível com o mapa.
        """
        limite = 2000 if funcao <= 2 else 125
        if not 1 <= quantidade <= limite:
            raise ErroCampo(3)
        t = self._tanque
        if funcao == 1:
            pontos = {0: t.bomba_1, 1: t.bomba_2, 2: t.valvula, 10: t.automatico, 11: False}
            try:
                return tuple(int(pontos[i]) for i in range(endereco, endereco + quantidade))
            except KeyError as erro:
                raise ErroCampo(2) from erro
        tamanho = {2: 5, 3: 1, 4: 10}[funcao]
        if endereco + quantidade > tamanho:
            raise ErroCampo(2)
        if funcao == 4:
            if endereco == 0 and quantidade == 10:
                t.adquirir()
                logging.getLogger("tq100.campo").info("aquisicao=%d", t.passos)
            dados = self._registradores()
        elif funcao == 3:
            dados = (t.referencia,)
        else:
            dados = (int(t.bomba_1), int(t.bomba_2), int(t.valvula), int(t.trip_nivel), int(t.trip_pressao))
        return dados[endereco:endereco + quantidade]

    def _escrever(self, funcao: int, endereco: int, valor: int) -> None:
        """Aplica uma escrita e suas guardas sob o mesmo lock da leitura.

        Args:
            funcao: Função de escrita FC05 ou FC06.
            endereco: Endereço Modbus inicial, relativo a zero.
            valor: Palavra codificada de coil ou holding register.

        Raises:
            ErroCampo: Função, endereço, valor ou condição operacional incompatível com o mapa.
        """
        t = self._tanque
        if funcao == 6:
            if endereco != 0:
                raise ErroCampo(2)
            if not 200 <= valor <= 900:
                raise ErroCampo(3)
            t.referencia = valor
            return
        if endereco not in (0, 1, 2, 10, 11):
            raise ErroCampo(2)
        if valor not in (0x0000, 0xFF00):
            raise ErroCampo(3)
        ligado = bool(valor)
        if endereco == 10:
            # Os estados efetivos permanecem como comandos na transferência para MANUAL.
            t.automatico = ligado
        elif endereco == 11:
            if ligado:
                t.rearmar()
        else:
            atributo = ("bomba_1", "bomba_2", "valvula")[endereco]
            t.atuar(atributo, ligado)
        t.protecoes()

    def atender(self, funcao: int, endereco: int, valor: int) -> tuple[int, ...]:
        """Executa uma operação atômica no mapa de equipamentos.

        Args:
            funcao: Função de leitura ou escrita.
            endereco: Endereço de campo base zero.
            valor: Quantidade ou valor bruto de comando.

        Returns:
            Cópia imutável dos registros ou eco do comando.

        Raises:
            ErroCampo: Pedido recusado por endereço, valor, função ou condição operativa.
        """
        with self._trava:
            if funcao in (1, 2, 3, 4):
                return self._ler(funcao, endereco, valor)
            if funcao in (5, 6):
                try:
                    self._escrever(funcao, endereco, valor)
                except PedidoRecusado as erro:
                    raise ErroCampo(6) from erro
                return endereco, valor
            raise ErroCampo(1)

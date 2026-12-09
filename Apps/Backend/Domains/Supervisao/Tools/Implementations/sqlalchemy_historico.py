"""Repositório de supervisão com sessões SQLAlchemy curtas."""
from dataclasses import asdict
from datetime import datetime, timezone
from functools import wraps

from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from Domains.Supervisao.DTOs.registros import Evento, Medicao
from Domains.Supervisao.Tools.historico import Historico
from Domains.Supervisao.Tools.Implementations.persistencia import (
    EVENTOS, FUSO, MEDICOES, criar_motor, instante_utc, migrar, preparar_arquivo,
)
from Exceptions.falhas import FalhaArmazenamento


def traduzir(funcao):
    """Converte falhas de infraestrutura em uma exceção neutra com a causa preservada.

    Args:
        funcao: Função ou operação a adaptar.

    Returns:
        Função que preserva a operação e normaliza as falhas do armazenamento.
    """
    @wraps(funcao)
    def protegida(*args, **kwargs):
        """Encaminha a operação e traduz falhas do armazenamento.

        Args:
            *args: Argumentos posicionais repassados à operação original.
            **kwargs: Argumentos nomeados repassados à operação original.

        Returns:
            Resultado da operação original quando a transação termina.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        try:
            return funcao(*args, **kwargs)
        except (SQLAlchemyError, OSError, ValueError, KeyError) as erro:
            raise FalhaArmazenamento("Armazenamento de supervisão indisponível.") from erro
    return protegida


class HistoricoSQLAlchemy(Historico):
    """Mantém a conexão e a transação no escopo de cada operação."""

    def __init__(self, caminho, legado=None):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            caminho: Arquivo SQLite de destino gravável pela supervisão.
            legado: Caminho opcional da base v0 aberta para leitura.
        """
        self.caminho = caminho
        self.legado = legado
        self.engine = criar_motor(caminho)
        self.sessao = sessionmaker(bind=self.engine)

    @traduzir
    def iniciar(self):
        """Cria ou migra apenas o arquivo de trabalho.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        preparar_arquivo(self.caminho, self.legado)
        migrar(self.engine)

    def encerrar(self):
        """Libera o pool de conexões."""
        self.engine.dispose()

    @traduzir
    def saude(self):
        """Confirma acesso ao esquema sem criar linhas.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self.sessao() as sessao:
            sessao.execute(select(MEDICOES.c.id).limit(1)).first()

    @traduzir
    def guardar(self, fotografia):
        """Grava a linha completa e fecha a transação antes de devolvê-la.

        Args:
            fotografia: Valores completos de uma aquisição de campo.

        Returns:
            Medição persistida com ID e instante de aquisição.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        agora = datetime.now(timezone.utc)
        local = agora.astimezone(FUSO)
        dados = dict(**asdict(fotografia), instante=instante_utc(agora), data=local.date().isoformat(),
                     hora=local.time().isoformat(timespec="microseconds"), qualidade="boa")
        with self.sessao.begin() as sessao:
            chave = sessao.execute(MEDICOES.insert().values(**dados)).inserted_primary_key[0]
        return Medicao(id=chave, **dados)

    @traduzir
    def medicoes(self, quantidade):
        """Projeta apenas colunas operacionais das últimas N aquisições completas.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Lista das últimas medições em ordem crescente de ID.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self.sessao() as sessao:
            linhas = sessao.execute(select(MEDICOES).order_by(MEDICOES.c.id.desc()).limit(quantidade)).mappings().all()
            return [Medicao(**dado) for dado in reversed(linhas)]

    @traduzir
    def eventos(self, quantidade):
        """Consulta as intenções da mais recente para a mais antiga.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Eventos de auditoria em ordem decrescente de ID.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self.sessao() as sessao:
            consulta = select(EVENTOS).order_by(EVENTOS.c.id.desc()).limit(quantidade)
            return [Evento(**dado) for dado in sessao.execute(consulta).mappings()]

    @traduzir
    def _buscar(self, expressao):
        """Projeta o primeiro evento correspondente ou retorna ausência.

        Args:
            expressao: Predicado SQLAlchemy que identifica os eventos desejados.

        Returns:
            Primeiro evento na ordenação consultada, ou None.
        """
        with self.sessao() as sessao:
            consulta = select(EVENTOS).where(expressao).order_by(EVENTOS.c.id.desc()).limit(1)
            linha = sessao.execute(consulta).mappings().first()
            return Evento(**linha) if linha else None

    def evento(self, chave):
        """Localiza uma tentativa via chave durável.

        Args:
            chave: UUID da intenção a localizar ou correlacionar.

        Returns:
            Evento associado ao UUID, ou indicação de que a chave é desconhecida.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        return self._buscar(EVENTOS.c.intencao == chave)

    def ultimo_evento(self, origem):
        """Obtém o feedback mais recente de um canal específico.

        Args:
            origem: Canal de operação usado pela IHM.

        Returns:
            Último evento associado ao canal, ou indicação de ausência.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        return self._buscar(EVENTOS.c.origem == origem)

    @traduzir
    def reservar(self, pedido):
        """Conclui o commit da intenção antes de autorizar I/O de campo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Evento pendente cujo UUID já foi gravado.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        dados = dict(intencao=pedido.chave, origem=pedido.origem, alvo=pedido.alvo, solicitado=pedido.valor,
                     instante=instante_utc(datetime.now(timezone.utc)), resultado="pendente",
                     descricao="Solicitação registrada. Aguardando confirmação.", confirmado=None)
        with self.sessao.begin() as sessao:
            chave = sessao.execute(EVENTOS.insert().values(**dados)).inserted_primary_key[0]
        return Evento(id=chave, **dados)

    @traduzir
    def finalizar(self, evento):
        """Persiste o resultado da escrita em uma transação própria.

        Args:
            evento: Registro de auditoria com o resultado da atuação.

        Returns:
            Evento com o resultado durável da atuação.

        Raises:
            FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
        """
        with self.sessao.begin() as sessao:
            alteracao = update(EVENTOS).where(EVENTOS.c.id == evento.id).values(
                resultado=evento.resultado, confirmado=evento.confirmado, descricao=evento.descricao)
            if sessao.execute(alteracao).rowcount != 1:
                raise FalhaArmazenamento("Reserva da intenção não encontrada.")
        return evento

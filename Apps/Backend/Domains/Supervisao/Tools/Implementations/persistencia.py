"""Esquema transacional e preparação do SQLite por SQLAlchemy."""
from dataclasses import fields
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import Column, Float, Integer, MetaData, String, Table, create_engine, event, inspect
from sqlalchemy.engine import URL

from Domains.Supervisao.DTOs.registros import Fotografia
from Exceptions.falhas import FalhaArmazenamento


FUSO = ZoneInfo("America/Sao_Paulo")
VARIAVEIS = tuple(campo.name for campo in fields(Fotografia))
METADADOS = MetaData()
MEDICOES = Table("medicoes", METADADOS,
    Column("id", Integer, primary_key=True), Column("instante", String, nullable=False),
    Column("data", String, nullable=False), Column("hora", String, nullable=False), Column("qualidade", String, nullable=False),
    *(Column(nome, Float if indice < 5 else Integer, nullable=False) for indice, nome in enumerate(VARIAVEIS)),
    sqlite_autoincrement=True,
)
EVENTOS = Table("eventos", METADADOS,
    Column("id", Integer, primary_key=True), Column("intencao", String, unique=True),
    Column("instante", String, nullable=False), Column("origem", String, nullable=False), Column("alvo", String, nullable=False),
    Column("solicitado", Float), Column("confirmado", Float), Column("resultado", String, nullable=False),
    Column("descricao", String, nullable=False), sqlite_autoincrement=True,
)


def instante_utc(instante):
    """Formata um datetime com fuso em UTC para o contrato REST.

    Args:
        instante: Instante com informação de fuso.

    Returns:
        Texto RFC 3339 em UTC com precisão de microssegundos.
    """
    return instante.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def criar_motor(caminho):
    """Cria o engine com transação explícita, inclusive para DDL e PRAGMAs.

    Args:
        caminho: Arquivo gravável do backend.

    Returns:
        Engine SQLAlchemy ainda sem conexão aberta.
    """
    engine = create_engine(URL.create("sqlite", database=str(caminho)), connect_args={"timeout": 10})

    @event.listens_for(engine, "connect")
    def configurar(conexao, registro):
        """Delega o controle da transação SQLite ao engine SQLAlchemy.

        Args:
            conexao: Conexão DB-API recebida pelo evento de abertura do pool.
            registro: Registro de conexão do pool fornecido pelo SQLAlchemy.
        """
        conexao.isolation_level = None

    @event.listens_for(engine, "begin")
    def iniciar(conexao):
        """Abre uma transação explícita antes das operações SQLAlchemy.

        Args:
            conexao: Conexão ativa usada na operação.
        """
        conexao.exec_driver_sql("BEGIN")

    return engine


def preparar_esquema(engine):
    """Cria o esquema v2 em base vazia ou valida uma base v2 existente.

    Args:
        engine: Engine configurado para incluir DDL no controle de transação.

    Raises:
        FalhaArmazenamento: Versão, integridade ou esquema desconhecidos.
    """
    with engine.begin() as conexao:
        versao = conexao.exec_driver_sql("PRAGMA user_version").scalar_one()
        if conexao.exec_driver_sql("PRAGMA quick_check").scalars().all() != ["ok"]:
            raise FalhaArmazenamento("O arquivo de trabalho não passou na verificação de integridade.")
        nomes = set(inspect(conexao).get_table_names())
        if versao == 2:
            for tabela in (MEDICOES, EVENTOS):
                if tabela.name not in nomes or set(tabela.c.keys()) != {c["name"] for c in inspect(conexao).get_columns(tabela.name)}:
                    raise FalhaArmazenamento("Versão 2 com esquema incompatível.")
            return
        if versao != 0:
            raise FalhaArmazenamento("Versão de esquema não suportada. Apague o arquivo SQLite e inicie com uma base nova.")
        if nomes:
            raise FalhaArmazenamento("Base existente sem versão 2 não é suportada. Apague o arquivo SQLite e inicie com uma base nova.")
        METADADOS.create_all(conexao)
        conexao.exec_driver_sql("PRAGMA user_version=2")

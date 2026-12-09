"""Esquema, restauração inicial e migração transacional do SQLite por SQLAlchemy."""
import os
import tempfile
from dataclasses import fields
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import Column, Float, Integer, MetaData, String, Table, create_engine, event, inspect, select, text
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


def preparar_arquivo(destino, legado):
    """Publica uma cópia consistente sem substituir uma base já presente.

    Args:
        destino: Arquivo de trabalho no volume da API.
        legado: Origem opcional aberta em modo somente leitura.

    Raises:
        FalhaArmazenamento: O arquivo ou a transação não permitiu concluir a operação.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    if legado is None:
        return
    if destino == legado:
        raise FalhaArmazenamento("Use um destino diferente da origem legada.")
    if destino.exists():
        return
    if not legado.is_file():
        raise FalhaArmazenamento("O arquivo de origem indicado não existe.")
    # VACUUM INTO inclui transações de WAL já confirmadas na origem. O link
    # de publicação falha atomicamente se outro processo tiver criado o destino.
    origem = create_engine(f"sqlite:///{legado.as_uri()}?mode=ro&uri=true")
    try:
        with tempfile.TemporaryDirectory(dir=destino.parent) as pasta:
            copia = Path(pasta) / "copia.db"
            with origem.connect() as leitura:
                leitura.execute(text("VACUUM INTO :copia"), {"copia": str(copia)})
            try:
                if os.name == "nt":
                    # MoveFileW recusa um destino existente. Também funciona em volumes sem hard links.
                    os.rename(copia, destino)
                else:
                    os.link(copia, destino)
            except FileExistsError:
                pass
    finally:
        origem.dispose()


def _copiar_legado(conexao):
    """Converte linhas preservando as tabelas v0 integrais para reconciliação.

    Args:
        conexao: Conexão ativa usada na operação.
    """
    for tabela in ("medicoes", "eventos"):
        conexao.exec_driver_sql(f"ALTER TABLE {tabela} RENAME TO legado_v0_{tabela}")
    METADADOS.create_all(conexao)
    antigas = MetaData()
    medicoes = Table("legado_v0_medicoes", antigas, autoload_with=conexao)
    eventos = Table("legado_v0_eventos", antigas, autoload_with=conexao)
    for linha in conexao.execute(select(medicoes).order_by(medicoes.c.id)).mappings():
        horario = datetime.fromisoformat(f"{linha['data']}T{linha['hora']}").replace(tzinfo=FUSO)
        valores = {campo: linha[campo] for campo in ("id", "data", "hora", *VARIAVEIS)}
        conexao.execute(MEDICOES.insert().values(**valores, instante=instante_utc(horario), qualidade="boa"))
    for linha in conexao.execute(select(eventos).order_by(eventos.c.id)).mappings():
        horario = datetime.fromisoformat(f"{linha['data']}T{linha['hora']}").replace(tzinfo=FUSO)
        conexao.execute(EVENTOS.insert().values(id=linha["id"], instante=instante_utc(horario), origem="legado",
                        alvo="legado", resultado="legado", descricao=linha["descricao"]))
    # Uma origem que apagou sua última linha pode ter seq maior que MAX(id).
    # A primeira gravação v2 deve respeitar também esses IDs históricos.
    for nome in ("medicoes", "eventos"):
        anterior = conexao.execute(text("SELECT seq FROM sqlite_sequence WHERE name = :nome"),
                                   {"nome": f"legado_v0_{nome}"}).scalar_one_or_none()
        if anterior is not None:
            atualizado = conexao.execute(text("UPDATE sqlite_sequence SET seq = max(seq, :seq) WHERE name = :nome"),
                                          {"seq": anterior, "nome": nome})
            if atualizado.rowcount == 0:
                conexao.execute(text("INSERT INTO sqlite_sequence (name, seq) VALUES (:nome, :seq)"),
                                {"nome": nome, "seq": anterior})


def migrar(engine):
    """Avança uma base v0 conhecida ou cria base nova em uma única transação.

    Args:
        engine: Engine configurado para incluir DDL no controle de transação.

    Raises:
        FalhaArmazenamento: Versão, integridade ou esquema desconhecidos.
    """
    with engine.begin() as conexao:
        versao = conexao.exec_driver_sql("PRAGMA user_version").scalar_one()
        if conexao.exec_driver_sql("PRAGMA quick_check").scalars().all() != ["ok"]:
            raise FalhaArmazenamento("A cópia de trabalho não passou na verificação de integridade.")
        nomes = set(inspect(conexao).get_table_names())
        if versao == 2:
            for tabela in (MEDICOES, EVENTOS):
                if tabela.name not in nomes or set(tabela.c.keys()) != {c["name"] for c in inspect(conexao).get_columns(tabela.name)}:
                    raise FalhaArmazenamento("Versão 2 com esquema incompatível.")
            return
        if versao != 0:
            raise FalhaArmazenamento("Versão de esquema desconhecida.")
        if nomes == {"medicoes", "eventos"}:
            _copiar_legado(conexao)
        elif not nomes:
            METADADOS.create_all(conexao)
        else:
            raise FalhaArmazenamento("Esquema de origem desconhecido.")
        conexao.exec_driver_sql("PRAGMA user_version=2")

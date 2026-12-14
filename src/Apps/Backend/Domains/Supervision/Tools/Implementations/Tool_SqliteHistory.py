"""Repositório de supervisão com `sqlite3` e transações curtas."""

import sqlite3
from contextlib import closing
from dataclasses import asdict, fields, replace
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo

from Domains.Supervision.DTOs.DTO_Event import DTO_Event
from Domains.Supervision.DTOs.DTO_FieldImage import DTO_FieldImage
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent
from Domains.Supervision.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Supervision.Tools.InterTool_History import InterTool_History
from Exceptions.Exception_StorageFailure import Exception_StorageFailure


FUSO = ZoneInfo("America/Sao_Paulo")
VARIAVEIS = tuple(campo.name for campo in fields(DTO_FieldImage))
COLUNAS_MEDICAO = ("id", "instante", "data", "hora", "qualidade", *VARIAVEIS)
COLUNAS_EVENTO = (
    "id",
    "intencao",
    "instante",
    "origem",
    "alvo",
    "solicitado",
    "confirmado",
    "resultado",
    "descricao",
)
ESQUEMA = (
    """
    CREATE TABLE medicoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        instante TEXT NOT NULL,
        data TEXT NOT NULL,
        hora TEXT NOT NULL,
        qualidade TEXT NOT NULL,
        nivel REAL NOT NULL,
        vazao_entrada REAL NOT NULL,
        vazao_saida REAL NOT NULL,
        pressao_recalque REAL NOT NULL,
        setpoint_nivel REAL NOT NULL,
        bomba_1 INTEGER NOT NULL,
        bomba_2 INTEGER NOT NULL,
        valvula_saida INTEGER NOT NULL,
        modo_automatico INTEGER NOT NULL,
        trip_nivel INTEGER NOT NULL,
        trip_pressao INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE eventos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        intencao TEXT NOT NULL UNIQUE,
        instante TEXT NOT NULL,
        origem TEXT NOT NULL,
        alvo TEXT NOT NULL,
        solicitado REAL,
        confirmado REAL,
        resultado TEXT NOT NULL,
        descricao TEXT NOT NULL
    )
    """,
)


class Tool_SqliteHistory(InterTool_History):
    """Mantém uma conexão e uma transação no escopo de cada operação."""

    @staticmethod
    def _instante_utc(instante: datetime) -> str:
        """Formata um datetime com fuso em UTC para o contrato REST.

        Args:
            instante: Instante com informação de fuso.

        Returns:
            Texto RFC 3339 em UTC com precisão de microssegundos.
        """
        return instante.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")

    @staticmethod
    def _traduzir(funcao):
        """Converte falhas do driver em uma exceção neutra de armazenamento.

        Args:
            funcao: Operação pública do repositório.

        Returns:
            Função que preserva o resultado e normaliza falhas de SQLite.
        """

        @wraps(funcao)
        def protegida(*args, **kwargs):
            """Executa a operação e traduz erros de infraestrutura.

            Args:
                *args: Argumentos posicionais da operação.
                **kwargs: Argumentos nomeados da operação.

            Returns:
                Resultado da operação original.

            Raises:
                Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
            """
            try:
                return funcao(*args, **kwargs)
            except (sqlite3.Error, OSError, ValueError, KeyError) as erro:
                raise Exception_StorageFailure("Armazenamento de supervisão indisponível.") from erro

        return protegida

    def __init__(self, caminho: str | Path) -> None:
        """Inicializa o repositório com o arquivo SQLite de destino.

        Args:
            caminho: Arquivo SQLite gravável pela supervisão.
        """
        self.caminho = Path(caminho)

    def _conexao(self) -> sqlite3.Connection:
        """Abre uma conexão configurada e sem transação implícita.

        Returns:
            Conexão SQLite com row factory por nome e transação manual.
        """
        conexao = sqlite3.connect(self.caminho, timeout=10, isolation_level=None)
        conexao.row_factory = sqlite3.Row
        conexao.execute("PRAGMA foreign_keys=ON")
        return conexao

    def _executar(self, conexao: sqlite3.Connection, sql: str, parametros=()):
        """Executa uma instrução SQL; ponto de injeção controlada nos testes.

        Args:
            conexao: Conexão SQLite ativa.
            sql: Instrução SQL a executar.
            parametros: Parâmetros posicionais da instrução.

        Returns:
            Cursor resultante da execução.
        """
        return conexao.execute(sql, parametros)

    @_traduzir
    def iniciar(self) -> None:
        """Cria o diretório e prepara o esquema v2 em banco vazio ou v2.

        Raises:
            Exception_StorageFailure: Versão, integridade ou esquema desconhecidos.
        """
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conexao()) as conexao:
            try:
                conexao.execute("BEGIN IMMEDIATE")
                versao = conexao.execute("PRAGMA user_version").fetchone()[0]
                integridade = [linha[0] for linha in conexao.execute("PRAGMA quick_check")]
                if integridade != ["ok"]:
                    raise Exception_StorageFailure(
                        "O arquivo de trabalho não passou na verificação de integridade."
                    )
                nomes = {
                    linha[0] for linha in conexao.execute("SELECT name FROM sqlite_master WHERE type='table'")
                }
                if versao == 2:
                    self._validar_esquema(conexao, nomes)
                    conexao.commit()
                    return
                if versao != 0 or nomes:
                    raise Exception_StorageFailure(
                        "Versão de esquema não suportada ou base existente sem versão 2. "
                        "Apague o arquivo SQLite e inicie com uma base nova."
                    )
                for sql in ESQUEMA:
                    self._executar(conexao, sql)
                conexao.execute("PRAGMA user_version=2")
                conexao.commit()
            except Exception:
                conexao.rollback()
                raise

    def _validar_esquema(self, conexao: sqlite3.Connection, nomes: set[str]) -> None:
        """Confere tabelas e colunas do esquema v2 existente.

        Args:
            conexao: Conexão SQLite ativa.
            nomes: Tabelas encontradas na base.

        Raises:
            Exception_StorageFailure: O esquema v2 está incompatível.
        """
        for tabela, colunas in (("medicoes", COLUNAS_MEDICAO), ("eventos", COLUNAS_EVENTO)):
            if tabela not in nomes:
                raise Exception_StorageFailure("Versão 2 com esquema incompatível.")
            atuais = tuple(linha[1] for linha in conexao.execute(f"PRAGMA table_info({tabela})"))
            if atuais != colunas:
                raise Exception_StorageFailure("Versão 2 com esquema incompatível.")

        # A chave precisa ser única por si só. Um índice parcial ou composto
        # permitiria que o mesmo UUID acionasse duas escritas no equipamento.
        indices = conexao.execute("PRAGMA index_list(eventos)")
        for indice in indices:
            if indice["unique"] and not indice["partial"]:
                campos = conexao.execute("SELECT name FROM pragma_index_info(?)", (indice["name"],))
                if [campo[0] for campo in campos] == ["intencao"]:
                    return
        raise Exception_StorageFailure("Falta a restrição UNIQUE de eventos.intencao.")

    def encerrar(self) -> None:
        """Libera recursos persistentes; cada operação usa conexão própria."""

    @_traduzir
    def saude(self) -> None:
        """Confirma acesso ao esquema sem criar linhas.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        with closing(self._conexao()) as conexao:
            conexao.execute("SELECT 1 FROM medicoes LIMIT 1").fetchone()

    @_traduzir
    def guardar(self, fotografia: DTO_FieldImage) -> DTO_Measurement:
        """Grava a linha completa e confirma o commit antes de devolvê-la.

        Args:
            fotografia: Valores completos de uma aquisição de campo.

        Returns:
            Medição persistida com ID e instante de aquisição.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        agora = datetime.now(timezone.utc)
        local = agora.astimezone(FUSO)
        dados = {
            **asdict(fotografia),
            "instante": self._instante_utc(agora),
            "data": local.date().isoformat(),
            "hora": local.time().isoformat(timespec="microseconds"),
            "qualidade": "boa",
        }
        with closing(self._conexao()) as conexao:
            try:
                conexao.execute("BEGIN IMMEDIATE")
                marcas = ", ".join("?" for _ in COLUNAS_MEDICAO[1:])
                cursor = conexao.execute(
                    f"INSERT INTO medicoes ({', '.join(COLUNAS_MEDICAO[1:])}) VALUES ({marcas})",
                    tuple(dados[nome] for nome in COLUNAS_MEDICAO[1:]),
                )
                chave = cursor.lastrowid
                conexao.commit()
            except Exception:
                conexao.rollback()
                raise
        return DTO_Measurement(id=chave, **dados)

    @_traduzir
    def medicoes(self, quantidade: int) -> list[DTO_Measurement]:
        """Projeta as últimas N aquisições completas em ordem crescente.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Lista das últimas medições em ordem crescente de ID.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        with closing(self._conexao()) as conexao:
            linhas = conexao.execute(
                "SELECT * FROM medicoes ORDER BY id DESC LIMIT ?", (quantidade,)
            ).fetchall()
        return [DTO_Measurement(**dict(linha)) for linha in reversed(linhas)]

    @_traduzir
    def eventos(self, quantidade: int) -> list[DTO_Event]:
        """Consulta as intenções da mais recente para a mais antiga.

        Args:
            quantidade: Número solicitado de registros ou amostras.

        Returns:
            Eventos de auditoria em ordem decrescente de ID.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        with closing(self._conexao()) as conexao:
            linhas = conexao.execute(
                "SELECT * FROM eventos ORDER BY id DESC LIMIT ?", (quantidade,)
            ).fetchall()
        return [DTO_Event(**dict(linha)) for linha in linhas]

    @_traduzir
    def _buscar(self, coluna: str, valor: str) -> DTO_Event | None:
        """Projeta o primeiro evento correspondente ou retorna ausência.

        Args:
            coluna: Coluna de correlação, limitada às colunas conhecidas.
            valor: Valor procurado.

        Returns:
            Primeiro evento na ordenação consultada, ou None.

        Raises:
            ValueError: A coluna de correlação não pertence ao contrato interno.
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        if coluna not in ("intencao", "origem"):
            raise ValueError("Coluna de correlação inválida.")
        with closing(self._conexao()) as conexao:
            linha = conexao.execute(
                f"SELECT * FROM eventos WHERE {coluna} = ? ORDER BY id DESC LIMIT 1", (valor,)
            ).fetchone()
        return DTO_Event(**dict(linha)) if linha else None

    def evento(self, chave: str) -> DTO_Event | None:
        """Localiza uma tentativa via chave durável.

        Args:
            chave: UUID da intenção a localizar ou correlacionar.

        Returns:
            Evento associado ao UUID, ou indicação de que a chave é desconhecida.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        return self._buscar("intencao", chave)

    def ultimo_evento(self, origem: str) -> DTO_Event | None:
        """Obtém o feedback mais recente de um canal específico.

        Args:
            origem: Canal de operação usado pela IHM.

        Returns:
            Último evento associado ao canal, ou indicação de ausência.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        return self._buscar("origem", origem)

    @_traduzir
    def reservar(self, pedido: DTO_Intent) -> DTO_Event:
        """Conclui o commit da intenção antes de autorizar I/O de campo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Evento pendente cujo UUID já foi gravado.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        # A reserva deve sobreviver a uma queda entre a escrita e sua confirmação.
        dados = {
            "intencao": pedido.chave,
            "instante": self._instante_utc(datetime.now(timezone.utc)),
            "origem": pedido.origem,
            "alvo": pedido.alvo,
            "solicitado": pedido.valor,
            "confirmado": None,
            "resultado": "pendente",
            "descricao": "Solicitação registrada. Aguardando confirmação.",
        }
        with closing(self._conexao()) as conexao:
            try:
                conexao.execute("BEGIN IMMEDIATE")
                cursor = conexao.execute(
                    "INSERT INTO eventos (intencao, instante, origem, alvo, solicitado, confirmado, resultado, descricao) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    tuple(dados[nome] for nome in COLUNAS_EVENTO[1:]),
                )
                chave = cursor.lastrowid
                conexao.commit()
            except Exception:
                conexao.rollback()
                raise
        return DTO_Event(id=chave, **dados)

    @_traduzir
    def finalizar(self, evento: DTO_Event) -> DTO_Event:
        """Persiste o resultado da escrita em uma transação própria.

        Args:
            evento: Registro de auditoria com o resultado da atuação.

        Returns:
            Evento com o resultado durável da atuação.

        Raises:
            Exception_StorageFailure: O arquivo ou a transação não permitiu concluir a operação.
        """
        evento = replace(evento, instante=self._instante_utc(datetime.now(timezone.utc)))
        with closing(self._conexao()) as conexao:
            try:
                conexao.execute("BEGIN IMMEDIATE")
                cursor = conexao.execute(
                    "UPDATE eventos SET resultado = ?, confirmado = ?, descricao = ?, instante = ? WHERE id = ?",
                    (evento.resultado, evento.confirmado, evento.descricao, evento.instante, evento.id),
                )
                if cursor.rowcount != 1:
                    raise Exception_StorageFailure("Reserva da intenção não encontrada.")
                conexao.commit()
            except Exception:
                conexao.rollback()
                raise
        return evento

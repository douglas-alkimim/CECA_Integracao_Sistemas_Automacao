"""Atuação idempotente com confirmação passiva e registro da incerteza."""

from contextlib import AbstractContextManager
from dataclasses import replace

from Domains.Supervision.DTOs.DTO_Event import DTO_Event
from Domains.Supervision.DTOs.DTO_Intent import DTO_Intent
from Domains.Supervision.Tools.InterTool_Field import InterTool_Field
from Domains.Supervision.Tools.InterTool_History import InterTool_History
from Exceptions.Exception_FieldFailure import Exception_FieldFailure
from Exceptions.Exception_IntentConflict import Exception_IntentConflict
from Exceptions.Exception_StorageFailure import Exception_StorageFailure


class UseCase_CommandEquipment:
    """Coordena duas fronteiras transacionais independentes, SQLite e equipamento."""

    def __init__(self, campo: InterTool_Field, historico: InterTool_History,
                 guarda: AbstractContextManager) -> None:
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            campo: Interface de leitura e atuação do equipamento.
            historico: Interface de persistência e consulta da supervisão.
            guarda: Exclusão mútua compartilhada por aquisição e comando.
        """
        self._campo = campo
        self._historico = historico
        self._guarda = guarda

    def executar(self, pedido: DTO_Intent) -> DTO_Event:
        """Aplica no máximo uma escrita por chave durável.

        Args:
            pedido: Intenção normalizada e validada pelo canal.

        Returns:
            Evento com estado confirmado, recusado, indisponível ou incerto.

        Raises:
            Exception_IntentConflict: UUID repetido com outro conteúdo ou outra origem.
            Exception_StorageFailure: O backend não conseguiu reservar a intenção.
        """
        with self._guarda:
            existente = self._historico.evento(pedido.chave)
            if existente:
                if (existente.origem, existente.alvo, existente.solicitado) != (
                    pedido.origem, pedido.alvo, pedido.valor
                ):
                    raise Exception_IntentConflict("O pedido já identifica outra solicitação.")
                return existente
            tentativa = self._historico.reservar(pedido)
            resultado = self._atuar(pedido, tentativa)
            try:
                return self._historico.finalizar(resultado)
            except Exception_StorageFailure:
                return replace(
                    tentativa,
                    resultado="incerto",
                    descricao="A conclusão não pôde ser gravada. Consulte o andamento do pedido.",
                )

    def _atuar(self, pedido: DTO_Intent, tentativa: DTO_Event) -> DTO_Event:
        """Confronta o eco da escrita com o estado passivo efetivo.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.
            tentativa: Registro reservado antes da escrita de campo.

        Returns:
            Evento com o pedido e sua confirmação, recusa ou incerteza.
        """
        try:
            self._campo.escrever(pedido)
        except Exception_FieldFailure as erro:
            descricao = str(erro)
            if erro.resultado == "incerto":
                # Um estado seguro após perda do eco de um pulso não atribui sua autoria.
                try:
                    observado = self._campo.observar(pedido.alvo)
                    descricao += f" Estado passivo observado: {observado:g}."
                except Exception_FieldFailure:
                    descricao += " Reconciliação passiva indisponível."
            return replace(tentativa, resultado=erro.resultado, descricao=descricao)

        try:
            observado = self._campo.observar(pedido.alvo)
        except Exception_FieldFailure:
            return replace(tentativa, resultado="incerto", descricao="Escrita recebida. Falta confirmação passiva.")
        esperado = 0 if pedido.alvo == "rearme" else pedido.valor
        if observado != esperado:
            return replace(
                tentativa,
                resultado="incerto",
                descricao=f"Campo divergiu do pedido. Valor efetivo observado: {observado:g}.",
            )
        return replace(
            tentativa,
            resultado="confirmado",
            confirmado=observado,
            descricao="Escrita e estado efetivo confirmados no campo.",
        )

    def reconciliar(self, chave: str) -> DTO_Event | None:
        """Consulta o evento e observa o campo quando o pedido ainda está sem conclusão.

        Args:
            chave: UUID previamente emitido pela IHM.

        Returns:
            Evento com a situação durável e o valor observado quando disponível.
        """
        with self._guarda:
            evento = self._historico.evento(chave)
            if evento is None or evento.resultado not in ("pendente", "incerto"):
                return evento
            try:
                valor = self._campo.observar(evento.alvo)
            except Exception_FieldFailure:
                return replace(evento, descricao="Efeito sem confirmação. Reconciliação passiva indisponível.")
            return replace(
                evento,
                descricao=f"Efeito sem confirmação. Estado passivo observado agora: {valor:g}.",
            )

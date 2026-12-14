"""Tradução do contrato REST v2 da API para os dados de operação."""

import json
import math
from datetime import datetime
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from Exceptions.Exception_Unavailable import Exception_Unavailable, Exception_InvalidMeasurement
from Domains.Operation.DTOs.DTO_Measurement import DTO_Measurement
from Domains.Operation.DTOs.DTO_Result import DTO_Result
from Domains.Operation.Tools.InterTool_Portal import InterTool_Portal


class Tool_RestClient(InterTool_Portal):
    """Cliente sem estado de operador ou conexão persistente compartilhada."""

    class _SemRedirecionamento(HTTPRedirectHandler):
        """Impede que o transporte repita uma aquisição através de redirecionamento."""

        def redirect_request(self, req, fp, code, msg, headers, newurl):
            """Impede repetição automática da aquisição por redirecionamento.

            Args:
                req: Requisição HTTP original.
                fp: Resposta de redirecionamento fornecida pelo adaptador HTTP.
                code: Código de redirecionamento do servidor.
                msg: Mensagem de status do servidor HTTP.
                headers: Cabeçalhos que acompanham a resposta.
                newurl: Destino sugerido no redirecionamento.
            """
            return None

    def __init__(self, url: str):
        """Inicializa as dependências e os dados necessários à instância.

        Args:
            url: Origem HTTP do backend da supervisão.
        """
        self._url = url.rstrip("/")

    def _requisitar(self, caminho, dados=None, intencao=None):
        """Executa uma única chamada e traduz indisponibilidade do transporte.

        Args:
            caminho: Caminho ou recurso de destino da operação.
            dados: Dados JSON opcionais enviados ao backend.
            intencao: Identificação da intenção de comando.

        Returns:
            Par com status HTTP e o JSON recebido; respostas sem corpo contêm None.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """
        headers = {"Accept": "application/json", "Cache-Control": "no-store"}
        corpo = None
        if dados is not None:
            headers.update(
                {"Content-Type": "application/json", "X-Origem": "streamlit", "X-Intencao": intencao}
            )
            corpo = json.dumps(dados).encode()
        pedido = Request(self._url + caminho, data=corpo, headers=headers)
        try:
            try:
                resposta = build_opener(self._SemRedirecionamento).open(pedido, timeout=3)
            except HTTPError as erro:
                resposta = erro
            with resposta:
                bruto = resposta.read()
                return resposta.code, json.loads(bruto) if bruto else None
        except (OSError, URLError, HTTPException, ValueError, UnicodeError) as exc:
            raise Exception_Unavailable("Resposta da supervisão indisponível.") from exc

    @staticmethod
    def _medicao(linha):
        """Rejeita fotografia incompleta, relógio sem fuso e discreto inválido.

        Args:
            linha: Objeto JSON que representa uma aquisição operacional.

        Returns:
            Medição validada e convertida para os tipos da IHM.

        Raises:
            Exception_InvalidMeasurement: A resposta REST está ausente, incompleta ou fora do contrato.
        """
        try:
            instante = datetime.fromisoformat(linha["instante"])
            if instante.utcoffset() is None or linha["qualidade"] != "boa" or type(linha["id"]) is not int:
                raise ValueError
            analogicas = {}
            for chave, minimo, maximo in (
                ("nivel", 0, 100),
                ("vazao_entrada", 0, 25),
                ("vazao_saida", 0, 25),
                ("pressao_recalque", 0, 8),
                ("setpoint_nivel", 20, 90),
            ):
                valor = linha[chave]
                if (
                    type(valor) not in (int, float)
                    or not math.isfinite(valor)
                    or not minimo <= valor <= maximo
                ):
                    raise ValueError
                analogicas[chave] = valor
            discretas = {
                k: linha[k]
                for k in (
                    "bomba_1",
                    "bomba_2",
                    "valvula_saida",
                    "modo_automatico",
                    "trip_nivel",
                    "trip_pressao",
                )
            }
            if any(type(v) is not int or v not in (0, 1) for v in discretas.values()):
                raise ValueError
            return DTO_Measurement(linha["id"], instante, **analogicas, **discretas)
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise Exception_InvalidMeasurement("A supervisão devolveu uma medição inválida.") from exc

    def adquirir(self):
        """Obtém e valida uma única fotografia REST.

        Returns:
            Fotografia industrial válida da aquisição solicitada.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """
        status, linha = self._requisitar("/planta/medicoes/atual?origem=streamlit")
        if status != 200:
            raise Exception_Unavailable("Aquisição indisponível.")
        return self._medicao(linha)

    def historico(self):
        """Converte o histórico recebido em uma série cronológica local.

        Returns:
            Últimas medições ordenadas por aquisição, da mais antiga à recente.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """
        status, linhas = self._requisitar("/planta/medicoes/historico?quantidade=120")
        if status != 200 or not isinstance(linhas, list):
            raise Exception_Unavailable("Histórico indisponível.")
        return tuple(self._medicao(linha) for linha in linhas)

    @staticmethod
    def _resultado(pedido, status, valor):
        """Correlaciona o evento ao clique e diferencia recusa de perda de retorno.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.
            status: Código HTTP recebido pela IHM.
            valor: Corpo JSON do evento ou erro retornado pela API.

        Returns:
            DTO_Result correlacionado ao UUID, alvo e valor solicitados.
        """
        valor = valor if isinstance(valor, dict) else {}
        resultado = {409: "recusado", 422: "recusado", 503: "indisponivel"}.get(status, "incerto")
        descricao = str(valor.get("descricao", "Não foi possível confirmar esta intenção."))
        confirmado = None
        instante = ""
        if status in (200, 202) and (valor.get("intencao"), valor.get("alvo"), valor.get("solicitado")) == (
            pedido.intencao,
            pedido.alvo,
            pedido.valor,
        ):
            estado = valor.get("resultado")
            if estado in {"confirmado", "pendente", "incerto", "recusado", "indisponivel"}:
                resultado = estado
                confirmado = valor.get("confirmado")
                instante = str(valor.get("instante", ""))
                if resultado == "confirmado" and (
                    status == 202 or confirmado != (0 if pedido.alvo == "rearme" else pedido.valor)
                ):
                    resultado, confirmado, descricao = (
                        "incerto",
                        None,
                        "A leitura de retorno diverge do pedido.",
                    )
        return DTO_Result(
            pedido.intencao, pedido.alvo, pedido.valor, resultado, confirmado, descricao, instante
        )

    def enviar(self, pedido):
        """Envia uma ação sem repetição automática, inclusive após timeout.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            DTO_Result observado ou resultado incerto quando se perde a resposta.
        """
        if pedido.alvo == "modo_automatico":
            rota, corpo = "modo", {"automatico": bool(pedido.valor)}
        elif pedido.alvo == "setpoint_nivel":
            rota, corpo = "setpoint", {"valor": pedido.valor}
        elif pedido.alvo == "rearme":
            rota, corpo = "rearme", {}
        else:
            rota, corpo = "equipamento", {"equipamento": pedido.alvo, "ligar": bool(pedido.valor)}
        try:
            status, valor = self._requisitar("/planta/comandos/" + rota, corpo, pedido.intencao)
        except Exception_Unavailable:
            return DTO_Result(
                pedido.intencao,
                pedido.alvo,
                pedido.valor,
                "incerto",
                None,
                "Resposta perdida. Consulte o andamento.",
            )
        return self._resultado(pedido, status, valor)

    def consultar(self, pedido):
        """Recupera o resultado da chave exata sem emitir outro POST.

        Args:
            pedido: Intenção normalizada do operador, incluindo UUID, canal, alvo e valor.

        Returns:
            Estado auditado da intenção específica.

        Raises:
            Exception_Unavailable: A resposta REST está ausente, incompleta ou fora do contrato.
        """
        status, valor = self._requisitar("/planta/comandos/intencoes/" + pedido.intencao)
        if status != 200:
            raise Exception_Unavailable("Ainda não há um retorno consultável para este pedido.")
        return self._resultado(pedido, status, valor)

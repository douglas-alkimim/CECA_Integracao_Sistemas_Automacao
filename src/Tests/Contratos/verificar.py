# /// script
# requires-python = ">=3.11"
# dependencies = ["openapi-spec-validator==0.7.2", "jsonschema>=4.18,<5", "referencing>=0.30,<1"]
# ///
"""Executa os oráculos de interface de W001 com `uv run src/Tests/Contratos/verificar.py`."""

import json
import struct
import unittest
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from urllib.parse import parse_qs, urlencode
from uuid import UUID

from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012


PASTA = Path(__file__).resolve().parent
APPS = PASTA.parents[1] / "Apps"
URI = "urn:tq100:openapi"


def ler(caminho):
    """Lê um contrato ou vetor JSON em UTF-8.

    Args:
        caminho: Caminho do artefato versionado.

    Returns:
        Conteúdo JSON decodificado.
    """
    return json.loads(caminho.read_text(encoding="utf-8"))


API = ler(APPS / "Backend/Contracts/openapi.json")
RECURSOS = Registry().with_resource(URI, Resource(API, DRAFT202012))
CATALOGO = ler(APPS / "Backend/Contracts/catalogo.json")
MAPA = ler(APPS / "ServidorModbus/Contracts/Modbus/map.v2.json")
REST = ler(PASTA / "rest.json")
CAMPO = ler(PASTA / "campo.json")
TELAS = ler(PASTA / "Telas/amostras.json")


def esquema(*partes):
    """Resolve um esquema sem rede, inclusive referências internas do OpenAPI.

    Args:
        *partes: Chaves que formam um ponteiro JSON para o esquema.

    Returns:
        Validador JSON Schema 2020-12 com verificação de formatos.
    """
    ponteiro = "/".join(p.replace("~", "~0").replace("/", "~1") for p in partes)
    return Draft202012Validator(
        {"$ref": f"{URI}#/{ponteiro}"}, registry=RECURSOS, format_checker=FormatChecker()
    )


class Contratos(unittest.TestCase):
    """Confronta o contrato público com exemplos e resultados obtidos independentemente."""

    def test_openapi_e_exemplos(self):
        """Verifica OpenAPI 3.1 e valida os corpos de todas as respostas e requisições."""
        self.assertTrue(API["openapi"].startswith("3.1."))
        validate(API)
        for caminho, metodos in API["paths"].items():
            for metodo, operacao in metodos.items():
                base = ("paths", caminho, metodo)
                for codigo, resposta in operacao["responses"].items():
                    with self.subTest(caminho=caminho, codigo=codigo):
                        if codigo == "204":
                            self.assertNotIn("content", resposta)
                            continue
                        conteudo = resposta["content"]["application/json"]
                        esquema(*base, "responses", codigo, "content", "application/json", "schema").validate(conteudo["example"])
                for mime, corpo in operacao.get("requestBody", {}).get("content", {}).items():
                    with self.subTest(caminho=caminho, mime=mime):
                        esquema(*base, "requestBody", "content", mime, "schema").validate(corpo["example"])

    def test_aquisicao_e_catalogo(self):
        """Confronta a resposta de aquisição, o catálogo público e os valores do fio."""
        caminho = "/planta/medicoes/atual"
        conteudo = API["paths"][caminho]["get"]["responses"]["200"]["content"]["application/json"]
        self.assertEqual(conteudo["example"], REST["aquisicao"])
        publicado = API["paths"]["/planta/variaveis"]["get"]["responses"]["200"]
        self.assertEqual(publicado["content"]["application/json"]["example"], CATALOGO)
        self.assertEqual({chave: REST["aquisicao"][chave] for chave in CAMPO["esperado"]}, CAMPO["esperado"])
        esquema("components", "schemas", "Catalogo").validate(CATALOGO)
        medicao = esquema("components", "schemas", "Medicao")
        amostras = [REST["aquisicao"], *TELAS["amostras"], *(a["medicao"] for a in TELAS["alarmes"])]
        for amostra in amostras:
            medicao.validate(amostra)
            # Os registros do ensaio são de dezembro de 2026 em São Paulo (UTC−03).
            instante_local = datetime.fromisoformat(amostra["instante"]).astimezone(timezone(-timedelta(hours=3)))
            self.assertEqual(instante_local.date().isoformat(), amostra["data"])
            self.assertEqual(instante_local.time(), datetime.fromisoformat(amostra["data"] + "T" + amostra["hora"]).time())
        self.assertFalse(medicao.is_valid({**REST["aquisicao"], "bomba_1": 2}))
        self.assertFalse(medicao.is_valid({**REST["aquisicao"], "hora_simulada": "06:05"}))

    def test_comandos(self):
        """Verifica alvo, valor e canal de confirmação em cada exemplo de atuação."""
        formulario = REST["formulario_candidato"]
        self.assertEqual(parse_qs(urlencode(formulario)), {"intencao": [formulario["intencao"]]})
        identificador, alvo_formulario, valor_formulario = formulario["intencao"].split("|")
        UUID(identificador)
        corpos = REST["comandos"]
        acoes = {
            "modo": ("modo_automatico", int(corpos["modo"]["automatico"])),
            "equipamento": (corpos["equipamento"]["equipamento"], int(corpos["equipamento"]["ligar"])),
            "setpoint": ("setpoint_nivel", corpos["setpoint"]["valor"]),
            "rearme": ("rearme", 1),
            "scadabr": (alvo_formulario, float(valor_formulario)),
        }
        for acao, (alvo, solicitado) in acoes.items():
            with self.subTest(acao=acao):
                op = API["paths"][f"/planta/comandos/{acao}"]["post"]
                mime = "application/x-www-form-urlencoded" if acao == "scadabr" else "application/json"
                corpo = op["requestBody"]["content"][mime]["example"]
                self.assertEqual(corpo, formulario if acao == "scadabr" else corpos[acao])
                self.assertTrue({"200", "202", "409", "422", "503"} <= op["responses"].keys())
                for codigo in ("200", "202"):
                    retorno = op["responses"][codigo]["content"]["application/json"]["example"]
                    self.assertEqual(retorno["alvo"], alvo)
                    self.assertEqual(retorno["solicitado"], solicitado)
                    if acao == "scadabr":
                        self.assertEqual(retorno["origem"], "scadabr")
                        self.assertEqual(retorno["intencao"], identificador)
                    else:
                        self.assertIn(retorno["origem"], ("streamlit", "operador"))
                    if codigo == "200":
                        self.assertEqual(retorno["resultado"], "confirmado")
                        self.assertEqual(retorno["confirmado"], 0 if alvo == "rearme" else solicitado)
                    else:
                        self.assertIn(retorno["resultado"], ("incerto", "pendente"))
                        self.assertIsNone(retorno["confirmado"])
                for caso in REST["erros"]:
                    if "codigo" in caso:
                        falha = op["responses"][str(caso["http"])]["content"]["application/json"]["example"]
                        self.assertEqual(falha["codigo"], caso["codigo"])
        invalido = next(c["exemplo"] for c in REST["erros"] if c["http"] == 422)
        self.assertFalse(esquema("components", "schemas", "Setpoint").is_valid(invalido))
        for evento in REST["eventos"]:
            esquema("components", "schemas", "Evento").validate(evento)

    def test_adu_modbus(self):
        """Decodifica o ADU publicado e constrói um ADU a partir de valores de engenharia."""
        requisicao = bytes.fromhex(CAMPO["modbus_tcp_request_hex"])
        resposta = bytes.fromhex(CAMPO["modbus_tcp_response_hex"])
        transacao, protocolo, comprimento, unidade, funcao, inicio, quantidade = struct.unpack(">HHHBBHH", requisicao)
        self.assertEqual((protocolo, comprimento, unidade), (0, 6, MAPA["unit_id"]))
        self.assertEqual((funcao, inicio, quantidade), tuple(MAPA["aquisicao"][k] for k in ("funcao", "endereco", "quantidade")))
        self.assertEqual((funcao, inicio, quantidade), (4, 0, 10))
        self.assertEqual(struct.unpack_from(">HHHBBB", resposta), (transacao, 0, 3 + 2*quantidade, unidade, funcao, 2*quantidade))
        brutos = resposta[9:]
        self.assertEqual(list(struct.unpack(f">{quantidade}H", brutos)), CAMPO["registradores"])
        esperado = CAMPO["esperado"]
        decodificado = {}
        reconstruido = bytearray()
        for campo in MAPA["campos_input"]:
            nome = campo["nome"]
            offset = 2 * campo["endereco"]
            self.assertEqual(offset, len(reconstruido), nome)
            if campo["tipo"] == "float32":
                decodificado[nome] = struct.unpack_from(">f", brutos, offset)[0]
                valor = struct.pack(">f", esperado[nome])
            elif campo["tipo"] == "uint16":
                decodificado[nome] = struct.unpack_from(">H", brutos, offset)[0] / campo["divisor"]
                valor = struct.pack(">H", int(esperado[nome] * campo["divisor"]))
            else:
                self.assertEqual(campo["tipo"], "bits")
                mascara = struct.unpack_from(">H", brutos, offset)[0]
                self.assertEqual(mascara >> len(campo["bits"]), 0)
                for bit, chave in enumerate(campo["bits"]):
                    decodificado[chave] = (mascara >> bit) & 1
                valor = struct.pack(">H", sum(esperado[chave] << bit for bit, chave in enumerate(campo["bits"])))
            self.assertEqual(len(valor), campo["palavras"] * 2)
            reconstruido.extend(valor)
        self.assertEqual(decodificado, esperado)
        self.assertEqual(set(esperado), set(CATALOGO) | {"trip_nivel", "trip_pressao"})
        pdu = bytes([funcao, len(reconstruido)]) + reconstruido
        self.assertEqual(struct.pack(">HHHB", transacao, 0, len(pdu) + 1, unidade) + pdu, resposta)

    def test_leituras_passivas_e_excecoes(self):
        """Verifica os subintervalos válidos e os códigos de exceção das sondas fornecidas."""
        vetor = CAMPO["registradores"]
        for consulta in CAMPO["consultas"]:
            funcao, endereco, argumento = struct.unpack(">BHH", bytes.fromhex(consulta["pdu"]))
            if funcao == 4 and 0 < argumento <= len(vetor) - endereco:
                self.assertNotEqual((endereco, argumento), (0, len(vetor)))
                pdu = struct.pack(f">BB{argumento}H", 4, 2*argumento, *vetor[endereco:endereco+argumento])
            elif funcao == 6:
                reg = MAPA["holding_registers"][str(endereco)]
                self.assertFalse(reg["min"] <= argumento <= reg["max"])
                pdu = bytes([0x86, 3])
            else:
                if funcao == 5:
                    self.assertNotIn(str(endereco), MAPA["coils"])
                else:
                    self.assertEqual(funcao, 4)
                    self.assertGreater(endereco + argumento, len(vetor))
                pdu = bytes([funcao | 0x80, 2])
            self.assertEqual(pdu, bytes.fromhex(consulta["resposta"]))
            self.assertEqual(consulta["aquisicoes"], 0)

    def test_degrau(self):
        """Calcula independentemente os níveis a partir do balanço de massa amostrado."""
        teste = ler(PASTA / "degrau.json")
        self.assertEqual(teste["ruido"], 0)
        ganho = Fraction(100, teste["volume_m3"]) * Fraction(teste["periodo_h"])
        self.assertEqual(ganho, Fraction(teste["ganho"]))
        self.assertEqual(ganho, Fraction(5, 12))
        for caso in teste["casos"]:
            nivel = Fraction(caso["inicial"])
            for vazao, previsto in zip(caso["vazao_liquida"], caso["esperado"], strict=True):
                nivel = min(100, max(0, nivel + ganho * vazao))
                self.assertAlmostEqual(float(nivel), previsto, delta=teste["tolerancia_ponto_percentual"])

    def test_matriz_e_alarmes(self):
        """Confere as 36 representações das IHMs e os limiares dos cenários de alarme."""
        criterios = ler(PASTA / "Telas/matriz.json")["criterios"]
        self.assertEqual(len(criterios), 9)
        self.assertEqual({linha["chave"] for linha in criterios}, set(CATALOGO))
        identificadores = []
        for linha in criterios:
            variavel = CATALOGO[linha["chave"]]
            self.assertEqual((linha["tag"], linha["unidade"]), (variavel["tag"], variavel["unidade"]))
            if variavel["tipo"] == "discreta":
                self.assertEqual(linha["historico"], "degraus 0/1")
                self.assertIn("0 =", linha["escala"])
                self.assertIn("1 =", linha["escala"])
            else:
                self.assertEqual(linha["escala"], f"{variavel['min']}–{variavel['max']}")
            self.assertEqual(set(linha["verificacoes"]), {"Streamlit", "ScadaBR"})
            for painel in linha["verificacoes"].values():
                self.assertEqual(set(painel), {"atual", "historico"})
                identificadores.extend(painel.values())
        self.assertEqual(len(set(identificadores)), 36)
        for alarme in TELAS["alarmes"]:
            m = alarme["medicao"]
            limites = {
                "nivel_muito_alto": m["nivel"] >= 90,
                "nivel_baixo": m["nivel"] < 20,
                "pressao_alta": m["pressao_recalque"] > 4.5,
                "protecao_nivel": m["trip_nivel"] == 1,
                "protecao_pressao": m["trip_pressao"] == 1,
                "desvio_nivel": abs(m["nivel"] - m["setpoint_nivel"]) > 20,
            }
            self.assertEqual({nome for nome, ativo in limites.items() if ativo}, set(alarme["condicoes_ativas"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)

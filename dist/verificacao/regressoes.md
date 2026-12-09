# Regressões após a limpeza

Em 09/12/2026, as suítes abaixo foram executadas sobre a árvore limpa. Todas passaram.

| Suíte | Comando | Resultado |
|---|---|---|
| Contratos | `uv run --python 3.12.11 --with-requirements Apps/Backend/requirements.txt --with jsonschema --with openapi-spec-validator python -B Tests/Contratos/verificar.py` | 7 testes, OK. |
| Servidor Modbus | `python -B Tests/ServidorModbus/verificar.py` | 6 testes, OK. |
| Backend | `uv run --python 3.12.11 --with-requirements Apps/Backend/requirements.txt python -B Tests/Backend/verificar.py` | 7 testes, OK; banco novo em ID 1, esquema v2, rollback e recusa de base incompatível. |
| Streamlit | `uv run --python 3.12.11 --with-requirements Apps/IhmStreamlit/requirements.txt python -B Tests/IhmStreamlit/testes.py` | 6 testes, OK. |
| Arquitetura | `uv run --python 3.12.11 --with-requirements Apps/Backend/requirements.txt python -B Tests/Integracao/arquitetura.py` | 8 testes, OK; inclui Java, JavaScript e ciclo de vida. |
| ScadaBR | sequência de `Tests/IhmScadaBR/README.md` em duas instâncias | 18 representações por instância, comandos, alarmes e reenvio verificados. |
| Integração | `python -B Tests/Integracao/dados.py isolamento` e `dados` | Redes, volumes, persistência, reinício e equipamento alternativo aprovados. |
| Restauração | `python -B Tests/Entrega/restauracao.py` em três fases | 23 medições e 4 eventos preservados; 33 aquisições após reinício. |
| Editorial | `python -B Tests/Entrega/editorial.py` | 0 divergências; 64 pastas, 241 filhos, 38 módulos e 215 definições. |
| Distribuição | `python -B Infrastructure/empacotar.py --verificar` | 242 arquivos verificados. |

A varredura de resíduos antigos não encontrou os diretórios de base, fixtures, acervo histórico, caminhos de compatibilidade, banco anterior ou fontes Modbus antigas na árvore distribuída. O guia extraído mantém 9 páginas e não contém a frase antiga.

Por decisão de Douglas, o ensaio narrado não foi concluído nesta revisão. Os artefatos foram removidos; nenhum áudio, vídeo, cartão ou captura de apresentação permanece.

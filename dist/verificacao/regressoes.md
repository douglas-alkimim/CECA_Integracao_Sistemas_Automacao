# Regressão depois da revisão das docstrings

Na revisão que gerou o ZIP, as cinco suítes abaixo concluíram com **33 testes aprovados** em 07/12/2026. As suítes de campo, API e Streamlit usaram conexões locais aos processos de teste. A execução do auditor de arquitetura incluiu Node.js e JDK.

| Comando a partir da raiz de Douglas | Testes | Tempo da suíte |
|---|---:|---:|
| `uv run Tests/Contratos/verificar.py` | 7 | 0,391 s |
| `python -B Tests/ServidorModbus/verificar.py` | 6 | 0,525 s |
| `python -B Tests/Backend/verificar.py` com as dependências do backend | 6 | 30,566 s |
| `python -B Tests/IhmStreamlit/testes.py` | 6 | 1,148 s |
| `python -B Tests/Integracao/arquitetura.py` com as dependências do backend | 8 | 4,848 s |

Além dessas suítes, `python -B Tests/Contratos/Legado/verificar.py` recuperou 17 arquivos históricos, validou o checksum e a integridade do SQLite e conferiu todas as células das 25 medições originais.

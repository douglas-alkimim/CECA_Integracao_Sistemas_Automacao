# Ensaios do TQ-100

Cada bancada usa as interfaces públicas e prepara seus próprios arquivos. Use o interpretador com as dependências indicadas no README de cada ensaio.

| Diretório | O que verifica |
|---|---|
| `Contratos/` | Exemplos no fio e em HTTP, degrau hidráulico e projeções das IHMs. |
| `ServidorModbus/` | Modelo, intertravamentos, concorrência e cliente Modbus independente. |
| `Backend/` | Isolamento do backend, criação do esquema, aquisição, auditoria, falhas e repetição de intenções. |
| `IhmStreamlit/` | Agenda por sessão, qualidade, gráficos e comandos contra o substituto REST. |
| `IhmScadaBR/` | Importação, confirmação nativa e leitura da configuração restaurada. |
| `Integracao/` | Rede, persistência, cadência, arquitetura Vulcan e tarefas de operador com as aplicações integradas. |
| `Entrega/` | Auditoria editorial da árvore de produto e dos fontes que serão distribuídos. |

## Ambiente de ensaio

Em um ambiente Python 3.12 da bancada instale as dependências da API, da estação Streamlit e os validadores. As imagens de produção mantêm ambientes independentes. Para uma única venv de testes, instale as listas separadamente devido às versões fixadas de tzdata.

```powershell
python -m pip install -r src/Apps/Backend/requirements.txt
python -m pip install -r src/Apps/IhmStreamlit/requirements.txt openapi-spec-validator playwright
python -B src/Tests/Contratos/verificar.py
python -B src/Tests/ServidorModbus/verificar.py
python -B src/Tests/Backend/verificar.py
python -B src/Tests/IhmStreamlit/testes.py
python -B src/Tests/IhmScadaBR/verificar.py
python -B src/Tests/Integracao/arquitetura.py
python -B src/Tests/Entrega/editorial.py
```

Os ensaios de navegador requerem Chromium e os ensaios JS usam Node com `playwright`. Os READMEs individuais detalham os comandos e portas.

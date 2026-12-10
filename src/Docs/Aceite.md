# Aceite do TQ-100

**Data:** 2026-12-09

**Escopo:** árvore `src/`, quatro aplicações, contratos, testes, Docker,
documentação mínima e distribuição.

Este documento substitui os relatórios fragmentados da revisão. As evidências
brutas usadas durante a revisão ficam em `dist/verificacao/aceite/`, fora do Git
e do ZIP; elas não são necessárias para executar a solução.

## Conjunto documental

A documentação autoral versionada é exatamente:

| Documento | Conteúdo |
|---|---|
| `README.md` | Entrada, início rápido e inventário da raiz. |
| `src/Docs/README.md` | Índice deste conjunto. |
| `src/Docs/Arquitetura.md` | Guia Vulcan 1.0 e arquitetura concreta do TQ-100. |
| `src/Docs/Operacao.md` | Tarefas, IHMs, alarmes, limites, ACK, comandos e roteiro. |
| `src/Docs/Aceite.md` | Este relatório. |
| `src/Docs/PERFIL_TRANSLATION.md` | Perfil local e exceção `src/Apps`. |
| `src/Docs/adr/0001-src-layout.md` | ADR da exceção de layout. |

`src/Docs/trabalho.pdf` permanece como enunciado externo. Guias duplicados,
relatórios fragmentados, capturas, JSON e logs brutos não estão no índice.

## Matriz de verificação

| Área | Comando | Resultado esperado |
|---|---|---|
| Contratos | `uv run src/Tests/Contratos/verificar.py` | ADU, OpenAPI, catálogo, degrau e 36 representações. |
| Servidor | `uv run --with pymodbus==3.8.6 python -B src/Tests/ServidorModbus/verificar.py` | Modelo, automação, autonomia, FC01–FC06 e rearme. |
| Backend | `uv run --with-requirements src/Apps/Backend/requirements.txt python -B src/Tests/Backend/verificar.py` | `sqlite3`, rollback, recusa de base, concorrência, comandos e reinício. |
| Streamlit | `uv run --with-requirements src/Apps/IhmStreamlit/requirements.txt python -B src/Tests/IhmStreamlit/testes.py` | Agenda, uma chamada por sessão, alarmes e comandos. |
| Streamlit/browser | `uv run --with playwright --with-requirements src/Apps/IhmStreamlit/requirements.txt python -B src/Tests/IhmStreamlit/navegador.py --chromium CAMINHO` | 18 gráficos, limites, alarmes e ACK. |
| ScadaBR | `node src/Tests/IhmScadaBR/navegador.cjs` após o Compose de ensaio | Instalação, reimportação, 18 gráficos, alarmes e comandos. |
| Integração | `uv run --with-requirements src/Apps/Backend/requirements.txt python -B src/Tests/Integracao/arquitetura.py` | Fronteiras, compositions, ausência de Java/JSP autoral e SQLAlchemy. |
| Editorial | `python -B src/Tests/Entrega/editorial.py` | READMEs, inventário e docstrings sem divergências. |
| Docker | `docker compose -f src/Docker/compose.yaml config` e `./src/Scripts/start.ps1 up` | Quatro serviços e importador saudáveis. |

## Resultados observados

- O backend inicia por `Boundaries/Http/app.py`, responde `/saude` e persiste no
  esquema v2 com `sqlite3`, sem SQLAlchemy, ORM ou Alembic. O banco final tem
  `user_version=2` e apenas `medicoes`, `eventos` e `sqlite_sequence`.
- O servidor `pymodbus` mantém a fotografia estável entre leituras próximas e a
  altera após `TQ_SIM_INTERVAL`, sem leitura externa. FC01–FC04 são passivos e a
  imagem usa `BinaryPayloadBuilder` para as quatro grandezas IEEE 754.
- O cliente do backend funciona contra o simulador e contra um servidor de
  ensaio `pymodbus` alternativo.
- O ScadaBR é runtime Java de terceiro; não há `.java`, `.jsp`, `tq100.jsp` ou
  `javac` autoral. A configuração-fonte é `Config/projeto.json` e o painel
  consome REST.
- O painel ScadaBR e o Streamlit usam linguagem de operador, não exibem UUID,
  ID de amostra, `alvo`, `origem` ou `intencao`, mostram valor/limite/ação nos
  alarmes e removem o alarme reconhecido da lista.
- A ocorrência reconhecida fica suprimida até normalizar; uma nova incidência
  depois da normalização volta como pendente.
- O build Docker e o `start.ps1` sobem campo, backend, Streamlit, ScadaBR e
  importador. A stack principal usa 18000/18501/18080; a bancada ScadaBR usa
  19200/19201/19202.
- `dist` e `.operacao` são saídas locais; não entram no Git. O pacote opcional é
  gerado por `python src/Scripts/package.py`.

### Resultados finais da revisão

| Verificação | Resultado observado |
|---|---|
| Stack principal | `campo`, `backend`, `streamlit` e `scadabr` saudáveis em 18000/18501/18080; `/saude` com `{"estado":"pronto"}`. |
| Streamlit/browser | 18 gráficos, 37 chamadas, alarme pendente, ACK e reincidência; nenhum termo técnico proibido. |
| ScadaBR/browser | 18 representações, comandos, recusa, perda de resposta, ACK e reimportação em instância restaurada. |
| Restauração | Instalação nova em 18100/18511/18081; 39 medições e 2 eventos preservados após reinício do backend, com comandos confirmados de `streamlit` e `scadabr`. |
| ZIP | 172 arquivos; `python src/Scripts/package.py --verificar` aprovado. O ZIP extraído em pasta nova subiu os quatro serviços e respondeu `/saude`, Streamlit e ScadaBR. |

O recibo SHA-256 do ZIP fica em `dist/Integracao_Douglas.zip.sha256`, fora do
índice versionado.

## Aderência Vulcan por aplicação

| Aplicação | Boundary | Domínio e composição | Evidência |
|---|---|---|---|
| ServidorModbus | `Boundaries/ModbusTcp/server.py` com `pymodbus` | `LevelPlant`, `Entity_Tank`, `InterTool_*`, `Composition_Plant` | Teste de autonomia, FC01–FC06 e concorrência da composition. |
| Backend | `Boundaries/Http/app.py` com FastAPI | `Supervision`, `UseCase_*`, `Tool_PymodbusClient`, `Tool_SqliteHistory`, `Composition_Supervision` | Testes de esquema, concorrência, comandos, falhas e reinício. |
| StreamlitHmi | `Boundaries/Browser/painel.py` | `Operation`, `UseCase_OperateSupervision`, `Tool_RestClient`, `Composition_Operation` | Testes de sessão, alarmes e navegador. |
| ScadaBrHmi | Runtime Java de terceiro e painel JavaScript | `Operation`, configuração nativa e `Composition_Operation` | Instalação, reimportação e ensaio Chromium. |

A árvore adota `src/Apps` por decisão registrada no perfil e no ADR. Os nomes de
aplicação, domínio, caso de uso, DTO, entidade, ferramenta, composição e exceção
seguem os prefixos Vulcan; as tags do processo permanecem como identificadores
do TQ-100.

## Alarmes e linguagem de operador

As duas IHMs apresentam prioridade P1/P2, tag, condição, valor atual, limite com
unidade, horário e ação recomendada. Os limites visíveis são: nível ≥ 90 % e
< 20 %; pressão > 4,5 bar; rearme > 5 bar; desvio > 20 p.p.; proteção de nível
≥ 95 % com liberação < 85 %; setpoint de 20 % a 90 %.

O reconhecimento é local, remove o alarme da lista e não envia comando ao campo.
O rearme é um comando separado. O ensaio de navegador confirma o estado normal,
o alarme pendente, o ACK, a supressão e a reincidência após normalizar.

## Exportação nativa e SHA-256

A configuração-fonte do ScadaBR é `src/Apps/IhmScadaBR/Config/projeto.json`.
A exportação de runtime usada na revisão está em
`.operacao/exportacoes/scadabr.json` e não é versionada.

| Arquivo | SHA-256 |
|---|---|
| `src/Apps/IhmScadaBR/Config/projeto.json` | `e8bee2caf7367a6233a5f654790c4c748a3b77b300e4925a8065dcec079302ba` |
| `.operacao/exportacoes/scadabr.json` | `60cf9082e1f8e3729ce9c2464dcd73cd10c12a1272af4ec0582de6336726d395` |

O ensaio de restauração deriva a expectativa da configuração-fonte,
parametrizada com a URL pública e o período, e compara a reexportação da
instância restaurada. Não há fixture duplicada de exportação no índice.

## Restauração

1. Extraia o ZIP em uma pasta nova.
2. Execute `./src/Scripts/start.ps1 up` (ou `start.sh up`) com portas livres.
3. Confirme `/saude`, a página Streamlit e `/ScadaBR/`.
4. Para outra bancada, use outro `COMPOSE_PROJECT_NAME`, `TQ_HTTP_PORT`,
   `TQ_STREAMLIT_PORT` e `TQ_SCADA_PORT`.
5. Preserve a exportação nativa em `.operacao/exportacoes/scadabr.json`; a
   configuração-fonte é `src/Apps/IhmScadaBR/Config/projeto.json`.

## Limitações

O ensaio é de bancada acadêmica, não de carga industrial. O funcionamento
interno do runtime ScadaBR, a autenticação em redes públicas e módulos futuros
introduzidos por reflexão ficam fora do escopo. Os resultados brutos podem ser
regenerados pelos comandos acima.

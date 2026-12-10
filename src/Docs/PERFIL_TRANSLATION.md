# Perfil de tradução do TQ-100

**Projeto:** Supervisão de nível do tanque TQ-100  
**Perfil:** Vulcan Architecture 1.0 com layout `src/`  
**Linguagem:** Python 3.12  
**Autoridade:** Douglas, com registro no ADR [0001-src-layout](adr/0001-src-layout.md)

## 1. Papel deste perfil

O [guia Vulcan 1.0](Arquitetura.md) define a árvore canônica com `Apps/` na raiz. Este projeto adota `src/` por decisão explícita de Douglas. O perfil declara o mapeamento sem alterar as fronteiras arquiteturais: aplicações, domínios, casos de uso, DTOs, entidades, ferramentas, compositions, boundaries e Contracts continuam com as mesmas responsabilidades e regras de dependência.

Este documento é a referência local para nomes, layout, stack e exceções. O ADR registra por que a exceção existe; o guia continua sendo a fonte das regras gerais da Vulcan.

## 2. Mapa de layout

| Caminho canônico | Caminho adotado | Observação |
|---|---|---|
| `Apps/` | `src/Apps/` | Exceção registrada neste perfil e no ADR. |
| `docs/` | `src/Docs/` | Documentação autoral, ADRs e perfil. |
| `Tests/` | `src/Tests/` | Testes, fixtures e evidências de ensaio. |
| `Infrastructure/` | `src/Docker/` + `src/Scripts/` | Implantação e operação local. |
| `Config/` | `src/Apps/<App>/Config/` | Configuração pertence à aplicação que a consome. |
| `dist/` | `dist/` na raiz | Saída gerada de entrega; não é fonte nem runtime. |

A árvore de produto final é:

```text
src/
  Apps/
  Docs/
  Tests/
  Scripts/
  Docker/
README.md
dist/            # gerado, ignorado e não versionado
```

`dist/` pode ser recriado; não é importado por nenhuma aplicação em execução.

## 3. Aplicações e domínios

| Aplicação | Domínio principal | Responsabilidade |
|---|---|---|
| `ModbusServer` | `LevelPlant` | Física do tanque, mapa Modbus v2, simulação autônoma e comandos do campo. |
| `Backend` | `Supervision` | Contrato REST, intenções, persistência SQLite e worker serial. |
| `StreamlitHmi` | `Operation` | IHM Streamlit, aquisição por sessão, alarmes e comandos. |
| `ScadaBrHmi` | `Operation` | Configuração nativa do ScadaBR e painel JavaScript consumindo REST. |

Os nomes de aplicação, domínio, pasta, arquivo, classe, DTO, ferramenta, composition e exception são em inglês. Nomes de processo e de campo permanecem como identificadores do TQ-100: `TQ-100`, `LT-101`, `PT-101`, `LIC-101.SP`, `P-101`, `P-102`, `XV-102`, `HS-100`, `FT-101`, `FT-102`.

## 4. Prefixos obrigatórios

| Categoria | Prefixo | Exemplo |
|---|---|---|
| Caso de uso | `UseCase_` | `UseCase_OperateField.py` |
| DTO | `DTO_` | `DTO_Measurement.py` |
| Entidade | `Entity_` | `Entity_Tank.py` |
| Interface de ferramenta | `InterTool_` | `InterTool_FieldImage.py` |
| Ferramenta concreta | `Tool_` | `Tool_AtomicImage.py` |
| Composition | `Composition_` | `Composition_Plant.py` |
| Exception | `Exception_` | `Exception_RejectedRequest.py` |

Regras adicionais:

- Um componente principal por arquivo, com nome de arquivo igual ao nome da classe.
- Ferramentas concretas implementam explicitamente uma interface `InterTool_*`.
- Não há funções de módulo em arquivos `Tool_*`; rotinas auxiliares são métodos privados ou pertencem a uma unidade própria.
- DTOs não contêm regra de negócio; entidades e value objects concentram invariantes.
- Casos de uso não iteram coleções; transformação de coleções pertence às ferramentas.
- Compositions montam o grafo uma vez por classe e processo/contexto; a boundary obtém a composition sem argumentos.

## 5. Dependências e fronteiras

- A boundary é a única entrada da aplicação. Nenhuma aplicação tem `main.py`, `app.py`, `excecoes.py`, `falhas.py`, `Dockerfile` ou `.dockerignore` soltos.
- A boundary traduz transporte para DTO e chama o caso de uso público; não contém física, persistência ou regra de alarme.
- Contracts pertencem à aplicação que os publica. O servidor é dono do mapa Modbus; o backend é dono do contrato REST.
- Tipo de domínio, biblioteca de driver e conexão pertencem à aplicação que os cria.
- A comunicação entre aplicações usa casos públicos, DTOs neutros e interfaces compartilhadas quando existirem.
- O backend conhece apenas host/porta Modbus, Unit ID 1 e o mapa publicado; não depende de classes internas do simulador.
- O ScadaBR é runtime Java de terceiro. Não há Java/JSP autoral; configuração, importação e painel são Python/JavaScript.

## 6. Stack e decisões técnicas

- Python 3.12 para todo código autoral.
- `sqlite3` da biblioteca padrão no backend, com uma conexão/transação por operação, `PRAGMA user_version=2`, `quick_check`, `BEGIN IMMEDIATE` e rollback. SQLAlchemy, Alembic, greenlet e ORM não fazem parte da solução.
- `pymodbus` no servidor Modbus e no cliente do backend. Nenhum dos dois monta MBAP/PDU manualmente com `struct`/`socket`.
- O servidor evolui a planta em laço próprio, orientado por `TQ_SIM_INTERVAL` (padrão 1 s real por passo de 5 min simulados). FC01/FC02/FC03/FC04 são passivos: apenas devolvem a fotografia corrente e não chamam `Entity_Tank.advance()`.
- O backend funciona igual contra o simulador e contra um dispositivo Modbus TCP padrão; a substituição é validada por teste.
- FastAPI expõe o contrato REST v2; o worker serializa leitura e gravação.
- Streamlit mantém uma aquisição por sessão e uma única chamada REST pendente.
- ScadaBR usa o HTTP Retriever/Sender e configuração nativa; o Derby e os eventos ficam no runtime privado do produto.

## 7. IHMs: linguagem, alarmes e limites

- A tela fala a língua do operador. Não exibe UUID, ID de amostra, `alvo`, `origem`, `intencao`, nome de campo ou mensagem técnica.
- Ações e retornos usam rótulos como “Bomba P-101”, “Pedido em andamento”, “Consultar andamento” e “Última atualização”.
- Cada alarme visível apresenta prioridade P1/P2, equipamento/tag, condição, valor atual, limite explícito, horário de entrada e ação recomendada.
- A matriz de limites fica visível junto aos indicadores ou em painel próprio: nível ≥ 90% e < 20%; pressão > 4,5 bar; rearme > 5 bar; desvio > 20 p.p.; proteção de nível ≥ 95% e liberação < 85%; SP e faixa de operação conforme o catálogo.
- ACK remove o alarme da lista. A ocorrência reconhecida permanece suprimida internamente enquanto a condição estiver ativa; após normalizar, uma nova ativação cria um novo alarme pendente.
- O reconhecimento é local e não envia comando ao campo.
- Streamlit e ScadaBR compartilham a mesma terminologia e a mesma matriz de limites; layout pode variar, sentido não.

## 8. Documentação mínima

O conjunto documental versionado é exatamente:

| Documento | Conteúdo |
|---|---|
| `README.md` | Entrada, início rápido, estrutura e links. |
| `src/Docs/README.md` | Índice do conjunto documental. |
| `src/Docs/Arquitetura.md` | Guia Vulcan aplicado, autoridades, grafo, contratos, física e implantação. |
| `src/Docs/Operacao.md` | Tarefas do operador, IHMs, alarmes, limites, ACK, comandos e roteiro de demonstração. |
| `src/Docs/Aceite.md` | Critérios, comandos, resultados finais, restauração e limitações. |
| `src/Docs/PERFIL_TRANSLATION.md` | Este perfil. |
| `src/Docs/adr/0001-src-layout.md` | ADR da exceção `src/Apps`. |

`src/Docs/trabalho.pdf` permanece apenas como enunciado externo. READMEs de pasta e de aplicação continuam como inventário operacional, sem duplicar os guias. Guias duplicados, relatórios fragmentados, capturas e JSON brutos de aceite não são versionados; se a avaliação exigir, ficam em `dist/verificacao/`.

## 9. Higiene de artefatos

Não são versionados:

- `.opencode/`, `.wop/`, `.operacao/` e `dist/`;
- `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`;
- `.venv/`, `venv/`, `node_modules/`, `playwright-report/`, `test-results/`;
- `*.log`, `*.tmp`, `*.bak`, `*.wav`, cartões e capturas de apresentação;
- capturas, JSON e logs brutos de aceite;
- exportações duplicadas do ScadaBR.

A limpeza remove apenas o que for comprovadamente gerado, substituído ou não referenciado. Código-fonte, contratos, testes, fixtures, runtime Java de terceiro, `fundo-tq100.png`, `fundo-tq100.svg`, `trabalho.pdf` e configurações do Compose são preservados. Revisar `git clean -ndX` e `git diff --stat`; não usar `git clean -fdx`.

## 10. Rastreabilidade dos requisitos

| Requisito | Regra neste perfil |
|---|---|
| R001 | Seções 1–2: layout `src` e exceção documentada. |
| R002 | Seção 5: boundaries como única entrada; sem arquivos soltos. |
| R003 | Seções 3–4: nomes ingleses e prefixos Vulcan. |
| R004 | Seção 3: `LevelPlant` com `Entities`. |
| R005 | Seção 6: `sqlite3` sem ORM. |
| R006 | Seções 3 e 5: ScadaBR de terceiro sem Java autoral. |
| R007 | Seção 5: painel REST e CORS. |
| R008 | Seções 2 e 8: `Config/projeto.json` como fonte; `Entrega/` removida. |
| R009 | Seção 2: `src/Docker` e `src/Scripts`. |
| R010 | Seção 2: testes em `src/Tests`. |
| R011 | Seção 8 e ADR: ensaio narrado removido; roteiro em `Operacao.md`. |
| R012 | Seção 8: conjunto documental mínimo. |
| R013 | Seções 3–7: comportamento e regras preservados. |
| R014 | ADR e plano: mensagens por onda e commits em `AI`. |
| R015 | ADR: squash final em um commit, informado no chat. |
| R016 | Seção 6: `pymodbus` nos dois lados. |
| R017 | Seção 6: simulação autônoma e substituição por dispositivo padrão. |
| R018 | Seção 7: linguagem de operador, sem UUID/jargão. |
| R019 | Seção 7: alarmes destacados com valor/limite/ação. |
| R020 | Seção 7: ACK remove e suprime até normalizar. |
| R021 | Seção 8: documentos mínimos D022. |
| R022 | Seção 9: limpeza de temporários/inúteis e allowlist. |

## 11. Decisões refletidas

| Decisão | Efeito no perfil |
|---|---|
| D001 | `src/` adotado; exceção registrada. |
| D002 | `src/Tests` é a localização dos testes. |
| D003 | `dist/` fica na raiz e é saída gerada. |
| D004 | Backend usa `sqlite3`, sem SQLAlchemy. |
| D005 | `Entrega/` removida; `Config/projeto.json` é fonte. |
| D006 | Nomes de aplicação/domínio em inglês; tags de processo preservadas. |
| D007 | `src/Docker` e `src/Scripts` centralizam implantação. |
| D008 | Documentação em `src/Docs` consolidada em D022. |
| D009 | Ensaio narrado removido; roteiro textual. |
| D010 | Commit por onda em `AI`; squash final apenas informado. |
| D011 | `dist/` regenerável e não versionado. |
| D012 | `cadencias.cjs`, `operador.py`, `cenarios.py`, `editorial.py`, `requirements.in` e `fundo-tq100.svg` mantidos. |
| D013 | `pymodbus` no servidor e no cliente. |
| D014 | `TQ_SIM_INTERVAL` no servidor; backend não o conhece. |
| D015 | Leitura não altera a física; o laço autônomo avança. |
| D016 | Mapa v2 e `campo.json` são a autoridade. |
| D017 | Teste com servidor `pymodbus` alternativo. |
| D018 | UUID/IDs/nomes de campo ficam no domínio, logs e testes. |
| D019 | DTO/registro de alarme carrega valor, limite, ação e unidade. |
| D020 | ACK remove da visão e suprime até normalizar. |
| D021 | Matriz de limites explícita nas duas IHMs. |
| D022 | Conjunto documental mínimo definido. |
| D023 | Evidência bruta fora do índice; `Aceite.md` é o resumo. |
| D024 | Limpeza conservadora, sem remover fonte/contrato/teste/ativo. |
| D025 | `.opencode/` e `.wop/` são ferramentas locais; caches não são versionados. |

## 12. Verificação

A conformidade deste perfil é verificada por:

- `src/Tests/Integracao/arquitetura.py` para dependências, fronteiras e ausência de Java/ORM;
- `src/Tests/Contratos` para mapa Modbus, OpenAPI e vetores;
- `src/Tests/Backend`, `src/Tests/ServidorModbus`, `src/Tests/IhmStreamlit` e `src/Tests/IhmScadaBR`;
- `python -B src/Tests/Entrega/editorial.py` para inventário, READMEs e docstrings;
- `git ls-files`, `git check-ignore` e `git clean -ndX` para higiene de artefatos;
- revisão manual dos documentos do conjunto D022.

Alterações neste perfil exigem atualização do ADR quando mudarem a decisão de layout, as fronteiras ou as exceções ao guia.

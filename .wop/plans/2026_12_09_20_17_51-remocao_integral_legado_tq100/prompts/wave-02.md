---
artifact: wop-wave-prompt
plan_id: 0dd2efe0-5f57-42a6-ba89-afc364e9f3e3
plan_version: 2
plan_title: "Remoção integral do legado do TQ-100"
wave_id: W002
authorized_items: "I003,I004"
non_authorized_items: "I001,I002,I005,I006,I007,I008,I009,I010,I011,I012"
predecessor_waves: W001
blocked_successor_waves: "W003,W004,W005,W006"
language: pt-BR
source_readme: README.md
source_readme_sha256: 8ab9051305e9380b3fc9c3be73065fb5cca09435426ddf1e7c549ffa5ed3bdf8
---

# Onda W002 — Adaptar testes integrados, entrega e infraestrutura

<!-- wop:prompt-section global_protocol -->
## Protocolo de Execução <!-- wop:section execution_protocol -->

Identifique o pacote e leia `README.md` e todos os prompts de onda referenciados. Preserve a barreira estrita entre ondas, integre os resultados de cada item e avalie o gate de conclusão antes de avançar. Paralelize apenas itens comprovadamente independentes. Pare em gates falhos, efeitos externos não autorizados ou mudanças materiais de escopo. Registre evidências e transições de status; execute o aceite final somente após todas as ondas.

<!-- wop:prompt-section execution_scope -->
<!-- wop:prompt-assigned-wave W002 -->
### Objetivo Geral <!-- wop:field general_objective -->

Adaptar os scripts de integração e de restauração para base nova e remover o banco antigo do Compose e do empacotamento, sem apagar ainda os artefatos legados.

### Requisitos Atendidos <!-- wop:field requirements_addressed -->

- R005
- R006
- R009

### Instruções de Execução da Onda <!-- wop:field execution_instructions -->

Execute somente I003 e I004 em W002. Use o contrato fresh-only de W001. Não apague `api/` nem as fixtures; apenas remova as referências e a montagem. Registre logs e não avance além desta onda.

### Justificativa de Paralelismo <!-- wop:field parallelism_rationale -->

I003 escreve somente em `Tests/Integracao/` e `Tests/Entrega/restauracao.py`; I004 escreve somente em `Infrastructure/compose.yaml` e `Infrastructure/empacotar.py`. Não compartilham arquivos nem recursos mutáveis. I003 consome o contrato do backend de I001, já publicado; I004 consome a ausência de `TQ_LEGACY_DB` e a decisão de não distribuir `api`, também já publicada. Não há dependência entre I003 e I004.

### Limites de Propriedade <!-- wop:field ownership_boundaries -->

- I003: `Tests/Integracao/dados.py`, `Tests/Integracao/README.md`, `Tests/Entrega/restauracao.py`.
- I004: `Infrastructure/compose.yaml`, `Infrastructure/empacotar.py`.
- Nenhum item altera docs de aceite, README raiz, `api/` ou fixtures nesta onda.

<!-- wop:prompt-assigned-item I003 -->
#### Item I003 — Testes integrados e de restauração fresh-only

##### Objetivo <!-- wop:field objective -->

Reescrever os testes de integração e de restauração para medir banco novo, persistência e troca de equipamento sem comparar com o oráculo v0 ou contar `legado_v0_medicoes`.

##### Contexto <!-- wop:field context -->

`Tests/Integracao/dados.py` lê `Tests/Contratos/Legado/linhas-v0.json`, verifica as 25 medições antigas, calcula SHA de `api/planta_nivel.db` e grava `medicoes_legadas`. `Tests/Entrega/restauracao.py` consulta `legado_v0_medicoes` e exige `banco["legado"] == 25`. Após W001, o backend não cria essa tabela; esses scripts precisam medir apenas as aquisições novas.

##### Entradas e Pré-requisitos <!-- wop:field inputs_prerequisites -->

- Contrato fresh-only de I001.
- `Tests/Integracao/dados.py`, `Tests/Integracao/README.md`, `Tests/Entrega/restauracao.py`.

##### Escopo <!-- wop:field scope -->

- Em `dados.py`: remover o oráculo v0, o hash de `api/planta_nivel.db` e o campo `medicoes_legadas`; medir contagem/IDs atuais, reinício do backend e troca para o equipamento alternativo; verificar que o banco não tem tabelas `legado_v0_%`.
- Em `restauracao.py`: remover a consulta a `legado_v0_medicoes`, o desconto de 25 e o campo `medicoes_legadas`; a contagem total passa a ser o número de medições do banco novo.
- Atualizar `Tests/Integracao/README.md` para a nova semântica.

##### Propriedade <!-- wop:field ownership -->

Somente os três arquivos listados. Não alterar `Tests/Integracao/arquitetura.py`, `cadencias.cjs`, `operador.py` ou `cenarios.py`.

##### Saídas <!-- wop:field outputs -->

- `dados.py` e `restauracao.py` sem referências a legado.
- `Tests/Integracao/README.md` atualizado.

##### Restrições <!-- wop:field restrictions -->

Não executar a bancada Docker nesta onda. Não alterar os critérios atuais de isolamento de rede, portas ou volumes além de remover `/origem/planta_nivel.db`.

<!-- wop:prompt-assigned-item I004 -->
#### Item I004 — Compose e empacotamento sem o banco antigo

##### Objetivo <!-- wop:field objective -->

Remover a montagem de `api/planta_nivel.db`, a variável `TQ_LEGACY_DB` e a pasta `api` da distribuição.

##### Contexto <!-- wop:field context -->

O Compose atual monta `../api/planta_nivel.db:/origem/planta_nivel.db:ro` e define `TQ_LEGACY_DB`; o empacotador lista `api` em `PASTAS`. Após W001, o backend não usa mais essa origem. A remoção da montagem e da pasta do pacote deve ocorrer antes de apagar `api/`.

##### Entradas e Pré-requisitos <!-- wop:field inputs_prerequisites -->

- I001 concluído: backend sem `TQ_LEGACY_DB`.
- `Infrastructure/compose.yaml`, `Infrastructure/empacotar.py`.

##### Escopo <!-- wop:field scope -->

- Remover do serviço `backend` a variável `TQ_LEGACY_DB` e o volume `../api/planta_nivel.db:/origem/planta_nivel.db:ro`.
- Remover `"api"` da tupla `PASTAS` em `empacotar.py`.
- Manter os volumes `dados` e `supervisao`, as redes e as portas atuais.
- Ajustar docstrings/comentários afetados, se houver.

##### Propriedade <!-- wop:field ownership -->

Somente `Infrastructure/compose.yaml` e `Infrastructure/empacotar.py`.

##### Saídas <!-- wop:field outputs -->

- Compose sem `TQ_LEGACY_DB` e sem `/origem`.
- Empacotador sem `api`.

##### Restrições <!-- wop:field restrictions -->

Não apagar `api/` nesta onda. Não alterar portas, redes, healthchecks, imagens ou dependências.

<!-- wop:prompt-section predecessor_verification -->
### Pré-requisitos <!-- wop:field prerequisites -->

W001 deve passar. Verificar: I001 entregou `HistoricoSQLAlchemy(caminho)` e ausência de `TQ_LEGACY_DB`; I002 entregou `instalar.py`/`exportar.py` sem `DS_PLANTA_MODBUS` e o roteiro ScadaBR novo; logs de W001 disponíveis.

<!-- wop:prompt-predecessor W001 -->
## Onda W001 — Remover compatibilidade de legado do código de produção

### Objetivo Geral <!-- wop:field general_objective -->

Eliminar do backend e da integração ScadaBR todo caminho de leitura, migração, semeadura, validação ou contrato específico de legado, mantendo as funcionalidades atuais e deixando os testes dessas duas frentes verdes.

### Critérios Gerais de Aceite <!-- wop:field general_acceptance_criteria -->

- Nenhum dos arquivos alterados em W001 contém `TQ_LEGACY_DB`, `legado_v0_`, `_copiar_legado`, `preparar_arquivo`, `DS_PLANTA_MODBUS` ou o valor de enum `legado`.
- `python -B Tests/Backend/verificar.py` passa com banco temporário novo; a primeira medição tem ID 1; uma cópia v0 é recusada; reinício preserva dados; rollback de falha de esquema não deixa tabela parcial.
- `python -B Tests/Contratos/verificar.py` passa no ambiente do backend e o OpenAPI não contém `legado` nos enums.
- `python -m py_compile` passa nos módulos alterados e `node --check Tests/IhmScadaBR/navegador.cjs` passa.
- A sequência documentada de `Tests/IhmScadaBR/README.md` não chama `legado.py`.

### Gate de Conclusão <!-- wop:field completion_gate -->

I001 e I002 concluídos; os comandos de aceite acima passam; a busca de denylist nos arquivos de W001 retorna zero; os resultados e logs ficam registrados para o gate de W002. Nenhum arquivo é apagado nesta onda.

### Requisitos de Evidência <!-- wop:field evidence_requirements -->

- Saída de `git status --porcelain` antes e depois.
- Log de `python -B Tests/Backend/verificar.py`.
- Saída de `python -B Tests/Contratos/verificar.py`.
- Resultado de `rg` da denylist restrita aos arquivos de W001.
- Saída de `python -m py_compile` e `node --check`.

### Integração e Handoff <!-- wop:field integration_handoff -->

I001 entrega o backend fresh-only, o OpenAPI sem `legado` e a suíte de backend reescrita. I002 entrega a instalação ScadaBR sem fonte antiga e o ensaio individual atualizado. W002 consome esses contratos para adaptar testes integrados, entrega e infraestrutura. Os resultados de W001 devem ser citados no gate de W002.

<!-- wop:prompt-predecessor-item I001 -->
#### Item I001 — Backend fresh-only e contrato sem `legado`

##### Saídas <!-- wop:field outputs -->

- `persistencia.py`, `sqlalchemy_historico.py`, `historico.py`, `Compositions/supervisao.py` e `openapi.json` sem caminho de legado.
- `Tests/Backend/verificar.py` e `Tests/Backend/README.md` atualizados.
- Log de testes e busca de denylist.

##### Critérios de Aceite <!-- wop:field acceptance_criteria -->

- `rg -n 'TQ_LEGACY_DB|legado_v0_|_copiar_legado|preparar_arquivo|"legado"'` nos arquivos de I001 retorna zero.
- `python -B Tests/Backend/verificar.py` passa; o teste de banco novo confirma `PRAGMA user_version=2`, tabelas `medicoes` e `eventos` e ausência de `legado_v0_%`.
- O teste de recusa confirma que um arquivo v0 existente faz `iniciar()` falhar com `FalhaArmazenamento` e que nenhuma tabela de trabalho é criada parcialmente.
- O teste de caminho aninhado confirma que `iniciar()` cria o diretório pai de `TQ_DB_PATH` e o arquivo SQLite sem depender de `preparar_arquivo()`.
- O teste de concorrência do singleton continua passando com 128 acessos.
- `python -B Tests/Contratos/verificar.py` passa e o OpenAPI não contém `legado`.

##### Evidência de Verificação <!-- wop:field verification_evidence -->

Logs de teste em `docs/aceite/backend/resultado.json` serão regenerados em I008; nesta onda, anexar a saída do terminal ao registro de execução da onda. Incluir a saída de `rg` e a consulta SQL que mostra versão e tabelas.

##### Requisitos de Handoff <!-- wop:field handoff_requirements -->

Entregar a W002 a assinatura nova de `HistoricoSQLAlchemy(caminho)`, a ausência de `TQ_LEGACY_DB`, o OpenAPI sem `legado` e a suíte de backend verde. W002 pode adaptar `Tests/Integracao/dados.py` e `Tests/Entrega/restauracao.py` sem reabrir o backend.

<!-- wop:prompt-predecessor-item I002 -->
#### Item I002 — ScadaBR sem fonte legada

##### Saídas <!-- wop:field outputs -->

- `instalar.py` e `exportar.py` sem `DS_PLANTA_MODBUS`/`legado_ativo`.
- `navegador.cjs` com `principal`.
- `Tests/IhmScadaBR/README.md` com a sequência nova.

##### Critérios de Aceite <!-- wop:field acceptance_criteria -->

- `rg -n "DS_PLANTA_MODBUS|legado"` nos quatro arquivos retorna zero.
- `python -m py_compile Apps/IhmScadaBR/instalar.py Infrastructure/exportar.py` passa.
- `node --check Tests/IhmScadaBR/navegador.cjs` passa.
- O README não contém `legado.py` e descreve a instalação da primeira instância + reimportação na segunda.
- `Apps/IhmScadaBR/projeto.json` e `Entrega/scadabr.json` continuam sem `DS_PLANTA_MODBUS`.

##### Evidência de Verificação <!-- wop:field verification_evidence -->

Saída de `rg`, `py_compile`, `node --check` e um resumo do novo roteiro. O ensaio completo será executado em I009.

##### Requisitos de Handoff <!-- wop:field handoff_requirements -->

Entregar a W002 a instalação ScadaBR sem fonte antiga, a chave `principal` e o roteiro novo. W004/I009 consumirá esse roteiro para regenerar a evidência.

<!-- wop:prompt-section shared_context -->
## Resultado Esperado <!-- wop:section outcome -->

A árvore de trabalho e o ZIP de entrega não contêm mais banco v0, código antigo, fixtures de migração, evidências históricas de migração, caminhos de compatibilidade ou instruções de retroatividade. O backend inicia apenas com SQLite novo ou v2 compatível; uma base v0 é recusada com erro explícito. A IHM ScadaBR instala o projeto diretamente em uma base nova, sem procurar ou desabilitar a fonte Modbus antiga. Os testes, a documentação, as evidências de aceite e a distribuição são regenerados para provar que as quatro aplicações continuam operando sem qualquer legado.

## Contexto de Execução <!-- wop:section execution_context -->

O projeto TQ-100 tem quatro aplicações em `Apps/`: ServidorModbus, Backend, IhmStreamlit e IhmScadaBR. Cada aplicação possui contratos, composição, domínio, ferramentas e boundary próprios. O backend usa SQLite privado por SQLAlchemy, o ScadaBR usa Derby privado e o equipamento mantém o mapa Modbus v2. O repositório está limpo segundo `git status`; existe apenas o commit inicial `24d3aa7 First Commit`. Não há plano WOP anterior registrado.

A inspeção encontrou legado em quatro frentes:

1. dados e fixtures: `api/planta_nivel.db`, `Tests/Contratos/Legado/`, `Tests/IhmScadaBR/legado.json` e `Tests/IhmScadaBR/legado.py`;
2. evidências históricas: `docs/aceite/contratos/`, `docs/aceite/scadabr/legado-valores.json` e `docs/aceite/scadabr/migracao.json`;
3. compatibilidade de produção: `TQ_LEGACY_DB`, `preparar_arquivo()`, `_copiar_legado()`, tabelas `legado_v0_*`, enum `legado` no OpenAPI, tratamento de `DS_PLANTA_MODBUS` em `Apps/IhmScadaBR/instalar.py` e a checagem `legado_ativo` em `Infrastructure/exportar.py`;
4. documentação e distribuição: README, AGENTS, arquitetura, roteiro, guias, evidências de aceite e o ZIP atual, que ainda inclui `api/` e as fixtures antigas.

O código antigo da aplicação não está solto na árvore: está arquivado em `docs/aceite/contratos/baseline/originais.zip`, com 17 membros e quatro módulos Python antigos (`api/api_planta.py`, `ihm_streamlit/ihm_planta.py`, `servidor/mapa_modbus.py`, `servidor/servidor_modbus.py`). O guia `Guia_Planta_de_Nivel.pdf` contém uma frase sobre a migração de ensaio e a preservação de 15 medições nativas. O acervo `dist/` atual foi gerado antes desta remoção e contém recibos que citam 25 medições legadas.

## Fatos Confirmados <!-- wop:section confirmed_facts -->

- F001: `api/` contém hoje apenas `planta_nivel.db` e `README.md`; não há código de API antiga solto. O banco tem 24.576 bytes e SHA-256 `e9ac7fd2b5e27e882ff98c8174bd55265473541c8eee181dbaa54cfc92ca3fac`.
- F002: `Tests/Contratos/Legado/planta_nivel_v0.db` é byte a byte igual a `api/planta_nivel.db`, com o mesmo SHA-256.
- F003: `docs/aceite/contratos/baseline/originais.zip` tem 17 membros e guarda os quatro módulos Python antigos, o banco v0, a configuração ScadaBR anterior, imagens e documentos antigos.
- F004: `Tests/IhmScadaBR/legado.json` tem 40.887 bytes, 17 pontos e a fonte `DS_PLANTA_MODBUS` habilitada; `Tests/IhmScadaBR/legado.py` prepara e compara essa cópia.
- F005: `docs/aceite/contratos/scadabr/` é uma bancada de compatibilidade de 07/12/2026, com `receptor.py` e `prova.cjs`; ela foi substituída pela bancada atual em `Tests/IhmScadaBR/`.
- F006: O backend referencia `TQ_LEGACY_DB` em `Apps/Backend/Compositions/supervisao.py`, `preparar_arquivo()` e `_copiar_legado()` em `Apps/Backend/Domains/Supervisao/Tools/Implementations/persistencia.py`, e `legado_v0_*` no fluxo de migração.
- F007: O OpenAPI do backend aceita `legado` nos enums de `Evento.origem` e `Evento.resultado`.
- F008: `Apps/IhmScadaBR/instalar.py` procura `DS_PLANTA_MODBUS`, valida seus pontos e a desabilita; `Infrastructure/exportar.py` bloqueia a instalação completa enquanto essa fonte estiver ativa.
- F009: `Infrastructure/compose.yaml` monta `../api/planta_nivel.db` como `/origem/planta_nivel.db:ro` e define `TQ_LEGACY_DB`; `Infrastructure/empacotar.py` inclui `api` nas pastas distribuídas.
- F010: `Tests/Backend/verificar.py`, `Tests/Integracao/dados.py`, `Tests/Entrega/restauracao.py` e `Tests/IhmScadaBR/navegador.cjs` dependem de fixtures, contagens, nomes ou chaves ligadas ao legado.
- F011: O ZIP atual `dist/Integracao_Douglas.zip` foi verificado com 267 arquivos e ainda contém `api/`, `Tests/Contratos/Legado/` e as evidências antigas.
- F012: A auditoria editorial atual passa com 69 pastas, 266 filhos inventariados, 38 módulos Python e 217 definições, sem divergências.
- F013: `Guia_Planta_de_Nivel.pdf` é um PDF ReportLab de 9 páginas; a página 9 contém a frase “Na migração de ensaio, a fonte antiga foi desativada e 15 medições nativas foram preservadas.”
- F014: Não existe fonte ReportLab do guia na árvore do projeto; o PDF é o único artefato de autoria disponível.
- F015: `git status` está limpo e não há planos WOP anteriores em `.wop/`.

## Escopo <!-- wop:section scope -->

### In scope

- Apagar integralmente `api/`, `Tests/Contratos/Legado/`, `Tests/IhmScadaBR/legado.json`, `Tests/IhmScadaBR/legado.py`, `docs/aceite/contratos/`, `docs/aceite/scadabr/legado-valores.json` e `docs/aceite/scadabr/migracao.json`.
- Remover do backend a semeadura, a migração v0, as tabelas `legado_v0_*`, a variável `TQ_LEGACY_DB` e os valores `legado` do contrato OpenAPI.
- Remover do ScadaBR a detecção, validação e desativação de `DS_PLANTA_MODBUS`; a instalação passa a importar o projeto diretamente em base nova ou existente, sem migração de fonte antiga.
- Remover a montagem de `api/planta_nivel.db` do Compose e `api` da lista de pastas do empacotador.
- Adaptar testes, fixtures, scripts de aceite e evidências para o modelo “base nova apenas”.
- Atualizar README, AGENTS, arquitetura, roteiro de apresentação, READMEs de aplicação e de testes, guia PDF e páginas de aceite.
- Regenerar `docs/aceite/backend/resultado.json`, `docs/aceite/scadabr/` e os recibos afetados de `docs/aceite/integracao/`.
- Apagar os artefatos gerados antigos de `dist/` e regenerar ZIP, manifesto, SHA-256 e recibos de verificação a partir da árvore limpa.
- Executar a qualificação final em uma extração nova do ZIP.

### Out of scope

- Reescrever o histórico Git, remover blobs antigos do histórico ou alterar commits já publicados.
- Migrar bancos v0, volumes Derby antigos ou dados de instalações anteriores; a decisão é perder esses dados.
- Alterar a física, as seis regras, o mapa Modbus v2, a semântica dos comandos REST v2, as telas atuais ou os contratos de processo, exceto a remoção do enum `legado`.
- Redesenhar o guia PDF; apenas remover o conteúdo legado e manter título, estrutura e identidade visual.
- Apagar evidências atuais não relacionadas a legado, como `docs/aceite/servidor/`, `docs/aceite/streamlit/`, `docs/aceite/integracao/telas/` e `docs/aceite/integracao/cadencias/`.
- Fazer commit, push, tag ou release sem pedido separado.

## Partes Interessadas e Autoridade <!-- wop:section stakeholders -->

| Papel | Responsabilidade | Limite de decisão |
|---|---|---|
| Douglas | Dono do trabalho, aprova o escopo destrutivo e o aceite final | Autorizou a remoção integral do legado; deve confirmar a lista exata antes da execução de I005 e aprovar o aceite final |
| Agente executor | Executa as ondas, altera código, testes, docs e artefatos, registra evidências | Não pode ampliar a lista de exclusão, reter cópia interna do legado, inventar evidência ou publicar o ZIP sem os gates |
| Bancada Docker/Playwright | Fornece as quatro aplicações, navegador e volumes isolados | Precisa estar disponível para a onda W004; indisponibilidade bloqueia o aceite, não autoriza evidência simulada |

## Requisitos <!-- wop:section requirements -->

- R001: Apagar todos os artefatos exclusivos de legado: `api/`, `Tests/Contratos/Legado/`, `Tests/IhmScadaBR/legado.json`, `Tests/IhmScadaBR/legado.py`, `docs/aceite/contratos/`, `docs/aceite/scadabr/legado-valores.json` e `docs/aceite/scadabr/migracao.json`.
- R002: O backend deve operar apenas com base nova ou base v2 conhecida; não deve semear, migrar ou manter tabelas `legado_v0_*`, e deve recusar base v0 com erro explícito.
- R003: O ScadaBR deve instalar o projeto sem detectar, validar ou desabilitar `DS_PLANTA_MODBUS`; a fonte antiga não faz parte do fluxo.
- R004: O contrato REST v2 não deve aceitar `legado` como origem ou resultado de evento.
- R005: `Infrastructure/compose.yaml` não deve montar banco antigo nem definir `TQ_LEGACY_DB`; `Infrastructure/empacotar.py` não deve distribuir `api`.
- R006: Testes de backend, integração, entrega e ScadaBR devem validar base nova, persistência, reinício, comandos e reimportação sem fixtures antigas.
- R007: README, AGENTS, arquitetura, roteiro, READMEs de aplicação/testes, guia PDF e páginas de aceite não devem conter caminhos, contagens, instruções ou alegações de legado.
- R008: As evidências de aceite e a distribuição devem ser regeneradas e verificadas após a remoção, incluindo extração nova e início das quatro aplicações.
- R009: As funcionalidades atuais não relacionadas ao legado — ServidorModbus, mapa v2, REST v2, comandos, alarmes, telas e importação ScadaBR — devem continuar passando nos ensaios existentes.
- R010: A restauração do ScadaBR a partir de `Entrega/scadabr.json` deve continuar funcionando em base nova, sem fonte Modbus antiga.

## Restrições <!-- wop:section constraints -->

- C001: Nenhuma exclusão pode ocorrer antes de o executor registrar a confirmação de Douglas para a lista exata de I005; a autorização geral desta conversa não substitui o registro do gate destrutivo.
- C002: Não criar backup ou cópia do legado dentro do repositório, da distribuição ou de `dist/`; se houver cópia temporária de segurança, ela fica fora do projeto e é apagada antes do aceite final.
- C003: Usar Python 3.12, PowerShell, Docker Compose v2 e as dependências já fixadas; não adicionar dependência de runtime para remover legado.
- C004: Preservar a arquitetura Vulcan, as fronteiras das quatro aplicações, o mapa Modbus v2 e o contrato REST v2 fora da remoção do enum `legado`.
- C005: Não editar o mesmo arquivo em dois itens da mesma onda; toda sobreposição de escrita exige onda posterior.
- C006: Não inventar resultados de teste, não copiar evidência antiga para simular sucesso e não declarar aceite sem extração nova do ZIP.

## Decisões <!-- wop:section decisions -->

- D001: O legado será removido, não arquivado no repositório. O `originais.zip`, o banco v0 e as fixtures serão apagados; o histórico Git não será reescrito nesta execução.
- D002: O backend não terá caminho de migração. Base vazia recebe o esquema v2; base v2 compatível é reutilizada; qualquer outro esquema, inclusive v0, falha com `FalhaArmazenamento` e mensagem para apagar/recriar o arquivo.
- D003: `PRAGMA user_version` permanece 2; não há necessidade de nova versão de esquema porque nenhuma coluna ou tabela de trabalho muda.
- D004: O enum `legado` sai do OpenAPI; o código não produz nem aceita esse valor.
- D005: `docs/aceite/contratos/` inteiro é considerado evidência histórica e será removido; as evidências atuais de contratos continuam em `Tests/Contratos/`.
- D006: `docs/aceite/scadabr/legado-valores.json` e `migracao.json` serão removidos; os demais arquivos de `docs/aceite/scadabr/` são atuais e serão regenerados.
- D007: A chave `migrada` do JSON do ensaio ScadaBR será renomeada para `principal`, porque a primeira instância deixa de ser uma migração.
- D008: O ZIP e os recibos de `dist/` serão regenerados do zero; não será reaproveitado nenhum artefato antigo.
- D009: O guia PDF terá a frase de migração removida; se a fonte ReportLab não for localizada, será gerada uma substituição controlada da página 9, preservando as outras oito páginas.

## Premissas <!-- wop:section assumptions -->

- A001: Douglas aceita a perda irreversível das 25 medições antigas, do banco v0 e de todo o histórico de migração; não há requisito de restauração.
- A002: Nenhum consumidor externo depende de `api/planta_nivel.db`, de `TQ_LEGACY_DB`, de `legado_v0_*`, do enum `legado` ou da fonte `DS_PLANTA_MODBUS`.
- A003: Volumes ScadaBR antigos podem ser descartados; a entrega sempre começa por volume novo ou pela exportação nativa `Entrega/scadabr.json`.
- A004: Docker Desktop com motor Linux, Python 3.12, Node.js e Playwright/Chromium estão disponíveis para a onda W004; se não estiverem, o plano para no gate correspondente.
- A005: `docs/aceite/contratos/` é evidência histórica da W001, não evidência atual; sua remoção não reduz a aceitação das quatro aplicações atuais.
- A006: Manter `PRAGMA user_version=2` é aceitável: bases novas e bases v2 atuais continuam válidas; apenas bases v0 deixam de ser aceitas.

## Desconhecidos <!-- wop:section unknowns -->

- U001: A fonte de autoria ReportLab do guia não está no repositório. I006 deve localizar uma fonte externa autorizada ou gerar uma substituição controlada da página 9; se nenhuma opção preservar o layout, o item bloqueia e Douglas decide.
- U002: A disponibilidade de Docker, Playwright, Chromium, Node e JDK na máquina de execução não foi testada nesta criação de plano. W004 começa com preflight; ausência bloqueia o gate, sem reduzir o escopo.
- U003: Podem existir referências ocultas ao legado em links Markdown, inventários ou artefatos gerados que não aparecem na busca textual. A varredura final de I011 e a auditoria editorial decidem; qualquer ocorrência residual bloqueia o aceite.

## Riscos <!-- wop:section risks -->

| Risco | Probabilidade | Impacto | Prevenção | Detecção | Responsável pela resposta |
|---|---|---|---|---|---|
| Apagar a única cópia do banco v0 e do código antigo sem possibilidade de restauração | Alta | Alto | Confirmação explícita de Douglas antes de I005; inventário SHA-256 prévio; Git mantém o histórico, mas não é usado como backup de produto | Lista de caminhos e `git status` antes/depois | Douglas e executor |
| Apagar evidência ou teste atual por engano | Média | Alto | Lista exata em I005; proibir globs amplos; revisar `git status` | `git status` e auditoria editorial | Executor |
| Deixar referências quebradas em README, links ou inventários | Alta | Médio | I006/I007 atualizam docs; I011 procura links e inventários | `editorial.py`, busca de links e `rg` | Executor |
| Testes continuarem esperando 25 linhas, IDs 26–29 ou a tabela `legado_v0_medicoes` | Alta | Alto | I001/I003 reescrevem testes; I008–I010 regeneram evidência | Falha de teste ou contagem inesperada | Executor |
| Backend encontrar volume antigo e falhar em vez de migrar | Média | Médio | Decisão D002 explícita; documentar recusa; usar volume novo | Teste de base v0 recusada | Executor |
| ZIP continuar com `api/` ou fixtures antigas | Média | Alto | I004 remove `api` do empacotador; I011 apaga ZIP antigo e reconstrói | `unzip -l` e varredura de denylist no ZIP | Executor |
| Ensaio ScadaBR depender da etapa `legado.py preparar` | Alta | Alto | I002 atualiza README e `navegador.cjs`; I009 executa a sequência nova | Build/execução do ensaio individual | Executor |
| PDF do guia continuar citando migração | Média | Médio | I006 atualiza o PDF e verifica com `pdftotext` | Busca textual no PDF | Executor |
| Docker/Playwright indisponível | Média | Alto | Preflight em W004; bloqueio explícito | `docker info`, `node --version`, Playwright/Chromium | Douglas |
| Regenerar `dist/verificacao` com recibos antigos | Média | Médio | Apagar artefatos gerados antes de W006; usar `restauracao.py` | Inspeção de JSON e `rg` | Executor |

## Ambientes e Operações <!-- wop:section operations -->

- Host: Windows, PowerShell, raiz `C:\Users\Douglas\Desktop\Integração2`.
- Python: 3.12 com as dependências de `Apps/Backend/requirements.txt`, `Apps/IhmStreamlit/requirements.txt` e bibliotecas de teste já usadas.
- Containers: Docker Desktop com motor Linux e Docker Compose v2; projeto Compose principal `tq100-douglas`.
- Bancas isoladas: `tq100-w002-scada` para `Tests/IhmScadaBR`; `tq100-w003` para `Tests/Integracao`.
- Navegador: Node.js, Playwright e Chromium conforme `Tests/IhmScadaBR/README.md` e `Tests/IhmStreamlit/README.md`.
- PDF: `pdftotext` disponível para verificação textual; geração/edição pode usar a fonte externa ou ferramenta temporária fora do repositório.
- Distribuição: `Infrastructure/empacotar.py` gera `dist/Integracao_Douglas.zip`, `dist/MANIFESTO.sha256` e `dist/Integracao_Douglas.zip.sha256`; a extração de aceite ocorre em pasta nova fora da raiz.
- Operação: nenhum serviço de produção é tocado; todas as bancas usam projetos Compose, volumes e portas próprios.

## Contratos Globais <!-- wop:section global_contracts -->

- GC001: Banco novo apenas. `TQ_DB_PATH` aponta para arquivo inexistente ou v2 compatível; não existe `TQ_LEGACY_DB`, semeadura, `VACUUM INTO` de origem ou `legado_v0_*`.
- GC002: Base existente com `user_version != 2` ou esquema divergente falha explicitamente; o operador deve apagar/recriar o volume. Nenhum dado antigo é convertido.
- GC003: O ScadaBR importa `projeto.json` ou `Entrega/scadabr.json` diretamente; não há `DS_PLANTA_MODBUS`, desativação de fonte ou validação de pontos antigos.
- GC004: O contrato REST v2 mantém os quatro comandos, os prefixos atuais e os schemas atuais, sem os valores `legado` em `Evento.origem` e `Evento.resultado`.
- GC005: Nenhum caminho, texto, contagem ou link de legado pode permanecer na árvore distribuída. A busca final usa a denylist definida neste plano, não uma proibição genérica da palavra “migração” em `docs/guia-vulcan-1.0.md`.
- GC006: O ZIP final tem raiz única `Integracao_Douglas`, não contém `api/`, `Tests/Contratos/Legado/`, `docs/aceite/contratos/` ou fixtures v0, e é verificado por manifesto e extração nova.
- GC007: As funcionalidades atuais de processo, alarmes, comandos, telas, REST v2 e Modbus v2 permanecem cobertas pelos ensaios existentes; a remoção de legado não pode reduzir essa cobertura.

## Mapa de Dependências <!-- wop:section dependency_map -->

| De | Para | Tipo | Contrato/saída | Gate |
|---|---|---|---|---|
| W001 | W002 | Contrato | `HistoricoSQLAlchemy(caminho)`, ausência de `TQ_LEGACY_DB`, ScadaBR sem fonte antiga | Logs de W001 |
| W002 | W003 | Integração | Testes e infraestrutura prontos para a exclusão | Gate de W002 |
| W003 | W004 | Saída | Árvore sem artefatos antigos e docs atualizados | Gate de W003 |
| W004 | W005 | Saída | Evidências novas de backend, ScadaBR e integração | Gate de W004 |
| W005 | W006 | Saída | ZIP, manifesto e SHA-256 finais | Gate de W005 |
| I001 | I003 | Contrato | Backend fresh-only | Resultado de I001 |
| I002 | I009 | Contrato | Roteiro ScadaBR sem `legado.py` | Resultado de I002 |
| I004 | I011 | Saída | Empacotador sem `api` | Resultado de I004 |
| I005 | I011 | Saída | Árvore sem artefatos antigos | Gate de W003 |
| I008–I010 | I011 | Integração | Evidências novas | Gate de W004 |
| I011 | I012 | Saída | ZIP qualificado | Gate de W005 |

## Rastreabilidade de Requisitos <!-- wop:section requirement_traceability -->

| Requisito | Origem | Itens | Saídas | Verificação | Impacto final |
|---|---|---|---|---|---|
| R001 | Pedido do usuário: apagar tudo que é legado | I005, I011, I012 | Caminhos removidos; ZIP sem membros antigos | `Test-Path`, lista do ZIP, `rg` | Entrega sem banco, código ou evidência antiga |
| R002 | Pedido: sem retrocompatibilidade | I001, I003, I008 | Backend fresh-only; testes e resultado novos | `Tests/Backend/verificar.py`; consulta SQL | Base v0 recusada; banco novo inicia em ID 1 |
| R003 | Pedido: remover legado ScadaBR | I002, I004, I009 | Instalador/exportador sem fonte antiga; ensaio novo | `rg`, `navegador.json`, exportações | Instalação direta em base nova |
| R004 | Contrato sem `legado` | I001, I008 | OpenAPI sem enum antigo | `Tests/Contratos/verificar.py` | REST v2 sem valor de legado |
| R005 | Infraestrutura sem banco antigo | I004, I011 | Compose sem `/origem`; empacotador sem `api` | `docker compose config`; manifesto | Nenhum volume antigo no runtime ou ZIP |
| R006 | Testes atuais sem fixtures antigas | I001, I002, I003, I008, I009, I010 | Suítes e evidências fresh-only | Logs das bancadas | Cobertura atual preservada sem legado |
| R007 | Documentação e guia sem legado | I006, I007, I011 | Docs e PDF atualizados | `rg`, `pdftotext`, editorial | Instruções e entrega coerentes |
| R008 | Evidências e distribuição regeneradas | I008, I009, I010, I011, I012 | JSONs, ZIP, recibos | Execução real e extração nova | Aceite verificável |
| R009 | Funcionalidades atuais preservadas | I001–I004, I008–I010, I012 | Código e testes atuais | Suítes de backend, integração e navegador | Física, regras, telas e comandos intactos |
| R010 | Restauração ScadaBR atual | I002, I009, I012 | Exportação/reimportação novas | `reimportada.json`, `restauracao.py` | Restauração em base nova comprovada |

## Estratégia de Verificação <!-- wop:section verification_strategy -->

- Estática: `rg` com denylist explícita, `python -m py_compile` e `node --check` nos arquivos alterados.
- Contrato: `python -B Tests/Contratos/verificar.py` para OpenAPI, exemplos REST e coerência com o mapa v2.
- Backend: `python -B Tests/Backend/verificar.py`, com banco temporário, falha injetada, rollback, recusa v0, concorrência, comandos e reinício.
- ScadaBR: sequência de `Tests/IhmScadaBR/README.md` em duas instâncias, com Playwright/Chromium e verificação das 18 representações por instância.
- Integração: `Tests/Integracao/dados.py isolamento` e `dados` na bancada `tq100-w003`, com redes, volumes, reinício e equipamento alternativo.
- Entrega: `Tests/Entrega/editorial.py`, `Infrastructure/empacotar.py --verificar`, extração nova e `Tests/Entrega/restauracao.py`.
- Documento: `pdftotext -layout Guia_Planta_de_Nivel.pdf -` e `pdfinfo` para confirmar 9 páginas e ausência da frase antiga.
- Distribuição: lista de membros do ZIP, SHA-256 e varredura de denylist; nenhum teste pode usar a árvore de trabalho como substituto da extração.

## Reversão e Recuperação <!-- wop:section rollback_recovery -->

- A remoção de I005 é irreversível nos dados. O Git preserva o histórico dos arquivos versionados, mas não é usado como backup de produto e não será reescrito.
- Antes de I005, registrar os hashes e a lista exata; se a confirmação de Douglas não estiver registrada, parar. Se a execução falhar antes do commit e os arquivos ainda estiverem versionados, `git restore` pode recuperar o estado anterior; após o commit, a recuperação é apenas histórica.
- O banco de produção novo é recuperável apenas por recriação vazia; não há restauração v0. Se um volume antigo for encontrado, o backend deve falhar e o operador deve apagar/recriar o volume.
- Se o ZIP falhar na verificação, não reutilizar o ZIP antigo com legado; corrigir a árvore e reconstruir. Se a extração nova falhar, manter o ZIP e a árvore, registrar o bloqueio e não declarar aceite.
- Se o PDF não puder ser atualizado preservando o layout, bloquear I006 e pedir a fonte a Douglas; não remover o guia nem publicar uma versão com a frase antiga.
- Se Docker/Playwright não estiver disponível, a onda W004 fica bloqueada; não substituir por evidência antiga ou simulada.

## Aceite Final <!-- wop:section final_acceptance -->

- R001–R010 satisfeitos com as evidências de I008–I012; nenhuma exceção oculta.
- Nenhum caminho da denylist existe na árvore de trabalho ou no ZIP; nenhuma evidência gerada cita legado.
- `Tests/Backend/verificar.py`, `Tests/Contratos/verificar.py`, o ensaio ScadaBR, `Tests/Integracao/dados.py` e `Tests/Entrega/restauracao.py` passam com dados reais.
- `editorial.py` retorna zero divergências na árvore e na extração; `empacotar.py --verificar` confirma o ZIP.
- A extração nova inicia as quatro aplicações, cria banco v2 vazio, recusa v0, preserva dados após reinício e restaura o ScadaBR.
- O guia PDF tem 9 páginas e não contém a frase de migração.
- Douglas registra a aprovação final; sem essa aprovação, `acceptance_status` permanece `not_evaluated`.

<!-- wop:prompt-section completion_contract -->
### Critérios Gerais de Aceite <!-- wop:field general_acceptance_criteria -->

- `Tests/Integracao/dados.py` e `Tests/Entrega/restauracao.py` não leem fixtures, hash ou contagem de legado; compilam e falham apenas por ambiente ausente, não por referência antiga.
- `Tests/Integracao/README.md` descreve base nova, persistência, reinício e troca de equipamento sem “equivalência das medições legadas”.
- `Infrastructure/compose.yaml` não define `TQ_LEGACY_DB` nem monta `/origem/planta_nivel.db`; `Infrastructure/empacotar.py` não lista `api` em `PASTAS`.
- `docker compose -f Infrastructure/compose.yaml config` ou validação YAML equivalente passa.

### Gate de Conclusão <!-- wop:field completion_gate -->

I003 e I004 concluídos; os arquivos alterados compilam; a configuração Compose é válida; a busca de denylist em `Tests/Integracao/`, `Tests/Entrega/` e `Infrastructure/` retorna zero para os termos de legado definidos; nenhum artefato é apagado ainda.

### Requisitos de Evidência <!-- wop:field evidence_requirements -->

- Log de `python -m py_compile` dos scripts alterados.
- Saída de `docker compose -f Infrastructure/compose.yaml config` (ou justificativa de ambiente).
- Saída de `rg` da denylist nos arquivos de W002.
- `git diff --stat` de W002.

### Integração e Handoff <!-- wop:field integration_handoff -->

I003 entrega `dados.py` e `restauracao.py` fresh-only, com os novos critérios de contagem e reinício. I004 entrega Compose sem banco antigo e empacotador sem `api`. W003 pode apagar os artefatos com a certeza de que nenhum código ou script os consome.

<!-- wop:prompt-completion-item I003 -->
#### Item I003 — Testes integrados e de restauração fresh-only

##### Critérios de Aceite <!-- wop:field acceptance_criteria -->

- `rg -n "legado|v0|api/planta_nivel|medicoes_legadas|linhas-v0"` nos três arquivos retorna zero.
- `python -m py_compile Tests/Integracao/dados.py Tests/Entrega/restauracao.py` passa.
- `dados.py` mantém as fases `isolamento` e `dados`, o restart do backend e a troca de equipamento.
- `restauracao.py` mantém as fases `inicio`, `antes-reinicio` e `depois-reinicio` e compara SQL/REST por ID.
- O README não promete equivalência com medições legadas.

##### Evidência de Verificação <!-- wop:field verification_evidence -->

Saída de `rg`, `py_compile` e `git diff --stat`. A execução real fica em I010.

##### Requisitos de Handoff <!-- wop:field handoff_requirements -->

Entregar a W004/I010 os scripts fresh-only, prontos para gerar `isolamento.json` e `dados-e-reinicio.json` sem legado.

<!-- wop:prompt-completion-item I004 -->
#### Item I004 — Compose e empacotamento sem o banco antigo

##### Critérios de Aceite <!-- wop:field acceptance_criteria -->

- `rg -n "TQ_LEGACY_DB|origem/planta_nivel|\\bapi\\b" Infrastructure/compose.yaml Infrastructure/empacotar.py` não encontra legado; a palavra `api` pode aparecer apenas em contexto não relacionado, se houver.
- `docker compose -f Infrastructure/compose.yaml config` passa ou, sem Docker, um parser YAML confirma a estrutura e a ausência das chaves.
- `python -m py_compile Infrastructure/empacotar.py` passa.
- Nenhum outro serviço ganha acesso a `/dados` ou `/origem`.

##### Evidência de Verificação <!-- wop:field verification_evidence -->

Saída de `rg`, `docker compose config`/parser e `py_compile`. A ausência de `api` no ZIP será confirmada em I011.

##### Requisitos de Handoff <!-- wop:field handoff_requirements -->

Entregar a W003 a infraestrutura pronta para a exclusão de `api/` e a W005 o empacotador pronto para gerar um ZIP sem a pasta antiga.

# ADR 0001 — Layout `src/` com exceção à árvore canônica Vulcan

- **Status:** aceito
- **Data:** 2026-12-09
- **Autoridade:** Douglas
- **Decisores:** Douglas e executor do plano de refatoração
- **Relacionados:** [Perfil de tradução](../PERFIL_TRANSLATION.md), [Guia Vulcan](../Arquitetura.md)

## Contexto

O guia Vulcan 1.0, seção 4.1, define `Apps/` na raiz do repositório e determina explicitamente: “Não introduzir `src/Apps/` em novos projetos que adotem esta convenção”. O guia também permite que um perfil de linguagem declare outro layout sem mudar as fronteiras arquiteturais.

O TQ-100 é uma entrega acadêmica com quatro aplicações, testes, contratos, scripts e Docker. Douglas decidiu organizar todo o conteúdo autoral sob `src/`, mantendo `README.md` e `dist/` na raiz. A motivação é separar claramente:

- código, documentação, testes, scripts e Docker em `src/`;
- saída gerada de entrega em `dist/`;
- estado local de bancada e planejamento em `.operacao/`, `.wop/` e `.opencode/`.

A mudança não altera as fronteiras da Vulcan: cada aplicação continua com `Contracts/`, `Boundaries/`, `Composition/`, `Domains/`, `Exceptions/` e `Tools/` quando aplicável. O que muda é apenas o prefixo físico `src/Apps/`.

O projeto de referência `C:\Users\Douglas\Desktop\Integracao_Jessica` demonstra que o ScadaBR pode ser configurado e importado apenas com Python, usando a API nativa e o runtime Java de terceiro, sem Java/JSP autoral. Essa referência é usada para a parte ScadaBR, não para justificar o layout `src/`.

## Decisão

Adotar o seguinte layout:

```text
src/
  Apps/
    Backend/
    ModbusServer/
    StreamlitHmi/
    ScadaBrHmi/
  Docs/
  Tests/
  Scripts/
  Docker/
README.md
dist/            # saída gerada, ignorada
```

Regras associadas:

1. `src/Apps` é a única exceção física à seção 4.1 do guia. Ela é registrada neste ADR e no [perfil](../PERFIL_TRANSLATION.md).
2. As fronteiras, dependências, prefixos e regras de composição da Vulcan permanecem intactos.
3. `src/Tests` substitui `Tests/`; `src/Docs` substitui `docs/`; `src/Scripts` e `src/Docker` substituem a infraestrutura anterior.
4. `dist/` permanece na raiz, é gerado e não versionado.
5. O ScadaBR permanece um runtime Java de terceiro; não há Java/JSP autoral.
6. Qualquer novo desvio de layout exige novo ADR e atualização do perfil.

## Consequências

### Positivas

- Separação clara entre conteúdo autoral, saída de entrega e estado local.
- Um único prefixo `src/` para código, testes, documentação e implantação.
- Facilita o empacotamento seletivo e a auditoria de arquivos temporários.
- Mantém as fronteiras e a rastreabilidade da Vulcan.
- Alinha a organização do TQ-100 ao projeto de referência Jessica apenas no que diz respeito ao ScadaBR sem Java autoral.

### Negativas e custos

- O caminho `src/Apps/` contraria a letra da seção 4.1; a exceção precisa ser lembrada em revisões futuras.
- Ferramentas e exemplos que assumem `Apps/` na raiz exigem adaptação.
- A documentação e os testes precisam usar os novos caminhos em todos os links e imports.
- O empacotamento precisa excluir `dist/`, `.wop/`, `.operacao/`, `.opencode/` e caches.

### Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Perfil e guia divergirem | Link cruzado, ADR e verificação editorial. |
| Imports e Docker quebrarem | Executar testes e smoke por onda; `rg` de caminhos antigos. |
| Exceção virar precedente indiscriminado | Este ADR limita a exceção a `src/Apps` e exige novo ADR para qualquer outra. |
| ScadaBR voltar a ter Java autoral | `rg` de `.java`/`.jsp`, teste de arquitetura e Dockerfile sem `javac`. |
| Artefatos locais entrarem no commit | `.gitignore`, `git ls-files` e allowlist de limpeza. |

## Alternativas consideradas

1. **Manter `Apps/`, `docs/`, `Tests/` e `Infrastructure/` na raiz.**  
   Rejeitada por Douglas: não separa conteúdo autoral de saída/estado e mantém a árvore antiga que o trabalho quer substituir.

2. **Mover apenas as aplicações para `src/`, mantendo `docs/` e `Tests/` na raiz.**  
   Rejeitada: cria uma divisão artificial e obriga caminhos mistos em READMEs, testes e Docker.

3. **Adotar `src/` sem registrar a exceção.**  
   Rejeitada: viola a rastreabilidade do guia e dificulta revisões futuras.

4. **Não usar `src/` e adaptar o guia.**  
   Rejeitada por Douglas: a decisão de layout já foi tomada e o objetivo é manter a árvore canônica intacta, com uma exceção local explícita.

## Conformidade e verificação

- O [perfil](../PERFIL_TRANSLATION.md) mapeia cada caminho canônico para o caminho adotado.
- `src/Tests/Integracao/arquitetura.py` verifica as fronteiras e a ausência de Java autoral/ORM.
- `python -B src/Tests/Entrega/editorial.py` verifica inventário, READMEs e docstrings.
- `docker compose -f src/Docker/compose.yaml config` e o smoke das quatro aplicações verificam a implantação.
- `git ls-files` e `git check-ignore` verificam a higiene de artefatos.

## Referências

- [Guia Vulcan 1.0 — seção 4.1](../Arquitetura.md)
- [Perfil de tradução do TQ-100](../PERFIL_TRANSLATION.md)
- `C:\Users\Douglas\Desktop\Integracao_Jessica` — referência de configuração do ScadaBR com Python.
- `AGENTS.md` — autoridades, contratos e rotina de manutenção do TQ-100.

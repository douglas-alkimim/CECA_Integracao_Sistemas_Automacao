# Perfil de tradução do TQ-100

**Projeto:** Supervisão de nível do tanque TQ-100  
**Perfil:** Vulcan Architecture 1.0 com layout `src/`  
**Linguagem:** Python 3.12  
**Autoridade:** Douglas, com registro no ADR [0001-src-layout](adr/0001-src-layout.md)

## 1. Papel deste perfil

O [guia Vulcan 1.0](Arquitetura.md) define a árvore canônica com `Apps/` na raiz. Este projeto adota `src/` por decisão explícita de Douglas. O perfil declara o mapeamento sem alterar as fronteiras arquiteturais: aplicações, domínios, casos de uso, DTOs, entidades, ferramentas, compositions, boundaries e Contracts continuam com as mesmas responsabilidades e regras de dependência.

Este documento é a referência local para nomes, layout, stack e exceções. O ADR registra as decisões de layout e inicialização. O guia mantém as regras gerais da Vulcan.

## 2. Mapa de layout

| Caminho canônico | Caminho adotado | Observação |
|---|---|---|
| `Apps/` | `src/Apps/` | Exceção registrada neste perfil e no ADR. |
| `docs/` | `src/Docs/` | Documentação autoral, ADRs e perfil. |
| `Tests/` | `src/Tests/` | Testes, fixtures e evidências de ensaio. |
| `Infrastructure/` | `src/Docker/` + `src/Scripts/` | Implantação e operação local. |
| `Config/` | `src/Config/` para YAML e `src/Apps/IhmScadaBR/Config/` para o projeto | Configuração pertence à aplicação que a consome. |
| Dados persistentes | `src/Data/` | SQLite privado do backend. Apenas o README é versionado. |
| `dist/` | `dist/` na raiz | Saída gerada de entrega; não é fonte nem runtime. |

A árvore de produto final é:

```text
src/
  Apps/
  Config/
  Data/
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
| `ServidorModbus` | `LevelPlant` | Física do tanque, mapa Modbus v2, atualização sob demanda e comandos do campo. |
| `Backend` | `Supervision` | Contrato REST, intenções, persistência SQLite e worker serial. |
| `IhmStreamlit` | `Operation` | IHM Streamlit, aquisição por sessão, alarmes e comandos. |
| `IhmScadaBR` | `Operation` | Configuração nativa do ScadaBR e painel JavaScript consumindo REST. |

Conserve os prefixos e nomes estruturais Vulcan, as quatro pastas de aplicação existentes e os identificadores de contrato. Prefira português no comportamento interno. Nomes de processo e de campo permanecem como identificadores do TQ-100: `TQ-100`, `LT-101`, `PT-101`, `LIC-101.SP`, `P-101`, `P-102`, `XV-102`, `HS-100`, `FT-101`, `FT-102`.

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

- A raiz de cada aplicação possui um inicializador explícito. Use `main.py` para Python e `main.js` para o painel ScadaBR. Ele configura o framework e ativa as boundaries. Domínio, drivers e montagem de dependências permanecem nas camadas próprias.
- As boundaries recebem as interações externas. Uma importação de boundary isolada não inicia servidores, não cria sessões e não importa `main`. O FastAPI registra seus roteadores por assunto. O Tomcat continua responsável pelo runtime nativo do ScadaBR.
- A boundary traduz transporte para DTO e chama o caso de uso público; não contém física, persistência ou regra de alarme.
- Contracts pertencem à aplicação que os publica. O servidor é dono do mapa Modbus; o backend é dono do contrato REST.
- Tipo de domínio, biblioteca de driver e conexão pertencem à aplicação que os cria.
- A comunicação entre aplicações usa casos públicos, DTOs neutros e interfaces compartilhadas quando existirem.
- O backend conhece apenas host/porta Modbus, unidade configurável e o mapa publicado; não depende de classes internas do simulador.
- O ScadaBR é runtime Java de terceiro. Não há Java/JSP autoral; configuração, importação e painel são Python/JavaScript.

## 6. Perfil de execução

- Python 3.12 usa `pymodbus` no transporte. O adaptador do servidor decodifica endereço e argumento da PDU para preservar a validação do valor bruto. Somente um acesso válido à memória calcula os períodos transcorridos. Não há comando de avanço.
- O backend FastAPI opera com um worker, uma conexão `sqlite3` por operação, `PRAGMA user_version=2`, verificação de integridade, chave única de intenção, transações de escrita com `BEGIN IMMEDIATE` e rollback. O contrato v2 é público.
- Cada IHM tem uma rede própria com o backend e cadência independente. A terceira rede é interna ao campo. A composição Streamlit usa o período inicial configurado e mantém o estado na sessão. O ScadaBR usa HTTP Retriever e Sender nativos, vistas HTML e Derby privado.
- O número de amostra permite localizar um ponto no histórico. UUID e nomes internos de campo ficam fora das telas. Um alarme sai da lista após reconhecimento e normalização. A [filosofia de operação](Operacao.md) especifica prioridades, qualidade e comandos.

## 7. Evidências

Os [ensaios](../Tests/README.md) verificam o mapa e o contrato REST, a arquitetura, o acesso concorrente, as duas IHMs e a substituição do equipamento. O [aceite](Aceite.md) resume os resultados. A entrega pelo Git inclui a exportação nativa ScadaBR com os endereços padrão. Reexportações locais, bases, capturas e planejamento ficam fora do índice.

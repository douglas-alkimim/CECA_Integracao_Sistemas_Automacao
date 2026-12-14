# Arquitetura do TQ-100 — guia Vulcan aplicado

Este é o guia canônico de arquitetura do trabalho. A primeira parte reproduz o
guia Vulcan 1.0 adotado pelo projeto; a segunda registra a arquitetura concreta
do TQ-100, as autoridades, o mapa Modbus, o contrato REST, o modelo do tanque e
a implantação. O perfil local e o ADR registram as decisões de layout e inicialização do projeto.

- [Perfil de tradução e exceção `src/Apps`](PERFIL_TRANSLATION.md)
- [ADR 0001 — layout `src`](adr/0001-src-layout.md)
- [Operação do TQ-100](Operacao.md)
- [Aceite do TQ-100](Aceite.md)

## Parte I — Guia Vulcan 1.0

## Vulcan Architecture — padrão detalhado para projetos

**Versão do guia:** 1.0  
**Data:** 7 de dezembro de 2026  
**Finalidade:** especificação reutilizável para criar, implementar e revisar projetos segundo a Vulcan Architecture.  
**Escopo:** organização do código, responsabilidades, dependências, contratos, construção de objetos, execução e verificação.

Este documento pode ser copiado para outro repositório e adotado como padrão arquitetural. Ele contém as regras necessárias à adoção; não depende de acesso à skill que lhe deu origem nem ao código do Alkimim Flow.

A arquitetura organiza o sistema em **aplicações**, cada uma com **domínios**, **casos de uso**, **dados**, **ferramentas**, **compositions** e, quando houver exposição externa, **boundaries e Contracts**. O objetivo é tornar explícitos os responsáveis por cada capacidade, os caminhos de comunicação e o lugar em que dependências são construídas.

Este guia especifica como novos projetos devem ser estruturados. Não certifica que todo código de um projeto existente já obedece a todas as regras.

### Sumário

1. [Como adotar e interpretar o padrão](#adocao)
2. [Vocabulário e visão geral](#visao-geral)
3. [Invariantes obrigatórios](#invariantes)
4. [Estrutura física e nomes](#estrutura)
5. [Visibilidade: o significado de público e privado](#visibilidade)
6. [Matriz completa de dependências](#dependencias)
7. [Desenho de aplicações e domínios](#dominios)
8. [DTOs, entidades e value objects](#dados)
9. [Casos de uso e operações em lote](#casos-de-uso)
10. [Interfaces e ferramentas concretas](#ferramentas)
11. [Compositions, construção e singleton](#compositions)
12. [Boundaries e entrada de requisições](#boundaries)
13. [Contracts e integração entre aplicações](#contracts)
14. [Configuração e ciclo de vida](#configuracao)
15. [Persistência, transações e efeitos](#persistencia)
16. [Concorrência, falhas e observabilidade](#operacao)
17. [Autenticação, autorização e isolamento](#seguranca)
18. [Frontend, workers e outros formatos](#formatos)
19. [Perfis de linguagem](#linguagens)
20. [Exemplo executável em Python](#exemplo)
21. [Testes e verificação arquitetural](#verificacao)
22. [Processo de implementação e migração](#processo)
23. [Antipadrões e decisões frequentes](#antipadroes)
24. [Templates para novos projetos](#templates)
25. [Checklist de aceite](#checklist)
26. [Relação com o Alkimim Flow e fontes](#fontes)

<a id="adocao"></a>
### 1. Como adotar e interpretar o padrão

#### 1.1 Força das instruções

| Expressão | Significado |
| --- | --- |
| **DEVE / NÃO DEVE / PROIBIDO** | Regra obrigatória para declarar conformidade com este padrão. |
| **RECOMENDADO / PREFERIR** | Padrão de escolha; uma alternativa coerente pode ser registrada. |
| **PODE** | Possibilidade permitida, sem obrigação de uso. |
| **EXEMPLO** | Ilustração; nomes de domínio, ferramentas, tecnologias e operações devem ser adaptados. |
| **QUANDO APLICÁVEL** | A regra vale quando a capacidade existir: por exemplo, um consumer de fila precisa definir sua política de redelivery. |

As regras de arquitetura são diferentes das escolhas de produto. Python, TypeScript, PostgreSQL, HTTP, filas, React, SaaS, multi-tenancy e execução em containers não são obrigatórios pela Vulcan.

#### 1.2 O que precisa ser decidido em cada projeto

Antes de implementar, registrar:

1. Quais aplicações existem e qual capacidade cada uma fornece.
2. Quais domínios existem dentro de cada aplicação e quem é dono de cada dado.
3. Qual é o grafo permitido de dependências entre domínios.
4. Quais operações são públicas dentro da aplicação e quais são externamente expostas.
5. Quais protocolos e Contracts serão publicados.
6. Qual perfil de linguagem representa componentes, visibilidade e interfaces.
7. Quais compositions concretas montarão os grafos necessários.
8. Quais garantias de consistência, concorrência, falha e segurança são necessárias.
9. Como as regras mais importantes serão verificadas.

Os templates da seção 24 servem como registro dessas decisões. Uma aplicação pequena pode ter um único domínio, uma única composition e uma única boundary.

#### 1.3 Regra de evolução

Uma adaptação de linguagem pode mudar a sintaxe e a organização de arquivos, mas deve preservar responsabilidades, visibilidade e dependências. Alterar um invariante exige registrar explicitamente a divergência e seu impacto; não apresentar uma implementação divergente como integralmente aderente.

Não criar diretórios vazios, interfaces sem consumidor, entidades artificiais ou serviços extras apenas para preencher um desenho.

<a id="visao-geral"></a>
### 2. Vocabulário e visão geral

#### 2.1 Componentes

| Elemento | Responsabilidade | Exemplo |
| --- | --- | --- |
| Aplicação | Unidade de implementação com capacidades próprias e fronteira de integração explícita. | `SalesApi`, `SalesPortal`. |
| Domínio | Área funcional com autoridade sobre regras e dados. | `Customers`, `Orders`, `Inventory`. |
| Caso de uso | Coordenar uma capacidade funcional e decidir o caminho da operação. | Registrar pedido, autorizar consulta, publicar versão. |
| DTO | Transportar entrada ou saída de uma operação por dados neutros. | Pedido de cadastro, resultado de consulta. |
| Entidade | Representar identidade e preservar invariantes de estado. | Um pedido identificado por `order_id`. |
| Value object | Representar um valor e suas invariantes, com igualdade pelo valor. | Quantidade, nome, intervalo, valor monetário. |
| Interface de ferramenta | Definir a capacidade técnica ou de processamento de que o domínio precisa. | Reservar estoque, persistir pedido, projetar uma coleção. |
| Ferramenta concreta | Implementar essa capacidade com bibliotecas, algoritmos ou infraestrutura. | Repositório PostgreSQL, cliente HTTP, projeção de DTOs. |
| Composition | Construir configuração e grafo de objetos e expor os casos de uso públicos necessários. | `Composition_OrderHttp`. |
| Factory de composição | Auxiliar privado de construção do grafo. | Construção do conjunto de ferramentas de pedidos. |
| Boundary | Adaptar um canal externo a operações públicas: entrada, saída e protocolo. | Rota HTTP, comando CLI, consumer de mensagem. |
| Contract | Especificar a comunicação externa publicada pela aplicação fornecedora. | OpenAPI, schema de mensagem, contrato de CLI. |
| Exception | Representar falha com semântica da aplicação e dados neutros. | Conflito de revisão, operação não autorizada. |

#### 2.2 Construção e execução são relações diferentes

No diagrama seguinte, as setas representam **construção e injeção**, não chamadas funcionais:

```mermaid
flowchart TD
    C["Composition concreta"] --> CFG["Configuração interna"]
    C --> T["Ferramentas concretas"]
    C --> UP["Casos de uso privados"]
    C --> U["Casos de uso públicos"]
    T -->|"injetadas por interface"| U
    UP -->|"injetados no próprio domínio"| U
```

Durante a **execução**, o caminho típico é:

```mermaid
sequenceDiagram
    participant Cliente
    participant Boundary
    participant Composition
    participant Caso as Caso de uso público
    participant Modelo as Entidade ou VO
    participant Tool as Ferramenta
    Cliente->>Boundary: Entrada conforme Contract
    Boundary->>Composition: Obter singleton sem argumentos
    Composition-->>Boundary: Casos de uso públicos expostos
    Boundary->>Caso: DTO de entrada
    Caso->>Modelo: Criar ou alterar estado válido
    Caso->>Tool: Solicitar capacidade pela interface
    Tool-->>Caso: Resultado da capacidade
    Caso-->>Boundary: DTO ou valor neutro
    Boundary-->>Cliente: Resposta conforme Contract
```

A composition não participa das decisões de negócio em cada requisição. O caso de uso já possui as dependências de que precisa.

#### 2.3 Três fronteiras diferentes

| Fronteira | O que pode atravessar |
| --- | --- |
| Entre componentes do mesmo domínio | Apenas dependências autorizadas pela matriz da seção 6. |
| Entre domínios da mesma aplicação | Chamadas a casos de uso públicos e os DTOs públicos necessários a essas chamadas. |
| Entre aplicações | Dados e operações de Contracts publicados, pelo canal da boundary fornecedora. |

O fato de dois componentes estarem no mesmo processo, repositório ou pacote não elimina nenhuma dessas fronteiras.

<a id="invariantes"></a>
### 3. Invariantes obrigatórios

Estes identificadores servem para revisões, decisões arquiteturais e critérios de aceite.

| ID | Regra |
| --- | --- |
| APP-01 | Uma aplicação não importa implementações internas de outra. Consome suas capacidades por boundaries e Contracts publicados. |
| APP-02 | O Contract pertence à aplicação fornecedora. Uma aplicação sem exposição externa pode não ter boundary nem Contract. |
| DOM-01 | Um domínio só consome outro domínio por casos de uso públicos e DTOs públicos necessários à chamada. |
| DOM-02 | O grafo entre domínios é acíclico, incluindo dependências de tipos, instâncias injetadas e chamadas indiretas. |
| VIS-01 | Casos de uso na raiz de `UseCases/` são públicos; em subpastas são privados. A diferença é quem pode consumi-los, não quais capacidades podem usar. |
| VIS-02 | Compositions podem construir casos privados e injetá-los em consumidores autorizados do mesmo domínio, mas não expô-los. |
| UC-01 | Dependências entram no construtor do caso de uso. Métodos funcionais recebem e retornam DTOs, primitivos ou coleções de primitivos. |
| UC-02 | Casos de uso não iteram coleções nem utilizam mecanismos equivalentes de repetição funcional. |
| TOOL-01 | Cada ferramenta concreta declara explicitamente as interfaces de capacidade que implementa e tem conformidade verificável. |
| TOOL-02 | Interfaces ficam diretamente na raiz de `Tools/`; implementações ficam em subpastas. Todas as ferramentas são internas ao domínio. |
| TOOL-03 | Ferramentas não conhecem casos de uso, compositions ou boundaries. Podem conhecer DTOs, entidades e VOs públicos do próprio domínio. |
| TOOL-04 | Um módulo de ferramenta concreta contém exatamente uma classe concreta, homônima ao módulo, que implementa explicitamente uma interface `InterTool_*`, e não declara funções de módulo. Classes e dados auxiliares vivem em unidade própria, classificada por responsabilidade. |
| DATA-01 | Entidades preservam identidade e invariantes; VOs preservam invariantes de valor. Nenhum atravessa fronteiras de domínio ou aplicação. |
| DATA-02 | DTOs e Contracts não expõem entidades, VOs, ferramentas, recursos vivos nem tipos privados transitivamente. |
| COMP-01 | Composition é concreta, sem interface própria nem base arquitetural abstrata. Pode herdar uma composition concreta da mesma aplicação, sem ciclos. |
| COMP-02 | Composition cria internamente configuração e dependências, injeta o grafo e expõe como API funcional somente casos de uso públicos. Não executa negócio. |
| COMP-03 | Cada classe concreta de composition é singleton por processo/runtime, com construção e publicação seguras sob concorrência. Seu mecanismo público não recebe argumentos de configuração ou dependências. |
| BND-01 | Boundary obtém a composition pelo mecanismo público e só chama casos públicos expostos por ela. Não constrói casos de uso nem seleciona ferramentas. |
| EXC-01 | Exceptions pertencem à aplicação e transportam dados neutros. Falhas externas são traduzidas na boundary e na ferramenta cliente. |
| CHECK-01 | Aderência deve ser apoiada por evidências proporcionais. Nomes de diretório e buscas textuais isoladas não provam conformidade integral. |

As próximas seções detalham essas regras e suas consequências práticas.

<a id="estrutura"></a>
### 4. Estrutura física e nomes

#### 4.1 Árvore canônica para um projeto novo

```text
projeto/
  Apps/
    SalesApi/
      Contracts/
        Http/
          openapi.v1.yaml
        Events/
          order-created.v1.schema.json
      Exceptions/
        Exception_OrderNotFound.py
        Persistence/
          Exception_ConcurrentWrite.py
      Boundaries/
        Http/
          app.py
          routes_orders.py
        Message/
          order_commands.py
      Composition/
        Composition_OrderHttp.py
        Composition_OrderWorker.py
        Factories/
          Factory_OrderDependencies.py
      Domains/
        Customers/
          UseCases/
            UseCase_CheckCustomerEligibility.py
          DTOs/
            DTO_CustomerEligibilityQuery.py
            DTO_CustomerEligibilityResult.py
          Tools/
            InterTool_CustomerStore.py
            Implementations/
              Tool_PostgresCustomerStore.py
          Entities/
            Entity_Customer.py
        Orders/
          UseCases/
            UseCase_RegisterOrder.py
            UseCase_QueryOrders.py
            Validation/
              UseCase_CheckOrderCustomer.py
          DTOs/
            DTO_RegisterOrder.py
            DTO_OrderSummary.py
            DTO_OrderPage.py
            Validation/
              DTO_OrderValidationState.py
          Tools/
            InterTool_OrderStore.py
            InterTool_OrderProjection.py
            Implementations/
              Tool_PostgresOrderStore.py
              Tool_OrderProjection.py
          Entities/
            Entity_Order.py
          ValueObjects/
            ValueObject_OrderQuantity.py
    SalesPortal/
      Boundaries/
        Browser/
      Composition/
      Domains/
        OrderExperience/
          UseCases/
          DTOs/
          Tools/
            Implementations/
  Config/
    SalesApi/
    SalesPortal/
  Tests/
    Unit/
    Architecture/
    Contract/
    Integration/
    E2E/
  Infrastructure/
  docs/
    architecture.md
    adr/
  README.md
```

A árvore é ilustrativa. Criar apenas categorias com conteúdo real. `Config/`, `Tests/`, `Infrastructure/` e `docs/` são convenções deste padrão de projeto; a arquitetura não exige uma infraestrutura de implantação específica.

`Apps/` fica na raiz do repositório no perfil adotado aqui. Não introduzir `src/Apps/` em novos projetos que adotem esta convenção. O TQ-100 é a exceção local registrada em [PERFIL_TRANSLATION.md](PERFIL_TRANSLATION.md) e no [ADR 0001](adr/0001-src-layout.md): a árvore adota `src/Apps/` sem alterar as fronteiras nem as regras de dependência. Um perfil de linguagem que exija outro layout deve declarar o mapeamento sem mudar as fronteiras.

#### 4.2 Prefixos e unidade de componente

| Categoria | Convenção padrão |
| --- | --- |
| Caso de uso | `UseCase_<Capacidade>` |
| DTO | `DTO_<EntradaOuResultado>` |
| Entidade | `Entity_<Conceito>` |
| Value object | `ValueObject_<Conceito>` |
| Interface de ferramenta | `InterTool_<Capacidade>` |
| Ferramenta concreta | `Tool_<ImplementacaoOuEstrategia>` |
| Exception | `Exception_<Condicao>` |
| Composition | `Composition_<GrupoDeCapacidadesOuCanal>` |
| Factory privada de composition | `Factory_<ParteDoGrafo>` |

No perfil baseado em classes, manter um componente principal por arquivo e nome de arquivo correspondente. Pequenos detalhes privados devem continuar identificáveis e pertencentes à categoria correta.

**Regra de classe única em ferramentas.** O módulo de uma ferramenta concreta e sua classe têm o mesmo nome: `Tool_<ImplementacaoOuEstrategia>` no arquivo `Tool_<ImplementacaoOuEstrategia>.py`. A classe é a única classe concreta declarada no arquivo, implementa explicitamente uma interface `InterTool_<Capacidade>` e não existem funções de módulo nesse arquivo. Rotinas auxiliares são métodos privados da ferramenta ou pertencem a uma unidade própria, classificada como detalhe privado, entidade, value object, DTO ou recurso. Constantes de implementação podem permanecer no arquivo; dados reutilizáveis, observáveis ou distribuídos com o pacote precisam de dono e local próprios.

A regra vale para módulos de ferramenta. Um módulo de modelo, catálogo, runtime emitido ou colaborador privado não se torna ferramenta por estar sob `Tools/Implementations/`; ele deve ser classificado pela responsabilidade real. O perfil concreto deste repositório está em [PERFIL_TRANSLATION.md](PERFIL_TRANSLATION.md).

Boundaries não precisam desses prefixos: podem ser funções decoradas, registradores, módulos, classes ou handlers exigidos pela biblioteca. Contracts seguem o formato do protocolo, como YAML ou JSON Schema.

Evitar nomes sem responsabilidade, como `Manager`, `Helper`, `Utils` ou `Service`, quando escondem a categoria real. Um `Tool_OrderProjection` comunica melhor sua responsabilidade do que um `CommonHelper`.

#### 4.3 Organização equivalente em repositórios existentes

Alguns projetos representam os domínios por `Source/<Dominio>/Public/` e `Internal/`. Isso é uma convenção física diferente e exige mapeamento explícito de permissões.

| Padrão canônico deste guia | Exemplo de equivalente declarado |
| --- | --- |
| `Domains/D/UseCases/` | `Source/D/Public/UseCases/` |
| `Domains/D/UseCases/<Grupo>/` | `Source/D/Internal/UseCases/` |
| `Domains/D/DTOs/` | `Source/D/Public/DTOs/` |
| `Domains/D/Tools/InterTool_X` | `Source/D/Internal/Tools/InterTool_X` |
| `Domains/D/Tools/Implementations/Tool_X` | `Source/D/Internal/Tools/Implementations/Tool_X` |
| `Composition/` | `Compositions/`, se essa equivalência for documentada. |

Não misturar convenções sem um perfil. A palavra `Internal` sozinha não define as permissões; o perfil deve dizer quais componentes estão privados a quem.

<a id="visibilidade"></a>
### 5. Visibilidade: o significado de público e privado

#### 5.1 Público não significa acessível a qualquer consumidor

Há três perguntas separadas:

1. O componente está na superfície pública de sua categoria?
2. A categoria do consumidor pode conhecê-lo segundo a matriz?
3. O consumidor está no domínio ou na aplicação autorizados?

Uma entidade na raiz de `Entities/` é pública **para categorias autorizadas do próprio domínio**. Ela não se torna acessível a outro domínio ou à boundary.

Um caso de uso público pode ser consumido por outro domínio autorizado sem ser exposto por HTTP. Exposição externa é uma escolha adicional da composition e da boundary.

#### 5.2 Tabela de visibilidade

| Categoria | Arquivos na raiz | Arquivos em subpastas |
| --- | --- | --- |
| `UseCases` | Casos públicos do domínio. | Casos privados, consumíveis funcionalmente apenas por casos de uso do mesmo domínio. |
| `DTOs` | DTOs utilizáveis nas assinaturas públicas e pelos consumidores autorizados. | DTOs privados; não entram em assinaturas públicas, ferramentas ou boundaries. |
| `Entities` | Entidades utilizáveis pelas categorias autorizadas do mesmo domínio. | Detalhes privados da própria categoria, encapsulados pela árvore correspondente. |
| `ValueObjects` | VOs utilizáveis pelas categorias autorizadas do mesmo domínio. | Detalhes privados da própria categoria, sem acesso direto por entidade, ferramenta ou caso de uso. |
| `Tools` | Somente interfaces de ferramentas internas ao domínio. | Somente implementações concretas de ferramentas internas ao domínio. |
| `Composition` | Compositions concretas acessíveis às boundaries correspondentes e ao mecanismo de composição. | Factories e auxiliares privados de wiring. |
| `Boundaries` | Componentes de exposição conforme o framework. | Auxiliares privados da boundary; uma URL pública não torna seu módulo uma API de código reutilizável. |
| `Exceptions` | Falhas compartilháveis na aplicação. | Continuam compartilháveis na aplicação, salvo restrição adicional explicitamente documentada. |
| `Contracts` | Artefatos publicados da integração. | Arquivos incluídos na unidade publicada também são públicos; auxiliares não publicados permanecem privados. |

Para entidades e VOs privados, o consumo é permitido pela própria subárvore e pelos ancestrais da mesma categoria que a encapsulam. Não fazer import lateral entre duas árvores privadas nem cruzar categorias para obter um detalhe privado.

#### 5.3 Exceções estruturais que não podem ser esquecidas

- `Tools/Implementations/` não é um nível extra de privacidade: ferramentas já são internas ao domínio. A posição distingue interface de concreta.
- Subpastas de `Exceptions/` não tornam automaticamente uma falha privada.
- Subpastas de Contracts podem ser parte de um único contrato publicado.
- Factories de composition podem construir casos privados; essa permissão de construção não os torna consumíveis pela boundary.
- Testes não justificam promover um componente privado à superfície pública de produção.

#### 5.4 Visibilidade deve ser verificável

Usar exportações explícitas, módulos, convenções de import, regras estáticas e revisão conforme a linguagem. Um nome com underscore ou um diretório chamado `private` não é suficiente se o restante do projeto o importa livremente.

<a id="dependencias"></a>
### 6. Matriz completa de dependências

A matriz vale para imports, anotações de tipos, campos, parâmetros de construtor, retornos, chamadas, callbacks e reexports. Mover um import para dentro de uma função ou substituí-lo por um registro dinâmico não elimina a dependência.

“Tipos neutros” são primitivos e estruturas puras, como datas, decimais e coleções imutáveis, conforme o perfil. Não incluem sessão de banco, request HTTP, cliente de SDK, stream aberto ou recurso com ciclo de vida.

| Consumidor | Pode conhecer | Não pode usar como atalho |
| --- | --- | --- |
| Contract | Outros artefatos do contrato publicado e schemas neutros. | DTO interno importado diretamente, entidade, implementação de aplicação. |
| Exception | Exceptions da aplicação e metadados neutros de falha. | Entidade, ferramenta, conexão ou sessão viva em campos. |
| DTO | Primitivos, estruturas neutras, DTOs permitidos do mesmo domínio, Exceptions para validação estrutural. | Entity, VO, DTO estrangeiro aninhado, ORM ou I/O. |
| Value object | VOs permitidos do mesmo domínio, tipos puros e Exceptions da aplicação. | DTO, entidade, repositório, protocolo ou SDK. |
| Entidade | Entidades e VOs permitidos do mesmo domínio, tipos puros e Exceptions. | DTO, ferramenta, persistência, protocolo ou caso de uso. |
| Interface de ferramenta | Interfaces, entidades públicas, VOs públicos e DTOs públicos do próprio domínio; tipos neutros e Exceptions. | Tipos privados, dados de outro domínio, casos de uso ou classes de driver nas assinaturas funcionais. |
| Ferramenta concreta | Interfaces e ferramentas do próprio domínio, dados públicos permitidos do próprio domínio, bibliotecas técnicas, Exceptions e Contracts externos publicados. | Caso de uso, composition, boundary, repositório de outro domínio ou DTO privado. |
| Caso de uso público ou privado | Casos e DTOs permitidos do próprio domínio; interfaces de ferramentas, entidades e VOs públicos do próprio domínio; casos públicos e DTOs de chamada de outros domínios autorizados; tipos neutros e Exceptions. | Ferramenta concreta, driver, boundary, composition, Entity/VO/Tool de outro domínio. |
| Composition e factory privada | Compositions e auxiliares da mesma aplicação, configuração interna, casos públicos e privados, interfaces e ferramentas concretas; tudo para construir e injetar. | Executar negócio, receber grafo de fora, publicar ferramentas, usar internals de outra aplicação. |
| Boundary e auxiliares | Composition concreta correspondente, casos públicos expostos, DTOs públicos da operação, Exceptions, Contracts da aplicação e bibliotecas de transporte. | Construir casos, consultar banco de negócio, escolher ferramenta, consumir caso não exposto. |
| Outra aplicação | Contract publicado e canal da boundary fornecedora. | Qualquer implementação interna da aplicação fornecedora. |

#### 6.1 Dependências por construção

O fato de a composition conhecer as ferramentas de vários domínios é necessário para montar o grafo. Isso não concede a uma ferramenta de `Orders` permissão para consumir uma ferramenta de `Customers`.

Uma factory privada possui as permissões de construção da composition. Ela não é uma ferramenta de domínio e não recebe um `InterTool_` apenas por criar objetos.

#### 6.2 Dependências transitivas

As proibições também valem para:

- `DTO_Result.items` contendo entidades escondidas dentro de uma lista.
- Um campo `object`, `Any` ou `unknown` que transporta uma sessão de banco.
- Um wrapper de DTO de outro domínio chamado de “snapshot” sem conversão real.
- Uma interface vazia que, em execução, contém uma ferramenta concreta proibida.
- Um callback que permite a uma ferramenta chamar um caso de uso.
- Um barrel/reexport que publica internals de outra aplicação.

Um JSON neutro explicitamente definido em Contract é válido. Um campo arbitrário usado para esconder tipos proibidos não é.

<a id="dominios"></a>
### 7. Desenho de aplicações e domínios

#### 7.1 Como escolher uma aplicação

Agrupar capacidades que tenham implementação e evolução coerentes dentro de uma fronteira. Separar aplicações quando houver necessidade real de integração controlada, ciclo de entrega, isolamento de execução ou responsabilidade distinta.

A Vulcan não determina que cada domínio seja um microserviço. Uma aplicação pode conter vários domínios no mesmo processo. Várias instâncias ou workers da mesma aplicação continuam sendo implantações dela, não novos tipos de aplicação.

#### 7.2 Como escolher um domínio

Um domínio deve ter uma responsabilidade funcional e autoridade identificável. Descrevê-lo em uma frase e listar seus dados e invariantes.

Exemplo:

- `Customers`: decide elegibilidade e mantém cadastro de clientes.
- `Orders`: mantém pedidos e suas transições válidas.
- `Inventory`: mantém disponibilidade e reservas de estoque.
- `Checkout`: coordena a conclusão de uma compra, se essa capacidade exigir autoridade própria.

Não criar domínios chamados `Database`, `Controllers` ou `Helpers` para distribuir categorias técnicas. Essas responsabilidades pertencem às categorias dentro dos domínios adequados.

#### 7.3 Grafo de dependências

Neste guia, **A → B significa que A depende de B**. Manter essa direção documentada em todos os diagramas.

```mermaid
flowchart LR
    Checkout --> Customers
    Checkout --> Orders
    Checkout --> Inventory
    Orders --> Customers
```

Nesse exemplo, `Customers` não pode depender de `Orders`, direta ou indiretamente. A dependência existe mesmo que apenas o DTO de uma operação pública de `Customers` seja usado por `Orders`.

#### 7.4 Comunicação entre domínios

O caso de uso de `Orders` pode receber por construção um caso público de `Customers`, criar o DTO público necessário à chamada e usar o resultado para tomar sua decisão.

O resultado estrangeiro não deve ser incorporado como tipo do modelo público de `Orders`. Converter os dados necessários para primitivos e DTOs próprios antes de entregá-los às ferramentas de `Orders`.

Uma entidade de cliente não atravessa a fronteira. Um identificador de cliente e um resultado neutro de elegibilidade podem atravessá-la.

#### 7.5 Como resolver uma dependência circular

1. Identificar a capacidade que realmente precisa coordenar as duas operações.
2. Reposicionar essa coordenação em um caso de uso de domínio apropriado.
3. Fazer esse coordenador depender das capacidades públicas necessárias.
4. Remover as dependências reversas.
5. Rever a propriedade dos dados e os contratos de lote, se a separação continuar impossível.

Não resolver um ciclo com imports tardios, service locator, event bus genérico em memória, callbacks ou acesso direto às tabelas. Se o ciclo persiste conceitualmente, o desenho do domínio ainda precisa ser revisto.

#### 7.6 Bibliotecas compartilhadas

Uma biblioteca técnica pura pode ser reutilizável, desde que não transporte internals de aplicações nem introduza um domínio de negócio compartilhado implicitamente. O perfil deve registrar o que a biblioteca contém e quem pode importá-la.

Não mover entidades, DTOs de negócio e repositórios para `Shared/` apenas para permitir que todos os domínios os consumam. Compartilhamento técnico não elimina a propriedade funcional dos dados.

<a id="dados"></a>
### 8. DTOs, entidades e value objects

#### 8.1 Como classificar um tipo

| Pergunta | Categoria |
| --- | --- |
| A identidade deve permanecer reconhecível mesmo quando seus atributos mudam? | Entidade. |
| O significado e a igualdade são determinados pelo valor? | Value object. |
| O tipo existe para transportar entrada ou saída de uma capacidade? | DTO. |
| O artefato descreve uma comunicação externa publicada? | Contract. |
| O tipo representa uma condição de falha? | Exception. |

Ter um campo `id` não transforma um DTO em entidade. Ser imutável não transforma automaticamente um DTO em VO.

#### 8.2 DTOs

DTOs devem:

- conter apenas dados neutros e DTOs permitidos do mesmo domínio;
- representar claramente comando, consulta, resultado ou página;
- validar estrutura, presença e formato quando apropriado;
- declarar o significado de ausência, `null`, coleção vazia e campos opcionais;
- ser imutáveis ou tratados como valores de transporte;
- definir representação de datas, dinheiro, bytes e identificadores quando cruzarem um canal.

DTOs não devem consultar banco, autorizar operação, chamar SDK ou executar workflow. Não devem conter Entity, VO, ORM, transaction, file handle, request HTTP ou DTO estrangeiro aninhado.

Um método funcional público deve usar somente DTOs públicos nas suas assinaturas. Um DTO público não pode conter um DTO privado, mesmo dentro de coleção, união, generic ou campo opcional.

Para resultados estruturados em lote, preferir um DTO de página ou relatório que contenha os DTOs próprios e os metadados necessários. Um retorno booleano simples não exige criar um DTO artificial.

#### 8.3 Entidades

A entidade preserva suas invariantes por construção e por operações de mudança de estado. Não permitir que setters arbitrários deixem o modelo inválido.

Exemplos de invariantes:

- um pedido cancelado não pode ser confirmado novamente sem transição prevista;
- uma reserva não pode ter quantidade negativa;
- um documento não pode mudar de proprietário por atribuição direta de campo;
- uma revisão de conteúdo não altera sua identidade ao mudar seu título.

A entidade não sabe como será persistida ou serializada. Não recebe sessão ORM, não chama repository e não importa DTO para produzir sua resposta HTTP.

Entidades podem iterar quando a iteração pertence a uma invariante ou operação do próprio estado. Isso não autoriza colocar paginação, retry ou coordenação de casos de uso dentro delas.

#### 8.4 Value objects

VOs concentram a semântica de um valor. Preferir imutabilidade e criação de novo valor para alterações.

Exemplo: um valor monetário pode ter quantia e moeda, regras de escala e comparação. O DTO correspondente transporta a representação escolhida pelo contrato, como `amount` decimal textual e `currency`, sem exportar a classe do VO.

VO não consulta catálogo externo para validar sua criação. Uma regra que depende de informação externa precisa ser coordenada por caso de uso e capacidade apropriada.

#### 8.5 Onde validar cada coisa

| Validação | Responsável |
| --- | --- |
| JSON válido, header obrigatório, tamanho máximo de body | Boundary. |
| Tipo, presença e formato de um campo de transporte funcional | DTO ou adaptação estrutural da entrada. |
| Valor e estado sempre válidos do conceito | VO ou entidade. |
| Permissão funcional, elegibilidade contextual e sequência da operação | Caso de uso, usando capacidades autorizadas. |
| Restrição concorrente e unicidade efetiva no armazenamento | Ferramenta de persistência e mecanismo do banco, traduzidos para falha da aplicação. |

Uma checagem antecipada de unicidade pode melhorar a mensagem, mas não substitui a garantia atômica no armazenamento quando há concorrência.

#### 8.6 Conversão entre modelos e DTOs

A conversão simples de um único objeto pode ocorrer no caso de uso. Para conversão de coleções, usar uma ferramenta de projeção que declare interface e conheça os DTOs, entidades e VOs públicos do próprio domínio.

Não é obrigatório criar uma camada genérica chamada `Mapper`. Uma projeção é uma capacidade de ferramenta quando a responsabilidade exige isso.

<a id="casos-de-uso"></a>
### 9. Casos de uso e operações em lote

#### 9.1 Responsabilidade e tamanho

Um caso de uso representa uma capacidade coesa. Pode ter vários métodos, como `create`, `read`, `update`, `delete` e `list`, quando compartilham regras, dependências e motivo de mudança.

Não há obrigação de uma classe por endpoint, verbo HTTP ou método. Dividir quando a capacidade deixa de ser coesa ou acumula dependências sem relação funcional.

#### 9.2 Construção e execução

O construtor recebe as dependências autorizadas. Os métodos funcionais recebem dados da operação. Não misturar essas duas categorias.

Exemplo de assinatura conceitual:

```text
UseCase_RegisterOrder(
    eligibility: UseCase_CheckCustomerEligibility,
    store: InterTool_OrderStore,
    ids: InterTool_OrderIdGenerator
)

execute(input: DTO_RegisterOrder) -> DTO_OrderRegistered
```

O caso de uso pode criar entidades, VOs e DTOs próprios. Não pode criar suas ferramentas, buscar a composition, abrir conexão ou importar driver.

#### 9.3 Operações permitidas

- Sequenciar um conjunto finito e explícito de capacidades.
- Tomar decisões com `if`, `match` ou construção equivalente.
- Tratar falhas e selecionar um resultado funcional.
- Chamar entidades e VOs para preservar invariantes.
- Chamar ferramentas por interfaces.
- Chamar casos públicos autorizados de outros domínios.
- Usar execução assíncrona para aguardar capacidades, conforme o perfil.

Essas permissões não autorizam transportar recursos vivos nem criar dependências que a matriz proíbe.

#### 9.4 Iteração é proibida em casos de uso

Não usar nos métodos funcionais públicos, privados ou auxiliares:

- `for`, `while`, `do/while` ou equivalentes;
- comprehensions e generator expressions;
- `map`, `filter`, `reduce`, `forEach` e equivalentes;
- quantificadores que percorrem coleções, como `all`, `any`, `every` ou `some`;
- recursão utilizada para repetir processamento;
- um helper ou função solta que apenas esconda esse processamento;
- um construtor que execute o processamento funcional antes da chamada pública.

Não existe uma exceção genérica chamada “loop funcional”. Repetições pertencem a ferramentas; invariantes que percorrem o estado de uma entidade permanecem na entidade.

#### 9.5 Operação em lote correta

O caso de uso deve escolher a política e solicitar uma operação sobre o conjunto:

```text
execute(input):
    authorization = authorize.execute(input.authority)
    if not authorization.allowed:
        raise Exception_OperationDenied
    result = importer.import_batch(input.batch, input.policy)
    if result.has_blocking_failure:
        return DTO_ImportRejected(result.report_id)
    return DTO_ImportAccepted(result.report_id, result.accepted_count)
```

Esse pseudocódigo pressupõe que `importer` é uma `InterTool_...` do domínio e que seus argumentos são dados autorizados pela matriz. A ferramenta percorre o lote e retorna um relatório com os agregados necessários à decisão.

Antes da implementação, o contrato do lote deve definir:

1. Tamanho máximo e ordenação.
2. Se itens duplicados são permitidos e como são identificados.
3. Se o lote é atômico ou admite sucesso parcial.
4. Quais erros abortam o lote e quais são reportados por item.
5. Como funciona a repetição após timeout ou falha parcial.
6. Quais contagens e indicadores o caso de uso receberá sem precisar iterar.

#### 9.6 Lotes entre domínios

Se `Orders` precisa consultar 100 clientes, deve consumir uma operação pública de conjunto em `Customers`, com resultado apropriado. A ferramenta de `Orders` não pode receber o caso de uso de `Customers` como callback para executá-lo 100 vezes.

Ferramentas de `Orders` também não podem receber DTOs de `Customers`. Se a transformação de uma coleção estrangeira exigir violar a matriz, redesenhar a operação pública do fornecedor para produzir uma projeção neutra adequada ou reposicionar a coordenação. Não esconder essa incompatibilidade em `Any`, serialização genérica ou callback.

#### 9.7 Casos de uso privados

Um caso privado pode consumir um caso público de outro domínio, desde que respeite o mesmo grafo acíclico. Sua privacidade limita quem o chama, não as permissões funcionais de sua categoria.

A composition pode construir esse caso privado e injetá-lo em um caso público do mesmo domínio. Não precisa promovê-lo à raiz para realizar o wiring.

#### 9.8 Estado compartilhado

Não armazenar `current_user`, `current_tenant`, DTO da última requisição ou resultado temporário em atributos de uma instância de caso de uso compartilhada. Manter dados da operação nos argumentos e variáveis locais.

Dependências podem ser atributos. Dados de uma requisição não podem vazar para outra por esses atributos.

<a id="ferramentas"></a>
### 10. Interfaces e ferramentas concretas

#### 10.1 Interface pela capacidade do consumidor

Uma interface deve expressar o que o caso de uso precisa fazer, não reproduzir toda a API do banco ou SDK.

Preferir `reserve_stock`, `save_if_revision_matches` ou `project_page` a uma interface que exponha `execute_sql`, `get_session` e objetos do driver ao caso de uso.

O contrato de uma ferramenta deve definir:

- entradas, resultados e tipos permitidos;
- escopo da operação e autoridade necessária;
- efeitos observáveis;
- condições de falha e Exceptions correspondentes;
- garantias de atomicidade, ordenação, repetição e concorrência, quando relevantes;
- comportamento para resultado ausente, coleção vazia ou capacidade indisponível.

#### 10.2 Implementação explícita

Toda ferramenta concreta deve declarar uma ou mais interfaces que implementa. Coincidência de nomes de métodos não basta como declaração arquitetural.

A declaração explícita e a verificação são duas obrigações diferentes:

1. A declaração mostra qual contrato a implementação assume.
2. O compilador, type checker ou teste verifica os aspectos que consegue observar.
3. Testes de comportamento verificam garantias que as assinaturas não demonstram.

Um comentário dizendo “implementa a interface” não substitui o mecanismo técnico disponível na linguagem.

#### 10.3 Organização

```text
Tools/
  InterTool_OrderStore.py
  InterTool_OrderProjection.py
  Implementations/
    Tool_PostgresOrderStore.py
    Tool_InMemoryOrderStore.py
    Tool_OrderProjection.py
```

O caso de uso importa `InterTool_OrderStore`. A composition importa e escolhe `Tool_PostgresOrderStore` ou outra concreta. Ambas permanecem internas ao domínio.

Uma interface pode ter várias implementações. Uma implementação pode assumir várias interfaces quando houver coesão real, sem formar uma ferramenta universal que acesse todo o sistema.

**Conteúdo do arquivo de ferramenta.** A classe concreta e o arquivo compartilham o nome. Implementações da mesma capacidade em linguagens ou estratégias distintas usam um qualificador: `InterTool_Encoder` é implementada por `Tool_PythonEncoder`, `Tool_JavaEncoder` e `Tool_CEncoder`. O arquivo contém apenas essa classe; `Frontend`, `Lower`, `Emitter`, `Generator` e `Encoder` são detalhes privados e devem virar métodos privados ou unidades próprias, nunca uma segunda classe no mesmo arquivo. A verificação por AST exige uma definição de classe e nenhuma `def` de nível de módulo no arquivo da ferramenta.

#### 10.4 Relações entre ferramentas

Ferramentas do mesmo domínio podem depender umas das outras; preferir injeção por interfaces. A composition escolhe e monta as concretas.

Uma implementação pode criar seus recursos técnicos internos, como cursores e sessões por operação, conforme a configuração que recebeu. Isso é diferente de escolher e construir escondidamente outras capacidades arquiteturais do domínio.

Não inserir um caso de uso, composition ou boundary em uma ferramenta, mesmo por callback ou interface genérica.

#### 10.5 Transformação e processamento

São responsabilidades possíveis de ferramentas:

- persistir e consultar dados;
- executar processamento sobre conjuntos;
- percorrer grafos e pipelines técnicos;
- converter coleções de entidades em DTOs públicos próprios;
- agrupar, ordenar, filtrar e paginar;
- acessar serviços externos;
- aplicar retry técnico conforme política explícita;
- produzir logs, métricas e traces sanitizados;
- administrar cache e recursos por operação.

A presença de um algoritmo em uma ferramenta não autoriza esconder decisões funcionais arbitrárias. O caso de uso escolhe a operação e a política; entidades preservam invariantes; a ferramenta implementa a capacidade contratada.

#### 10.6 Repositories e clientes externos

`Repository`, `Gateway`, `Adapter`, `Mapper` e `Client` descrevem papéis possíveis de uma ferramenta. Não são novas camadas obrigatórias.

Um cliente de outra aplicação pertence ao domínio consumidor, usa o Contract publicado e converte dados e falhas para os modelos permitidos do próprio domínio. Ele não importa o código da boundary fornecedora.

<a id="compositions"></a>
### 11. Compositions, construção e singleton

#### 11.1 Responsabilidade exclusiva

A composition é o ponto de montagem do grafo. Ela deve:

1. Obter e validar sua configuração internamente.
2. Selecionar implementações concretas.
3. Construir ferramentas e recursos necessários.
4. Construir casos de uso privados e públicos.
5. Injetar cada dependência apenas em consumidores permitidos.
6. Publicar a instância somente quando a construção estiver completa.
7. Expor apenas os casos de uso públicos necessários à sua superfície funcional.
8. Integrar a liberação de recursos ao lifecycle apropriado, quando houver recursos a liberar.

Não chamar métodos funcionais de casos de uso durante a construção. Popular dados de negócio, processar pedidos ou disparar notificações não são operações de wiring. Inicializações técnicas necessárias precisam de lifecycle e falhas explícitos.

#### 11.2 Ausência de injeção externa

O mecanismo público da composition deve ser sem argumentos de configuração ou dependências:

```text
Permitido:
    Composition_OrderHttp.instance()

Proibido:
    Composition_OrderHttp.instance(repository)
    Composition_OrderHttp.instance(settings)
    Composition_OrderHttp.instance(container)
    Composition_OrderHttp.instance(factory)
```

Os demais componentes recebem suas dependências por construção. A composition é a exceção: ela própria cria configuração e grafo.

Parâmetros externos comuns, como endereço do banco e limites, podem ser lidos internamente por uma configuração tipada. Trocar o desenho do grafo ou selecionar outro conjunto de implementações exige outra classe concreta; não usar uma flag pública `test_mode` para transformar a mesma classe em várias compositions.

#### 11.3 Superfície funcional

Exemplo permitido:

```text
Composition_OrderHttp
  orders: UseCase_RegisterOrder
  queries: UseCase_QueryOrders
```

Exemplos proibidos de atributos públicos funcionais:

```text
composition.repository
composition.database_session
composition.provider_client
composition.private_validation_case
composition.container.resolve(...)
composition.run_business_workflow(...)
```

Métodos estritamente técnicos, como obter a instância e encerrar recursos, podem existir. Eles não podem funcionar como fachada para executar negócio.

Um caso público utilizado apenas por outro domínio pode permanecer fora da API da composition. Público no domínio e exposto pela composition são decisões diferentes.

#### 11.4 Singleton obrigatório

Cada classe concreta possui uma única instância por processo/runtime. Chamadas repetidas devem devolver a mesma identidade **sem reconstruir dependências ou repetir a inicialização**.

Requisitos de implementação:

| Aspecto | Garantia necessária |
| --- | --- |
| Concorrência de construção | Duas chamadas simultâneas não criam e publicam dois grafos. |
| Publicação | Nenhum consumidor recebe objeto parcialmente inicializado. |
| Falha | Uma construção que falha não deixa uma instância parcial reutilizável; recursos já abertos são tratados. |
| Reentrada e ciclos | Não mascarar ciclo de construção publicando antecipadamente o objeto. |
| Inicialização repetida | O mecanismo público não executa wiring novamente ao reutilizar a instância. |
| Herança | Cada classe concreta mantém seu próprio slot; a filha não recebe a instância da base. |
| Múltiplos processos | Cada processo/worker tem sua própria instância local. |
| Runtime assíncrono | A sincronização respeita o event loop; lock bloqueante não atravessa `await`. |
| Afinidade de recurso | Sessões e clientes são usados no escopo de thread/event loop para o qual foram criados. |

Um cache de função não é, por si só, uma demonstração de construção única. O perfil deve verificar as garantias efetivas do mecanismo escolhido.

#### 11.5 Construção segura não significa uso concorrente seguro

A trava da composition protege a criação do grafo. Ela não torna automaticamente seguro o repositório ou cliente mantido dentro dele.

Cada dependência compartilhada precisa declarar sua estratégia: ausência de estado mutável, pool, lock localizado, recurso por operação ou outro mecanismo apropriado. Não manter request ou usuário atual em objetos compartilhados.

Entidades devem pertencer às operações ou modelos sob responsabilidade explícita. Não guardar uma entidade mutável da requisição na composition.

#### 11.6 Granularidade

Uma composition pode atender um grupo coeso de rotas, uma boundary ou várias boundaries com a mesma necessidade. Não é obrigatória uma por endpoint nem uma única para toda a aplicação.

Exemplos de separação justificável:

- HTTP administrativo e worker de processamento possuem recursos e casos expostos diferentes.
- API de consulta e ferramenta operacional têm necessidades distintas de lifecycle.
- Execução em memória para testes e execução persistente precisam de grafos concretos diferentes.

A separação deve refletir capacidades e construção, não criar classes vazias por convenção.

#### 11.7 Factories privadas

Factories em `Composition/Factories/` podem receber dados internos de configuração e dependências já construídas para auxiliar o wiring. Elas só são chamadas pelo mecanismo de composição.

A boundary não importa essas factories. Elas não recebem uma interface arquitetural obrigatória e não são ferramentas de domínio.

#### 11.8 Herança entre compositions

É permitido herdar de outra composition **concreta**, diretamente construível e da mesma aplicação. Não criar `InterComposition`, uma composition abstrata ou uma base arquitetural abstrata obrigatória.

Verificar que:

- o grafo de herança e construção continua acíclico;
- a API herdada contém somente casos públicos;
- a boundary não ganha acesso indevido por herança;
- cada tipo concreto preserva seu singleton e sua configuração;
- a classe derivada não altera silenciosamente a semântica de uma capacidade herdada.

Herança é opcional. Factories privadas podem compartilhar wiring quando isso for mais claro.

#### 11.9 Compositions de teste

Uma composition de teste deve ser outra classe concreta singleton, que cria internamente seus fakes e stores. Não substituir dependências dentro do singleton de produção nem introduzir injeção externa nele para facilitar testes.

Testes unitários de um caso de uso podem instanciá-lo diretamente com fakes por construtor. A proibição de injeção externa aplica-se à composition, não aos componentes que ela normalmente constrói.

Evitar reset global entre testes concorrentes. Isolar os cenários por dados, processos ou grafos de teste apropriados.

<a id="boundaries"></a>
### 12. Boundaries e entrada de requisições

#### 12.1 Formato

A boundary usa o mecanismo natural do canal: rota, handler, módulo, comando, consumer, componente de UI ou registrador. Não precisa ser uma classe chamada `Boundary_*`.

A boundary obtém a composition concreta pelo mecanismo público sem argumentos. Pode fazê-lo no registro, no lifecycle ou no handler, desde que preserve as garantias de inicialização e escopo.

#### 12.2 Sequência típica

1. Receber o envelope do canal.
2. Verificar estrutura e limites de transporte.
3. Verificar mecanismos do canal, como assinatura do envelope, quando aplicáveis.
4. Converter a entrada em DTO público da operação.
5. Chamar o caso público exposto responsável por coordenar a capacidade.
6. Traduzir resultado ou Exception para o Contract externo.
7. Registrar diagnóstico de transporte sem vazar dados sensíveis.

Preferir uma chamada coordenadora por operação externa. Se a rota precisa encadear várias decisões funcionais, mover essa coordenação para um caso de uso apropriado.

#### 12.3 O que a boundary não faz

- Escolher repository, provider ou estratégia funcional.
- Abrir sessão de banco para executar regra de negócio.
- Consultar dados privados de domínio.
- Instanciar caso de uso ou ferramenta.
- Acessar caso privado ou caso público não exposto pela composition.
- Decidir autorização funcional ou elegibilidade.
- Implementar retry funcional ou coordenar um workflow.
- Reutilizar diretamente implementações internas de outra aplicação.

Serialização de uma coleção na resposta é transporte e pode iterar. Isso não autoriza filtrar itens por regra de autorização dentro da boundary.

#### 12.4 Recursos técnicos de exposição

Roteamento, CORS, limites de body, parsing de headers, liveness e entrega de arquivos estáticos podem pertencer à boundary quando forem mecanismos técnicos de exposição.

Readiness que depende de capacidades ou estado funcional deve consumir uma operação pública apropriada. Não transformar uma rota de saúde em um acesso irrestrito aos internals.

<a id="contracts"></a>
### 13. Contracts e integração entre aplicações

#### 13.1 Propriedade e publicação

Manter a fonte em `Apps/<AplicacaoFornecedora>/Contracts/`. A aplicação fornecedora define as operações que publica e a política de evolução.

Consumidores podem usar artefatos publicados ou clientes gerados. Um cliente gerado é um adapter de Contract; não dá permissão para importar entidades, casos de uso ou DTOs internos da aplicação fornecedora.

#### 13.2 Conteúdo mínimo por operação

| Item | O que especificar |
| --- | --- |
| Identidade | Nome, finalidade, canal, versão ou mecanismo de evolução. |
| Entrada | Campos, tipos, formatos, obrigatoriedade, limites e exemplos válidos. |
| Autoridade | Origem confiável da identidade, permissões e escopo do recurso. |
| Saída | Campos, ordenação, paginação, ausência, nulidade e redaction. |
| Efeitos | O que pode ser alterado e quando o resultado passa a ser observável. |
| Falhas | Códigos estáveis, significado e possibilidade de repetição. |
| Concorrência | Revisão, compare-and-set, ETag ou regra equivalente, se necessário. |
| Idempotência | Escopo da chave, janela, conflito, replay e tratamento de timeout, se suportados. |
| Operações longas | Timeout, estado de job, consulta, cancelamento e conclusão. |
| Compatibilidade | Mudanças toleradas, rejeitadas e procedimento de migração. |

Nem toda operação precisa de todos os mecanismos; a ausência de uma garantia deve ser explícita quando o consumidor poderia presumir que ela existe.

#### 13.3 Formatos de Contract

| Canal | Exemplos de artefatos |
| --- | --- |
| HTTP | OpenAPI, schemas de request/response, autenticação do canal e catálogo de erros. |
| Mensagens | Schemas de eventos/comandos, envelope, identidade, versão e garantias de entrega. |
| RPC | Operações e mensagens declarativas do protocolo escolhido. |
| CLI | Comandos, argumentos, opções, stdin/stdout/stderr, códigos de saída e modo não interativo. |
| Integração local | Contrato explícito de chamada e dados neutros, por um mecanismo controlado de boundary. |

Uma aplicação sem exposição não precisa inventar um Contract. Um DTO interno não deve ser renomeado como Contract para justificar seu compartilhamento.

#### 13.4 Fluxo entre aplicações

```mermaid
flowchart LR
    UC["Caso de uso da aplicação A"] --> I["Interface de cliente em A"]
    I -.->|"implementada por"| T["Ferramenta cliente em A"]
    T -->|"dados do Contract publicado por B"| B["Boundary da aplicação B"]
    B --> C["Caso público exposto por B"]
```

A ferramenta de A traduz seus DTOs para o Contract de B e converte o resultado para dados próprios. B valida seu envelope e chama sua própria capacidade.

Aplicações podem trocar eventos em ambas as direções. Isso não permite imports recíprocos de implementação. A semântica do protocolo precisa evitar loops de eventos, deadlocks e acoplamento de disponibilidade não planejado.

#### 13.5 Evolução

O padrão não impõe uma política universal de versionamento. Cada Contract deve declarar como evolui.

Recomendações:

- tratar remoções, renomeações e mudanças de semântica como potencialmente incompatíveis;
- avaliar campos obrigatórios novos e mudanças em enums perante consumidores existentes;
- manter exemplos e testes de compatibilidade;
- declarar período de coexistência quando houver rollout distribuído;
- publicar descontinuação e migração quando necessárias.

Compatibilidade de schema não prova compatibilidade de comportamento. Mudar ordenação, atomicidade, códigos de falha ou significado de uma confirmação também pode quebrar consumidores.

<a id="configuracao"></a>
### 14. Configuração e ciclo de vida

#### 14.1 Configuração tipada

A composition cria sua configuração internamente usando as fontes aprovadas pelo projeto: ambiente, arquivos, cofre ou outro mecanismo.

A configuração deve declarar tipos, obrigatoriedade, valores padrão, limites e ambientes permitidos. As ferramentas recebem apenas a configuração necessária à sua capacidade.

Não espalhar leitura de variáveis de ambiente pelos casos de uso. Uma regra funcional configurável deve chegar à operação por uma capacidade ou modelo explícito, sem dependência oculta de ambiente.

#### 14.2 Valores de ambiente e forma do grafo

Trocar a URL do mesmo banco entre homologação e produção pode ser parametrização do mesmo grafo. Trocar banco real por memória, remover autorização ou selecionar outro workflow representa mudança de composição e exige classe concreta correspondente.

O projeto deve documentar quais parâmetros variam dentro do perfil e quais exigem outro grafo. Não oferecer uma composition diferente por tenant na mesma classe: configurações por operação precisam ser modeladas como dados e capacidades do domínio.

#### 14.3 Startup e shutdown

```mermaid
flowchart TD
    Start["Início"] --> Config["Ler e validar configuração"]
    Config --> Build["Construir recursos e dependências"]
    Build --> Check["Concluir inicialização técnica"]
    Check --> Publish["Publicar singleton completo"]
    Publish --> Serve["Atender operações"]
    Serve --> Drain["Parar admissão e drenar trabalho"]
    Drain --> Close["Liberar recursos no lifecycle"]
    Config -->|"falha"| Fail["Falhar sem publicar instância parcial"]
    Build -->|"falha"| Fail
    Check -->|"falha"| Fail
```

Quando a construção abre recursos, prever sua liberação se uma etapa posterior falhar. O exemplo simples da seção 20 não abre recursos externos; projetos reais devem definir essa parte do lifecycle.

A boundary aciona o encerramento técnico apropriado sem receber conexões para fechar uma a uma. Não implementar reinício de grafo por substituição silenciosa do singleton ativo.

#### 14.4 Estado de operação

Dados de requisição permanecem nos DTOs e variáveis locais. Recursos transitórios são adquiridos e liberados pelas ferramentas no escopo adequado.

Um recurso que exige um event loop específico não pode ser reutilizado por outro loop apenas porque está dentro de um singleton. O perfil de execução deve alinhar esses ciclos de vida.

<a id="persistencia"></a>
### 15. Persistência, transações e efeitos

#### 15.1 Propriedade dos dados

Cada domínio deve ter propriedade lógica explícita sobre sua persistência: schema, namespace, coleção, prefixo ou banco, conforme a tecnologia.

Separação física é recomendável quando traz isolamento útil, mas não é obrigatória em todos os sistemas. O requisito central é que um domínio não acesse os dados privados de outro diretamente.

Um `JOIN` implementado em uma ferramenta de `Orders` sobre tabelas privadas de `Customers` continua sendo acesso indevido, mesmo que ambos usem o mesmo banco.

#### 15.2 Projeções

Um domínio pode manter uma projeção própria obtida por capacidades públicas ou Contracts. Deve declarar fonte, atualização, atraso aceitável, reconciliação e comportamento em inconsistência.

Uma tabela compartilhada exige governança e contrato explícitos. Não usá-la para tornar informalmente públicos todos os dados privados.

#### 15.3 Transações

Transações e sessões pertencem às ferramentas. O caso de uso solicita uma capacidade cuja atomicidade seja explícita, como `save_with_outbox` ou `reserve_if_available`.

Não retornar uma sessão ORM ao caso de uso para que ele controle a transação. Também não passar um callback de caso de uso para uma ferramenta transacional.

Quando um requisito exige atomicidade sobre várias alterações, projetar a capacidade apropriada e sua propriedade. Uma sequência de chamadas a duas ferramentas não é automaticamente atômica.

#### 15.4 Operações entre domínios ou aplicações

Uma transação distribuída não surge da organização de pastas. O contrato precisa definir o comportamento diante de sucesso parcial.

Quando houver efeitos distribuídos, registrar o protocolo necessário: confirmação, compensação, outbox/inbox, retomada ou outro mecanismo. Essas são escolhas de implementação, não camadas obrigatórias da Vulcan.

A coordenação funcional permanece em casos de uso autorizados. Ferramentas implementam os mecanismos técnicos sem chamar casos de uso por inversão de dependência.

#### 15.5 Idempotência

Quando uma operação prometer idempotência, definir pelo menos:

- escopo da chave: aplicação, autoridade, operação e recurso;
- como distinguir repetição do mesmo pedido de conflito de conteúdo;
- como reservar a operação atomicamente;
- resposta quando a execução ainda está em andamento;
- quais resultados ficam disponíveis para replay;
- retenção e comportamento após expiração;
- o que ocorre se o efeito externo acontecer e a confirmação local falhar.

O caso de uso coordena a semântica. Ferramentas implementam armazenamento, reserva e repetição. Um cache local não garante deduplicação entre processos.

#### 15.6 Migrações de dados

Manter migrações sob responsabilidade do domínio ou infraestrutura correspondente, com procedimento explícito de execução e compatibilidade.

Não executar migração destrutiva em toda chamada ao singleton. Em ambientes com várias versões simultâneas, definir como schemas e consumidores coexistem e como recuperar uma migração mal-sucedida.

<a id="operacao"></a>
### 16. Concorrência, falhas e observabilidade

#### 16.1 Concorrência

Quando houver escrita concorrente, a capacidade deve declarar sua estratégia: versão, compare-and-set, lock adequado, serialização ou mecanismo equivalente.

Um lock em memória protege apenas seu escopo local. Não afirmar que ele coordena processos ou instâncias distintas. A garantia deve existir no mecanismo que efetivamente arbitra as escritas.

Quando o domínio recebe uma revisão esperada, o resultado deve distinguir sucesso de conflito. A boundary traduz essa falha para o protocolo publicado.

#### 16.2 Exceptions e tradução de falhas

Exceptions pertencem à aplicação. Podem ser organizadas por família e utilizadas por seus componentes conforme a matriz.

Uma ferramenta traduz falhas de driver ou serviço externo para uma semântica apropriada à aplicação. A boundary traduz essa semântica para o Contract externo.

Exemplo de cadeia:

```text
Violação de revisão no armazenamento
  -> Exception_ConcurrentWrite da aplicação
  -> erro de conflito previsto no Contract HTTP
```

Manter diagnóstico interno suficiente sem serializar objetos do driver, stack trace, secret ou entidade privada na resposta pública. Códigos de erro devem ter significado estável no contrato.

#### 16.3 Retry, timeout e cancelamento

Retry técnico pertence a ferramentas e exige classificação de falha, orçamento, limite de tentativas e deadline quando relevantes. Não repetir uma operação de efeito externo sem conhecer sua semântica de repetição.

O caso de uso decide o que a falha significa para a operação. O consumidor precisa saber se um timeout implica ausência de efeito, efeito desconhecido ou operação ainda em andamento.

Quando houver cancelamento, definir se ele apenas interrompe a espera, impede trabalho ainda não iniciado ou produz uma transição funcional. Não prometer desfazer efeitos já confirmados sem mecanismo correspondente.

#### 16.4 Observabilidade

Ferramentas implementam emissão e armazenamento de telemetria; boundaries podem instrumentar transporte. Casos de uso podem solicitar telemetria por interfaces próprias quando a operação exigir eventos funcionais explícitos.

Recomendações para serviços operados:

- correlation/request ID neutro;
- nomes de operação e códigos de falha estáveis;
- duração, tentativas e resultado sanitizado;
- redaction de credenciais e dados sensíveis;
- limites de cardinalidade e retenção;
- distinção entre evento de negócio, auditoria e log técnico.

Não obrigar todos os componentes a depender de um logger global. Não transportar contexto técnico vivo dentro de DTO funcional para facilitar logging.

<a id="seguranca"></a>
### 17. Autenticação, autorização e isolamento

#### 17.1 Canal e decisão funcional

A boundary pode tratar autenticação técnica do canal, como validar o envelope recebido. A decisão funcional de quem pode executar qual ação pertence ao caso de uso e às capacidades autorizadas que ele consome.

Se existir um domínio de identidade, outros domínios só o consomem por casos públicos. Não compartilhar sua ferramenta de autenticação diretamente entre domínios.

#### 17.2 Contexto de autoridade

Identidade, organização, workspace e escopos devem ser derivados de uma origem confiável definida no Contract. Um identificador fornecido no body não prova autoridade sobre o recurso.

O contexto autorizado pode ser transportado como DTO neutro e convertido para o modelo do domínio consumidor. Não incorporar DTO de identidade como campo de todos os DTOs de outros domínios.

Um nome como `DTO_AuthorizedContext` não torna uma estrutura não confiável automaticamente autorizada. O projeto precisa definir onde ela é emitida, validada e consumida.

#### 17.3 Multi-tenancy, quando existir

Multi-tenancy é decisão de produto. Quando adotada, aplicar a autoridade a consulta, escrita, cache, fila, storage, idempotência e telemetria conforme o modelo de isolamento.

Não guardar o tenant atual na composition singleton. O escopo deve acompanhar a operação por dados ou mecanismos internos seguros da capacidade.

Data plane dedicado por organização é uma escolha do Alkimim Flow P1; não é uma obrigação universal da Vulcan.

#### 17.4 Segredos

Configuração e ferramentas devem limitar acesso ao material de segredo. Não colocá-lo em DTOs de saída, Exceptions públicas, logs ou propriedades públicas da composition.

Credenciais de entrada podem existir transitoriamente no DTO necessário à autenticação, com representação redigida e ciclo de vida apropriado. O resultado de autenticação deve conter a autoridade necessária, não o segredo original.

<a id="formatos"></a>
### 18. Frontend, workers e outros formatos

#### 18.1 Aplicação web

Um frontend que possui suas próprias capacidades é uma aplicação consumidora. Ele integra com o backend por Contracts publicados, não por imports de DTOs internos do servidor.

Organização possível:

```text
Apps/CustomerPortal/
  Boundaries/Browser/             componentes, páginas, rotas e eventos de UI
  Composition/                   grafo da experiência
  Domains/CustomerExperience/
    UseCases/                    jornadas e coordenação funcional
    DTOs/                        estado e resultados neutros da experiência
    Tools/                       interfaces de API, storage ou outras capacidades
      Implementations/           clientes HTTP e adapters de browser
```

A UI converte eventos em DTOs, chama capacidades expostas e renderiza resultados. A ferramenta cliente encapsula `fetch` ou o SDK. Não espalhar chamadas diretas de API nos componentes de uma experiência que adota esse perfil.

Estado visual local, foco, animação e layout pertencem à UI. Decisões funcionais compartilhadas, autorização e coordenação de uma jornada não devem depender do componente visual em que foram implementadas.

O DOM não precisa ser tratado como uma API de negócio. Gerenciar foco ou renderizar uma coleção é comportamento de apresentação; consultar dados de negócio por HTTP é uma capacidade de ferramenta.

#### 18.2 Estado e SSR

Store de sessão ou estado de cliente deve respeitar seu escopo. Não usar um singleton de processo do servidor para guardar a sessão de vários usuários.

Em SSR, separar dados por requisição das dependências compartilhadas. No browser, cada contexto de runtime possui seu próprio grafo; isso não cria compartilhamento de memória com outras abas ou com o servidor.

#### 18.3 Workers e consumidores de mensagens

O consumer é uma boundary. Ele valida envelope, versão, autoridade e limites aplicáveis, converte a mensagem e chama um caso público exposto.

O projeto deve definir ack, redelivery, deduplicação, timeout, dead-letter e ordenação quando forem relevantes. Esses mecanismos precisam corresponder ao contrato de falhas da operação.

O loop de recepção mantido pelo framework ou worker não viola UC-02; ele está fora dos casos de uso. Não mover a recepção contínua para um caso de uso com `while` infinito.

#### 18.4 CLI e tarefas agendadas

A CLI converte argumentos em DTOs e traduz resultados em saída e código de retorno. Uma execução agendada adapta o disparo para uma operação pública.

Ambas usam a composition correspondente, sem construir repositórios diretamente. Regras de negócio reutilizadas entre CLI e HTTP pertencem aos mesmos casos de uso apropriados.

#### 18.5 Aplicação sem boundary

Uma unidade ainda sem consumidor externo pode conter somente domínios e composition. Testes e harnesses internos podem utilizá-la.

Se outra aplicação precisar consumir sua capacidade, definir Contract e boundary apropriados. A ausência de boundary não concede acesso aos seus internals.

<a id="linguagens"></a>
### 19. Perfis de linguagem

#### 19.1 O que o perfil deve registrar

- Linguagem e versão suportadas pelo projeto.
- Unidade de componente: classe/arquivo, módulo, pacote ou equivalente.
- Convenção de nomes e mapeamento da árvore canônica.
- Mecanismo de exportação e controle de visibilidade.
- Representação de DTOs, Exceptions, valores e nulidade.
- Declaração explícita de conformidade ferramenta–interface.
- Verificação estática e testes de contrato.
- Implementação de singleton, concorrência e lifecycle.

#### 19.2 Mecanismos por linguagem

| Linguagem | Exemplo de declaração explícita | Verificação complementar |
| --- | --- | --- |
| Python | Ferramenta herda uma ABC explícita ou declara vínculo equivalente com Protocol no perfil. | Type checker de assinaturas e testes; ABC isolada não prova semântica nem todas as assinaturas. |
| TypeScript | `class Tool_X implements InterTool_X`. | Compilação com verificações estritas e testes do comportamento. |
| Java | `class Tool_X implements InterTool_X`. | Compilador e testes. |
| C# | `class Tool_X : InterTool_X`. | Compilador e testes. |
| Go | Interface e asserção explícita, como `var _ InterTool_X = (*Tool_X)(nil)`. | Compilação e testes. |
| Rust | Trait e `impl InterTool_X for Tool_X`. | Compilador e testes; representar singleton e lifecycle de acordo com os tipos do runtime. |
| C | Tabela tipada de funções e associação explícita da implementação ao contrato. | Compilador, verificações disponíveis e testes. |

A exigência arquitetural é vínculo explícito, não herança de implementação em toda linguagem.

#### 19.3 Cuidados em Python

Preferir tipos explícitos e DTOs tratados como valores. Convenções de diretório e underscore precisam ser acompanhadas por revisão ou verificações de imports.

Uma ABC impede instanciar uma concreta que deixou métodos abstratos sem implementação, mas não valida sozinha todas as compatibilidades de tipos. Completar a verificação com o mecanismo estático adotado e evidência de comportamento.

O singleton deve controlar criação e publicação. Evitar depender apenas de cache de função. Se houver inicialização assíncrona, escolher sincronização compatível em vez de estender um lock bloqueante sobre `await`.

#### 19.4 Cuidados em TypeScript

Declarar `implements`, mesmo quando a tipagem estrutural aceitaria a ferramenta sem isso. Usar `import type` não elimina a dependência arquitetural entre domínios.

DTOs podem ser tipos, interfaces ou classes conforme o perfil; isso não cria uma obrigação de classe artificial. A neutralidade dos dados continua obrigatória.

Em inicialização assíncrona da composition, chamadas concorrentes devem aguardar a mesma inicialização sem observar um grafo parcial. Definir como a tentativa que falha libera recursos e permite o comportamento posterior previsto.

#### 19.5 Adaptações não autorizadas pelo perfil

Nenhuma convenção de linguagem autoriza ciclos entre domínios, imports internos entre aplicações, ferramenta concreta em caso de uso, Entity/VO em DTO ou iteração funcional em caso de uso.

<a id="exemplo"></a>
### 20. Exemplo executável em Python

#### 20.1 Escopo do exemplo

Este recorte implementa cadastro e listagem de pessoas em memória, usando apenas a biblioteca padrão do Python. Cada bloco identificado por caminho representa um arquivo distinto. Os arquivos são exemplos dentro deste guia; não foram adicionados como aplicação ao repositório.

O exemplo demonstra o fluxo até handlers neutros de HTTP, sem iniciar servidor. O registro desses handlers no framework escolhido fica na boundary. Não inclui autenticação, persistência após reinício, paginação por cursor ou operação distribuída.

As dependências de pacote podem ser resolvidas por namespace packages ou pelos arquivos `__init__.py` apropriados ao perfil. Execute a partir da raiz que contém `Apps/`.

A classe `Composition_PeopleInMemory` é concreta e intencionalmente não extensível no perfil do exemplo. Sua estratégia de singleton não deve ser copiada para uma hierarquia de herança sem implementar slots por tipo concreto.

#### 20.2 Contract textual do recorte

Arquivo de Contract: `Apps/AgendaApi/Contracts/Http/people.v1.md`.

| Operação | Entrada | Sucesso | Falhas previstas |
| --- | --- | --- | --- |
| `POST /people` | Objeto JSON com exatamente o campo textual `name`. | `201`, objeto com `id` textual gerado e `name` normalizado. | `422 invalid_input` para estrutura ou nome inválido; `409 person_conflict` para colisão de identidade na gravação. |
| `GET /people?limit=N` | `limit` inteiro entre 1 e 100; padrão 20. | `200`, objeto com `items` e `returned_count`; ordem de inserção. | `400 invalid_query` para limite inválido. |

Regras de valor: remover espaços das extremidades do nome; o resultado deve ter de 1 a 120 caracteres. O nome não é único. `id` é opaco para o consumidor. Uma listagem vazia retorna `items: []` e `returned_count: 0`. O limite controla os primeiros resultados; não existe cursor neste recorte.

Erros previstos contêm `code`; a resposta `invalid_input` também contém `message`. Falhas técnicas inesperadas devem ser traduzidas pelo framework para um erro interno sanitizado. Nenhuma operação promete idempotência entre chamadas; repetir o cadastro pode criar outra pessoa.

#### 20.3 Exceptions da aplicação

`Apps/AgendaApi/Exceptions/Exception_InvalidInput.py`

<!-- exemplo-executavel: Apps/AgendaApi/Exceptions/Exception_InvalidInput.py -->
```python
class Exception_InvalidInput(Exception):
    """Dados de entrada não atendem ao contrato ou às invariantes."""
```

`Apps/AgendaApi/Exceptions/Exception_PersonConflict.py`

<!-- exemplo-executavel: Apps/AgendaApi/Exceptions/Exception_PersonConflict.py -->
```python
class Exception_PersonConflict(Exception):
    """Já existe uma pessoa com a identidade que seria gravada."""
```

#### 20.4 Valor e entidade

`Apps/AgendaApi/Domains/People/ValueObjects/ValueObject_PersonName.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/ValueObjects/ValueObject_PersonName.py -->
```python
from dataclasses import dataclass

from Apps.AgendaApi.Exceptions.Exception_InvalidInput import Exception_InvalidInput


@dataclass(frozen=True)
class ValueObject_PersonName:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise Exception_InvalidInput("name must be text")
        normalized = self.value.strip()
        if not normalized or len(normalized) > 120:
            raise Exception_InvalidInput("name must have 1 to 120 characters")
        object.__setattr__(self, "value", normalized)
```

`Apps/AgendaApi/Domains/People/Entities/Entity_Person.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Entities/Entity_Person.py -->
```python
from Apps.AgendaApi.Domains.People.ValueObjects.ValueObject_PersonName import (
    ValueObject_PersonName,
)
from Apps.AgendaApi.Exceptions.Exception_InvalidInput import Exception_InvalidInput


class Entity_Person:
    def __init__(self, person_id: str, name: str) -> None:
        if not person_id:
            raise Exception_InvalidInput("person_id is required")
        self._person_id = person_id
        self._name = ValueObject_PersonName(name)

    @property
    def person_id(self) -> str:
        return self._person_id

    @property
    def name(self) -> ValueObject_PersonName:
        return self._name

    def rename(self, name: str) -> None:
        self._name = ValueObject_PersonName(name)
```

A entidade mantém sua identidade ao mudar de nome. Ela não conhece DTO, store ou HTTP. O VO valida seu próprio valor; o caso de uso não duplica essa regra.

#### 20.5 DTOs públicos

`Apps/AgendaApi/Domains/People/DTOs/DTO_CreatePerson.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/DTOs/DTO_CreatePerson.py -->
```python
from dataclasses import dataclass

from Apps.AgendaApi.Exceptions.Exception_InvalidInput import Exception_InvalidInput


@dataclass(frozen=True)
class DTO_CreatePerson:
    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise Exception_InvalidInput("name must be text")
```

`Apps/AgendaApi/Domains/People/DTOs/DTO_Person.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/DTOs/DTO_Person.py -->
```python
from dataclasses import dataclass


@dataclass(frozen=True)
class DTO_Person:
    person_id: str
    name: str
```

`Apps/AgendaApi/Domains/People/DTOs/DTO_PeopleQuery.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/DTOs/DTO_PeopleQuery.py -->
```python
from dataclasses import dataclass

from Apps.AgendaApi.Exceptions.Exception_InvalidInput import Exception_InvalidInput


@dataclass(frozen=True)
class DTO_PeopleQuery:
    limit: int = 20

    def __post_init__(self) -> None:
        if type(self.limit) is not int or not 1 <= self.limit <= 100:
            raise Exception_InvalidInput("limit must be an integer from 1 to 100")
```

`Apps/AgendaApi/Domains/People/DTOs/DTO_PeoplePage.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/DTOs/DTO_PeoplePage.py -->
```python
from dataclasses import dataclass

from Apps.AgendaApi.Domains.People.DTOs.DTO_Person import DTO_Person


@dataclass(frozen=True)
class DTO_PeoplePage:
    items: tuple[DTO_Person, ...]
    returned_count: int
```

#### 20.6 Interfaces de ferramentas

`Apps/AgendaApi/Domains/People/Tools/InterTool_PersonStore.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Tools/InterTool_PersonStore.py -->
```python
from abc import ABC, abstractmethod

from Apps.AgendaApi.Domains.People.Entities.Entity_Person import Entity_Person


class InterTool_PersonStore(ABC):
    @abstractmethod
    def add(self, person: Entity_Person) -> None:
        """Grava snapshot; identidade duplicada causa Exception_PersonConflict."""

    @abstractmethod
    def list_first(self, limit: int) -> tuple[Entity_Person, ...]:
        """Devolve cópias em ordem de inserção, com limite positivo validado."""
```

`Apps/AgendaApi/Domains/People/Tools/InterTool_PersonProjection.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Tools/InterTool_PersonProjection.py -->
```python
from abc import ABC, abstractmethod

from Apps.AgendaApi.Domains.People.DTOs.DTO_PeoplePage import DTO_PeoplePage
from Apps.AgendaApi.Domains.People.DTOs.DTO_Person import DTO_Person
from Apps.AgendaApi.Domains.People.Entities.Entity_Person import Entity_Person


class InterTool_PersonProjection(ABC):
    @abstractmethod
    def one(self, person: Entity_Person) -> DTO_Person:
        """Projeta os dados públicos de uma pessoa."""

    @abstractmethod
    def many(self, people: tuple[Entity_Person, ...]) -> DTO_PeoplePage:
        """Projeta a coleção mantendo sua ordem."""
```

`Apps/AgendaApi/Domains/People/Tools/InterTool_PersonIdGenerator.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Tools/InterTool_PersonIdGenerator.py -->
```python
from abc import ABC, abstractmethod


class InterTool_PersonIdGenerator(ABC):
    @abstractmethod
    def new_id(self) -> str:
        """Gera a representação opaca de uma nova identidade."""
```

As interfaces do store e da projeção podem conhecer entidades públicas do próprio domínio. Essa permissão não permite usar essas entidades nas assinaturas funcionais do caso de uso ou na boundary.

#### 20.7 Implementações concretas

`Apps/AgendaApi/Domains/People/Tools/Implementations/Tool_InMemoryPersonStore.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Tools/Implementations/Tool_InMemoryPersonStore.py -->
```python
from itertools import islice
from threading import Lock

from Apps.AgendaApi.Domains.People.Entities.Entity_Person import Entity_Person
from Apps.AgendaApi.Domains.People.Tools.InterTool_PersonStore import InterTool_PersonStore
from Apps.AgendaApi.Exceptions.Exception_PersonConflict import Exception_PersonConflict


class Tool_InMemoryPersonStore(InterTool_PersonStore):
    def __init__(self) -> None:
        self._records: dict[str, str] = {}
        self._lock = Lock()

    def add(self, person: Entity_Person) -> None:
        with self._lock:
            if person.person_id in self._records:
                raise Exception_PersonConflict("person identity already exists")
            self._records[person.person_id] = person.name.value

    def list_first(self, limit: int) -> tuple[Entity_Person, ...]:
        with self._lock:
            snapshot = tuple(islice(self._records.items(), limit))
        return tuple(Entity_Person(person_id, name) for person_id, name in snapshot)
```

O store guarda valores e devolve cópias. Alterar uma entidade depois de `add` não modifica silenciosamente o registro. O lock protege somente este store neste processo.

`Apps/AgendaApi/Domains/People/Tools/Implementations/Tool_PersonProjection.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Tools/Implementations/Tool_PersonProjection.py -->
```python
from Apps.AgendaApi.Domains.People.DTOs.DTO_PeoplePage import DTO_PeoplePage
from Apps.AgendaApi.Domains.People.DTOs.DTO_Person import DTO_Person
from Apps.AgendaApi.Domains.People.Entities.Entity_Person import Entity_Person
from Apps.AgendaApi.Domains.People.Tools.InterTool_PersonProjection import (
    InterTool_PersonProjection,
)


class Tool_PersonProjection(InterTool_PersonProjection):
    def one(self, person: Entity_Person) -> DTO_Person:
        return DTO_Person(person_id=person.person_id, name=person.name.value)

    def many(self, people: tuple[Entity_Person, ...]) -> DTO_PeoplePage:
        items = tuple(self.one(person) for person in people)
        return DTO_PeoplePage(items=items, returned_count=len(items))
```

`Apps/AgendaApi/Domains/People/Tools/Implementations/Tool_UuidPersonIdGenerator.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/Tools/Implementations/Tool_UuidPersonIdGenerator.py -->
```python
from uuid import uuid4

from Apps.AgendaApi.Domains.People.Tools.InterTool_PersonIdGenerator import (
    InterTool_PersonIdGenerator,
)


class Tool_UuidPersonIdGenerator(InterTool_PersonIdGenerator):
    def new_id(self) -> str:
        return str(uuid4())
```

As três ferramentas declaram explicitamente suas interfaces. A iteração de consulta e projeção está em ferramentas, não no caso de uso.

#### 20.8 Caso de uso público

`Apps/AgendaApi/Domains/People/UseCases/UseCase_People.py`

<!-- exemplo-executavel: Apps/AgendaApi/Domains/People/UseCases/UseCase_People.py -->
```python
from Apps.AgendaApi.Domains.People.DTOs.DTO_CreatePerson import DTO_CreatePerson
from Apps.AgendaApi.Domains.People.DTOs.DTO_PeoplePage import DTO_PeoplePage
from Apps.AgendaApi.Domains.People.DTOs.DTO_PeopleQuery import DTO_PeopleQuery
from Apps.AgendaApi.Domains.People.DTOs.DTO_Person import DTO_Person
from Apps.AgendaApi.Domains.People.Entities.Entity_Person import Entity_Person
from Apps.AgendaApi.Domains.People.Tools.InterTool_PersonIdGenerator import (
    InterTool_PersonIdGenerator,
)
from Apps.AgendaApi.Domains.People.Tools.InterTool_PersonProjection import (
    InterTool_PersonProjection,
)
from Apps.AgendaApi.Domains.People.Tools.InterTool_PersonStore import InterTool_PersonStore


class UseCase_People:
    def __init__(
        self,
        store: InterTool_PersonStore,
        projection: InterTool_PersonProjection,
        ids: InterTool_PersonIdGenerator,
    ) -> None:
        self._store = store
        self._projection = projection
        self._ids = ids

    def create(self, request: DTO_CreatePerson) -> DTO_Person:
        person = Entity_Person(self._ids.new_id(), request.name)
        self._store.add(person)
        return self._projection.one(person)

    def list(self, query: DTO_PeopleQuery) -> DTO_PeoplePage:
        people = self._store.list_first(query.limit)
        return self._projection.many(people)
```

O caso de uso recebe interfaces no construtor, usa DTOs na API funcional e não itera. A entidade criada em `create` pertence à operação; não é guardada no caso de uso.

#### 20.9 Composition concreta singleton

`Apps/AgendaApi/Composition/Composition_PeopleInMemory.py`

<!-- exemplo-executavel: Apps/AgendaApi/Composition/Composition_PeopleInMemory.py -->
```python
from __future__ import annotations

from threading import Lock
from typing import ClassVar, final

from Apps.AgendaApi.Domains.People.Tools.Implementations.Tool_InMemoryPersonStore import (
    Tool_InMemoryPersonStore,
)
from Apps.AgendaApi.Domains.People.Tools.Implementations.Tool_PersonProjection import (
    Tool_PersonProjection,
)
from Apps.AgendaApi.Domains.People.Tools.Implementations.Tool_UuidPersonIdGenerator import (
    Tool_UuidPersonIdGenerator,
)
from Apps.AgendaApi.Domains.People.UseCases.UseCase_People import UseCase_People


@final
class Composition_PeopleInMemory:
    _instance: ClassVar[Composition_PeopleInMemory | None] = None
    _lock = Lock()
    _people: UseCase_People

    def __new__(cls) -> Composition_PeopleInMemory:
        raise TypeError("Use Composition_PeopleInMemory.instance()")

    @classmethod
    def instance(cls) -> Composition_PeopleInMemory:
        with cls._lock:
            if cls._instance is None:
                candidate = object.__new__(cls)
                candidate._build()
                cls._instance = candidate
            return cls._instance

    def _build(self) -> None:
        store = Tool_InMemoryPersonStore()
        projection = Tool_PersonProjection()
        ids = Tool_UuidPersonIdGenerator()
        self._people = UseCase_People(store, projection, ids)

    @property
    def people(self) -> UseCase_People:
        return self._people
```

O recorte não precisa de configuração externa. Em um grafo persistente, a própria composition criaria sua configuração tipada antes de montar as ferramentas.

O slot só recebe `candidate` depois de `_build` concluir. O mecanismo público não recebe dependências, e a API funcional expõe somente `people`. Este exemplo não contém recursos assíncronos nem recursos externos que precisem de shutdown.

#### 20.10 Boundary com handlers de transporte

`Apps/AgendaApi/Boundaries/Http/people.py`

<!-- exemplo-executavel: Apps/AgendaApi/Boundaries/Http/people.py -->
```python
from Apps.AgendaApi.Composition.Composition_PeopleInMemory import Composition_PeopleInMemory
from Apps.AgendaApi.Domains.People.DTOs.DTO_CreatePerson import DTO_CreatePerson
from Apps.AgendaApi.Domains.People.DTOs.DTO_PeopleQuery import DTO_PeopleQuery
from Apps.AgendaApi.Exceptions.Exception_InvalidInput import Exception_InvalidInput
from Apps.AgendaApi.Exceptions.Exception_PersonConflict import Exception_PersonConflict


def post_person(body: dict[str, object]) -> tuple[int, dict[str, object]]:
    try:
        if set(body) != {"name"} or not isinstance(body["name"], str):
            raise Exception_InvalidInput("expected exactly one text field: name")
        request = DTO_CreatePerson(name=body["name"])
        result = Composition_PeopleInMemory.instance().people.create(request)
    except Exception_InvalidInput as error:
        return 422, {"code": "invalid_input", "message": str(error)}
    except Exception_PersonConflict:
        return 409, {"code": "person_conflict"}
    return 201, {"id": result.person_id, "name": result.name}


def get_people(limit_text: str = "20") -> tuple[int, dict[str, object]]:
    try:
        query = DTO_PeopleQuery(limit=int(limit_text))
    except (ValueError, Exception_InvalidInput):
        return 400, {"code": "invalid_query"}
    result = Composition_PeopleInMemory.instance().people.list(query)
    return 200, {
        "items": [{"id": item.person_id, "name": item.name} for item in result.items],
        "returned_count": result.returned_count,
    }
```

A compreensão em `get_people` apenas serializa DTOs para o envelope externo. A seleção, limitação e regra funcional já foram aplicadas pelas capacidades adequadas.

A biblioteca HTTP deve validar que o body é um objeto antes de chamar o handler e converter o par status/payload para a resposta real. A boundary não recebe ferramentas ou casos de uso para construir a composition.

#### 20.11 Verificação do recorte

O script a seguir deve ser executado em um processo novo após salvar os arquivos. Testa inicialização concorrente, identidade do grafo, entrada inválida, cadastro, ordenação e limite. Não exige pytest.

`Tests/Examples/check_people.py`

<!-- exemplo-executavel: Tests/Examples/check_people.py -->
```python
from concurrent.futures import ThreadPoolExecutor

from Apps.AgendaApi.Boundaries.Http.people import get_people, post_person
from Apps.AgendaApi.Composition.Composition_PeopleInMemory import Composition_PeopleInMemory


with ThreadPoolExecutor(max_workers=16) as executor:
    instances = list(executor.map(lambda _: Composition_PeopleInMemory.instance(), range(64)))

assert len({id(instance) for instance in instances}) == 1
assert len({id(instance.people) for instance in instances}) == 1
assert get_people()[1]["returned_count"] == 0
assert post_person({})[0] == 422
assert post_person({"name": "   "})[0] == 422
assert post_person({"name": 123})[0] == 422
assert post_person({"name": "A", "extra": True})[0] == 422

status_a, person_a = post_person({"name": "  Ana  "})
status_b, person_b = post_person({"name": "Bruno"})
assert status_a == status_b == 201
assert person_a["name"] == "Ana"
assert person_a["id"] != person_b["id"]
assert get_people("1")[1]["items"] == [person_a]
assert get_people()[1]["items"] == [person_a, person_b]
assert get_people()[1]["returned_count"] == 2
assert get_people("0")[0] == 400
assert get_people("101")[0] == 400
assert get_people("not-a-number")[0] == 400
print("Exemplo Vulcan: verificacoes concluidas")
```

Comando, a partir da raiz do exemplo:

```text
python -m Tests.Examples.check_people
```

#### 20.12 Como estender esse exemplo

- Para atualizar pessoas, adicionar a capacidade coesa ao caso de uso e operações correspondentes ao store, preservando a entidade como responsável pelo nome válido.
- Para persistir em banco, criar outra ferramenta que implemente o contrato de store e outra composition concreta; testar as garantias comuns.
- Para consultar elegibilidade em outro domínio, consumir seu caso público e DTOs de chamada, documentando a nova aresta.
- Para expor pelo framework web escolhido, registrar os handlers na boundary e publicar o Contract no formato adotado.
- Para suportar um lote, adicionar uma capacidade de conjunto; não repetir `create` dentro de um loop no caso de uso.

<a id="verificacao"></a>
### 21. Testes e verificação arquitetural

#### 21.1 O que cada tipo de teste demonstra

| Evidência | Finalidade |
| --- | --- |
| Teste de entidade/VO | Invariantes, transições, igualdade de valor e estados proibidos. |
| Teste unitário de caso de uso | Decisões, sequência funcional, falhas e uso das capacidades corretas com fakes. |
| Teste de contrato de ferramenta | Mesma semântica observável nas implementações que prometem o mesmo contrato. |
| Teste de integração | Comportamento real de banco, cliente externo, fila e outros adapters. |
| Teste de Contract externo | Schemas, erros, compatibilidade, limites e representação do protocolo. |
| Teste de composition | Construção, identidade, falha de inicialização, superfície exposta e lifecycle. |
| Verificação arquitetural | Imports, tipos, visibilidade, ciclos, dependências e categorias. |
| Teste de ponta a ponta | Jornada observável pelas boundaries reais. |

Essas categorias não exigem uma ferramenta universal nem um número fixo de testes. Selecionar verificações proporcionais às regras e aos riscos da capacidade.

#### 21.2 Regras que podem ser automatizadas

Conforme a linguagem e as ferramentas disponíveis, verificar:

- inexistência de imports internos entre aplicações;
- uso de superfícies públicas entre domínios;
- grafo acíclico incluindo dependências de tipos;
- ausência de ferramentas concretas em casos de uso;
- ausência de `UseCase`, composition e boundary nas ferramentas;
- posição de interfaces e concretas de ferramentas;
- declaração explícita de interface nas implementações;
- ausência de Entity/VO/ORM em DTOs;
- ausência de mecanismos de iteração em casos de uso;
- ausência de argumentos externos no mecanismo público da composition;
- API funcional da composition contendo apenas casos públicos;
- validade de schemas, exemplos de Contract e diagramas.

Uma busca por `for` não detecta toda forma de repetição. Uma análise de imports não detecta toda chamada dinâmica. Tratar cada ferramenta de verificação conforme seu alcance real.

#### 21.3 Casos de teste importantes para singleton

1. Várias chamadas sequenciais devolvem a mesma identidade.
2. Chamadas concorrentes constroem um único grafo.
3. Uma falha durante construção não publica instância parcial.
4. Uma nova tentativa após falha segue o comportamento definido.
5. Classes concretas distintas não recebem a mesma instância por acidente.
6. Classes derivadas, quando existirem, mantêm slots e lifecycle próprios.
7. O grafo não é reconstruído a cada acesso.
8. Recursos são liberados no shutdown e em falha parcial, quando aplicável.
9. Uso concorrente das dependências é seguro independentemente do lock de construção.

O teste da seção 20 cobre identidade concorrente e estabilidade do caso exposto. Não cobre sozinho todos esses requisitos de uma composition com recursos externos.

#### 21.4 Testes negativos

Quando existir verificador estático, usar pequenos exemplos deliberadamente inválidos para confirmar que ele detecta as violações que afirma detectar.

Exemplos: import de concreta no caso de uso, DTO com entidade, ciclo entre dois domínios, boundary consumindo caso privado e ferramenta recebendo callback de caso de uso.

Um teste que apenas compara o código com sua própria implementação pode passar sem demonstrar a regra arquitetural. Preferir comportamentos e propriedades observáveis.

#### 21.5 Relatório de aderência

Para cada achado, registrar:

- regra violada ou recomendação envolvida;
- arquivo/símbolo e evidência;
- consequência concreta;
- correção proposta;
- forma de verificar a correção;
- limitações da avaliação.

Separar “conforme”, “violação”, “não aplicável” e “não verificado”. Não converter ausência de evidência em aprovação.

<a id="processo"></a>
### 22. Processo de implementação e migração

#### 22.1 Iniciar um projeto

1. Definir uma capacidade demonstrável e seus consumidores.
2. Escolher a aplicação responsável e os domínios necessários.
3. Registrar autoridade dos dados e grafo de dependências.
4. Definir o perfil de linguagem e a árvore de diretórios.
5. Descrever operações públicas, DTOs e falhas.
6. Definir interfaces de ferramentas pelas necessidades das operações.
7. Modelar entidades e VOs com invariantes relevantes.
8. Implementar um fluxo completo com ferramentas concretas apropriadas.
9. Montar o grafo em uma composition concreta.
10. Expor a capacidade pela boundary e pelo Contract, se houver consumidor externo.
11. Verificar o comportamento e as fronteiras exercitadas.

Não começar criando todos os diretórios possíveis sem uma capacidade que os justifique. Um fluxo pequeno completo permite verificar as regras com menos ambiguidade.

#### 22.2 Adicionar uma funcionalidade

Antes de criar arquivos, responder:

- Qual domínio é dono da decisão e dos dados?
- Já existe caso de uso coeso que comporte a operação?
- A nova operação precisa ser pública entre domínios, exposta externamente ou apenas privada?
- Quais dependências serão adicionadas ao grafo?
- A necessidade é de uma ferramenta nova ou de uma operação em interface existente?
- Existe processamento em lote que precisa ser explícito no contrato?
- A mudança altera Contract, persistência, concorrência ou lifecycle?

Atualizar apenas os elementos afetados. Não criar uma composition por funcionalidade se o mesmo grafo e a mesma superfície coesa já atendem à necessidade.

#### 22.3 Trocar um adapter

1. Identificar a interface e suas garantias atuais.
2. Implementar a nova concreta com vínculo explícito.
3. Verificar os testes de contrato aplicáveis.
4. Criar ou ajustar a classe concreta de composition correspondente ao novo grafo.
5. Verificar lifecycle, configuração e falhas reais.
6. Demonstrar que o comportamento público preservado não mudou.

Se o novo adapter não consegue oferecer uma garantia anterior, a mudança é de contrato, não apenas de infraestrutura. Registrar e tratar a incompatibilidade.

#### 22.4 Migrar um projeto existente

Uma migração pode ser incremental:

1. Mapear capacidades e dependências reais, incluindo banco compartilhado e chamadas indiretas.
2. Identificar a fronteira de uma capacidade pequena.
3. Tornar explícitos seus DTOs e sua API pública.
4. Isolar I/O e processamento de coleções em ferramentas com interfaces.
5. Colocar invariantes nos modelos adequados.
6. Concentrar a construção do grafo na composition concreta.
7. Adaptar a entrada existente como boundary.
8. Substituir consumidores internos proibidos por capacidades públicas.
9. Verificar equivalência observável e registrar o que permanece fora do padrão.
10. Repetir por capacidade, preservando contratos necessários durante a transição.

Renomear `services/` para `UseCases/` não conclui uma migração. O que muda é a responsabilidade efetiva e o grafo de dependências.

#### 22.5 Registro de decisões

Uma decisão arquitetural deve explicar problema, alternativas relevantes, escolha, consequências e verificação. Usar ADR quando a decisão tiver impacto duradouro; não exigir ADR para cada arquivo criado.

Desvios transitórios devem ter escopo e critério de remoção. Se uma regra fundamental foi alterada por decisão do projeto, declarar a diferença em vez de redefinir silenciosamente a Vulcan.

<a id="antipadroes"></a>
### 23. Antipadrões e decisões frequentes

#### 23.1 Antipadrões

| Situação | Por que viola o padrão | Correção típica |
| --- | --- | --- |
| Rota cria `Tool_PostgresStore` e `UseCase_X`. | Boundary assumiu montagem do grafo. | Obter composition concreta e chamar caso exposto. |
| Caso de uso chama `Composition.instance()`. | Dependência oculta e uso como service locator. | Injetar a dependência permitida no construtor. |
| Caso de uso recebe `DatabaseSession`. | Recurso técnico atravessa a API funcional/arquitetural inadequada. | Expressar a operação em interface de ferramenta. |
| Caso de uso percorre itens para chamar outro caso N vezes. | Viola UC-02. | Projetar uma capacidade pública de lote. |
| Ferramenta recebe `callback=create_order`. | Ferramenta passa a executar caso de uso. | Rever o contrato de lote e a coordenação. |
| DTO contém `Entity_Order`. | Modelo interno vaza pela fronteira. | Projetar valores e DTOs próprios. |
| DTO de `Orders` contém `DTO_Customer` de `Customers`. | O modelo de transporte incorpora outro domínio. | Converter para dados neutros e DTOs de `Orders`. |
| Ferramenta de `Orders` consulta tabela privada de `Customers`. | Acesso direto à persistência de outro domínio. | Consumir capacidade pública ou projeção própria com sincronização definida. |
| `Tool_X` tem os métodos certos, mas não declara interface. | Vínculo arquitetural implícito. | Declarar o vínculo conforme o perfil e verificar conformidade. |
| Interface de ferramenta é exportada para todos os domínios. | Ferramentas são internas ao domínio. | Expor um caso de uso público. |
| Composition recebe um container. | A montagem e a configuração vêm de fora. | Construir internamente o grafo concreto. |
| Composition expõe store e provider. | A API permite contornar os casos de uso. | Expor somente capacidades públicas. |
| Composition executa cadastro durante `_build`. | Construção passa a executar negócio. | Criar operação explícita apropriada. |
| Singleton usa um único slot compartilhado por pai e filhos. | Classes concretas podem receber o grafo errado. | Manter identidade e inicialização por tipo concreto. |
| Singleton guarda usuário atual. | Dados de requisição contaminam operações concorrentes. | Manter autoridade nos dados da operação. |
| Frontend importa DTO interno do backend. | Import entre internals de aplicações. | Consumir tipos do Contract publicado e traduzir no adapter. |
| `Shared/` contém entidades e repositórios de todos os domínios. | As fronteiras deixam de controlar acesso. | Restituir propriedade e expor capacidades deliberadas. |
| Biblioteca de framework decide todo o grafo implicitamente. | Construção deixa de ser explícita e controlada pela composition. | Usar a integração técnica sem entregar a ela a escolha funcional das dependências. |

#### 23.2 Perguntas frequentes

**É obrigatório usar microserviços?** Não. Domínios podem conviver no mesmo processo. Separação entre aplicações exige integração por Contracts, independentemente da forma de implantação.

**É obrigatório usar DDD completo, CQRS ou event sourcing?** Não. Esses termos não substituem as regras deste documento. Adotar mecanismos adicionais apenas quando o projeto precisar deles.

**Todo domínio precisa de entidade e VO?** Não. Criar modelos quando houver identidade, invariantes ou valor que justifiquem a representação. Uma capacidade de consulta pode precisar apenas de DTOs, caso de uso e ferramentas.

**Todo caso de uso precisa de um único método chamado `execute`?** Não. Métodos coesos são permitidos. Não reproduzir automaticamente um método por endpoint nem agrupar operações sem relação.

**Um caso privado pode usar outro domínio?** Sim, pelo caso público e pelos DTOs de chamada autorizados, sem ciclo. A privacidade controla seus consumidores.

**Um método da entidade pode percorrer uma coleção?** Sim, quando isso pertence à sua invariante ou estado. Não pode esconder I/O, retry ou coordenação de casos de uso.

**Uma ferramenta pode retornar DTO?** Sim, DTO público do próprio domínio, se adequado à capacidade. Pode ser uma projeção, um resultado de processamento ou outra operação contratada.

**Uma interface de ferramenta pode conhecer entidade?** Sim, entidade pública do próprio domínio. Esse tipo não pode vazar pelo método funcional do caso de uso.

**Tools concretas são públicas porque ficam na raiz de `Implementations`?** Não. Todas são internas ao domínio. A organização de `Tools` distingue interface de implementação.

**Posso herdar compositions?** Sim, de outra concreta da mesma aplicação, com grafo acíclico e singleton por tipo. Não criar uma base arquitetural abstrata.

**Posso usar um container de DI?** Não o expor nem usá-lo como service locator. Qualquer suporte técnico escolhido precisa preservar a composition concreta como responsável pela criação interna do grafo, sem injeção externa nela e sem resolução dinâmica nos casos de uso.

**Como testar um caso de uso isolado?** Instanciá-lo diretamente com fakes que cumpram suas interfaces. Usar composition de teste quando o objetivo for verificar um grafo de teste completo.

**Preciso criar uma API para um módulo ainda sem consumidores?** Não. A boundary e o Contract tornam-se necessários quando houver exposição da aplicação.

**Uma transação precisa ser uma nova camada?** Não. A capacidade deve declarar sua garantia e a ferramenta deve implementá-la sem expor recursos vivos.

**Posso usar as pastas já existentes?** Sim, se o perfil declarar uma equivalência verificável e preservar as regras. Para novos projetos, este guia oferece a árvore canônica como padrão.

<a id="templates"></a>
### 24. Templates para novos projetos

#### 24.1 Ficha arquitetural do projeto

Copiar e preencher em `docs/architecture.md`, mantendo este guia como referência normativa.

```markdown
## Arquitetura de <Projeto>

### Padrão adotado

Vulcan Architecture, conforme ARQUITETURA_VULCAN_PADRAO.md, versão <versão>.

### Perfil de implementação

- Linguagens e versões:
- Estrutura física e equivalências:
- Convenções de nomes:
- Representação dos DTOs:
- Declaração ferramenta–interface:
- Verificação de tipos e imports:
- Mecanismo de singleton e escopo de runtime:
- Estratégia para recursos assíncronos e shutdown:

### Aplicações

- Nome:
- Responsabilidade:
- Consumidores:
- Boundaries existentes:
- Contracts publicados:
- Forma de implantação:

### Domínios por aplicação

- Nome e propósito:
- Dados e invariantes sob sua autoridade:
- Casos de uso públicos:
- Dependências permitidas:
- Persistência própria:

### Grafo

Registrar as arestas com a convenção: A -> B significa que A depende de B.
Incluir dependências de tipos e capacidades injetadas.

### Compositions concretas

- Nome:
- Boundary ou grupo de capacidades atendido:
- Configuração criada internamente:
- Implementações concretas selecionadas:
- Casos públicos expostos:
- Recursos compartilhados e sua segurança concorrente:
- Classe concreta correspondente de teste, quando necessária:

### Garantias relevantes

- Autoridade e autorização:
- Consistência e concorrência:
- Efeitos e falhas parciais:
- Idempotência e repetição:
- Compatibilidade e migração:
- Observabilidade e dados sensíveis:

### Verificação

- Regras verificadas automaticamente:
- Regras verificadas por revisão:
- Testes representativos:
- Pontos ainda não verificados:

### Decisões e desvios explícitos

Registrar referência, motivo, impacto e critério de remoção quando transitório.
```

#### 24.2 Ficha de operação pública

```markdown
## Operação <Nome>

- Aplicação e domínio proprietário:
- Caso de uso e método:
- Visibilidade no domínio:
- Exposição externa e boundary, se houver:
- Finalidade e consumidor:
- DTOs de entrada:
- DTOs de saída:
- Autoridade necessária:
- Pré-condições e invariantes:
- Efeitos observáveis:
- Dependências de outros domínios:
- Interfaces de ferramentas necessárias:
- Falhas e códigos públicos:
- Atomicidade ou sucesso parcial:
- Regra de concorrência:
- Idempotência ou ausência dessa garantia:
- Limites, ordenação e paginação:
- Timeout, cancelamento e retomada:
- Compatibilidade e versão do Contract:
- Exemplos de sucesso e falha:
- Critérios de aceite e evidências:
```

#### 24.3 Ficha de ferramenta

```markdown
## Capacidade <InterTool_Nome>

- Domínio proprietário:
- Consumidores autorizados:
- Operações e assinaturas:
- Dados públicos próprios que pode conhecer:
- Implementações previstas:
- Declaração explícita do vínculo em cada implementação:
- Efeitos e garantias observáveis:
- Exceptions da aplicação:
- Segurança concorrente:
- Recursos por operação e recursos compartilhados:
- Configuração recebida da composition:
- Lifecycle e encerramento:
- Testes de contrato comuns:
- Diferenças deliberadas entre implementações:
```

#### 24.4 Registro de decisão arquitetural

```markdown
## ADR <Número> — <Título>

- Status:
- Data:
- Escopo afetado:

### Problema

Qual necessidade concreta motivou a decisão?

### Regras aplicáveis

Quais invariantes deste guia precisam ser preservados?

### Alternativas

Quais opções reais foram consideradas e quais diferenças importam?

### Decisão

Qual escolha foi feita e como ela aparece em componentes e contratos?

### Consequências

Quais custos, limites e mudanças de responsabilidade surgem?

### Verificação

Quais evidências mostram que a decisão foi implementada corretamente?

### Divergência explícita, se houver

Identificar a regra alterada, o motivo, o alcance e o tratamento futuro.
```

#### 24.5 Instrução para um agente implementar outro projeto

O texto abaixo pode ser usado no pedido de implementação ou adaptado às instruções locais do novo repositório. Ajustar o caminho se este guia for salvo em outro lugar.

```text
Implemente o projeto segundo docs/ARQUITETURA_VULCAN_PADRAO.md.
Leia o guia e as instruções locais antes de alterar o código.

Antes de implementar a capacidade, identifique aplicação, domínio proprietário,
casos públicos/privados, DTOs, interfaces, concretas, composition e boundary
necessários. Registre as arestas novas do grafo de domínios.

Preserve especialmente:
- integração entre aplicações apenas por Contracts publicados e boundaries;
- comunicação entre domínios por casos públicos e DTOs públicos de chamada;
- grafo acíclico, incluindo dependências de tipos e callbacks;
- interfaces na raiz de Tools e concretas em subpastas;
- vínculo explícito de cada ferramenta com suas interfaces;
- casos de uso sem iteração e sem acesso a ferramentas concretas;
- DTOs sem entidades, VOs, recursos vivos ou DTOs estrangeiros aninhados;
- composition concreta singleton, sem argumentos públicos de dependências ou
  configuração, montando internamente o grafo;
- API funcional da composition composta somente por casos públicos;
- boundary sem montagem de dependências e sem decisões de negócio.

Use o perfil de linguagem documentado. Crie apenas os componentes necessários.
Explique decisões que afetem contratos, autoridade, consistência ou lifecycle.
Verifique as regras exercitadas pela mudança e relate o que foi realmente
testado, o que não foi verificado e qualquer divergência explícita.
Não declare aderência integral apenas pelos nomes dos diretórios.
```

<a id="checklist"></a>
### 25. Checklist de aceite

Marcar cada item aplicável como conforme, violação, não aplicável ou não verificado. Um item não aplicável deve ter uma razão curta quando isso não for evidente.

#### 25.1 Aplicações e domínios

- [ ] Aplicações têm responsabilidades e fronteiras identificadas.
- [ ] Cada domínio tem autoridade sobre regras e dados definidos.
- [ ] Não existem imports internos entre aplicações.
- [ ] Integrações externas usam Contracts publicados e boundaries.
- [ ] Dependências entre domínios usam somente casos públicos e DTOs de chamada.
- [ ] O grafo de domínios é acíclico, incluindo tipos e dependências indiretas.
- [ ] Nenhum domínio acessa persistência privada de outro.

#### 25.2 Estrutura e dados

- [ ] A árvore segue o perfil declarado.
- [ ] Casos públicos e privados estão identificados corretamente.
- [ ] DTOs públicos não incorporam tipos privados nem DTOs de outro domínio.
- [ ] DTOs não contêm Entity, VO, ORM, ferramenta ou recurso vivo.
- [ ] Entidades e VOs preservam invariantes e não conhecem DTOs ou infraestrutura.
- [ ] Conversões de coleções ficam em ferramentas autorizadas.
- [ ] Exceptions usam dados neutros e semântica da aplicação.

#### 25.3 Casos de uso e ferramentas

- [ ] Dependências entram por construtores dos componentes.
- [ ] Casos de uso recebem e devolvem dados adequados em métodos funcionais.
- [ ] Casos de uso não iteram nem escondem repetição em helpers.
- [ ] Operações em lote têm contratos explícitos de resultados e falhas.
- [ ] Casos de uso conhecem interfaces, não ferramentas concretas.
- [ ] Interfaces estão diretamente na raiz de `Tools/`.
- [ ] Concretas estão em subpastas e declaram explicitamente suas interfaces.
- [ ] Ferramentas não conhecem casos de uso, compositions ou boundaries.
- [ ] Ferramentas não usam DTOs privados ou dados internos de outro domínio.
- [ ] Objetos compartilhados não guardam estado de requisição.

#### 25.4 Compositions e boundaries

- [ ] Compositions são concretas e não possuem interface arquitetural própria.
- [ ] Não existe base arquitetural abstrata de composition.
- [ ] O mecanismo público não recebe dependências nem configuração externa.
- [ ] Cada classe concreta preserva um singleton por processo/runtime.
- [ ] Inicialização concorrente não publica grafos duplicados ou parciais.
- [ ] Falhas de construção e recursos parcialmente criados são tratados.
- [ ] Slots de classes derivadas, quando existirem, não se confundem.
- [ ] A API funcional expõe somente casos públicos.
- [ ] Privados são construídos e injetados apenas em consumidores autorizados.
- [ ] Factories são privadas ao mecanismo de composição.
- [ ] Boundaries obtêm a composition e não constroem dependências.
- [ ] Boundaries não executam decisões funcionais nem acessam tools/stores.

#### 25.5 Garantias e evidências

- [ ] Contracts descrevem entradas, saídas, falhas e garantias relevantes.
- [ ] Autoridade tem origem confiável e escopo definido.
- [ ] Recursos de transporte e infraestrutura não vazam para a API funcional.
- [ ] Transações e concorrência têm garantias implementadas, não apenas declaradas.
- [ ] Retry e idempotência, quando presentes, tratam efeitos e falhas parciais.
- [ ] Lifecycle respeita escopo de processo, thread e event loop.
- [ ] Observabilidade preserva dados sensíveis e limites relevantes.
- [ ] Testes e revisão demonstram as regras mais importantes da mudança.
- [ ] Limitações e pontos não verificados estão explícitos.
- [ ] Nenhuma decisão específica do Alkimim Flow foi copiada como requisito universal sem necessidade do novo produto.

<a id="fontes"></a>
### 26. Relação com o Alkimim Flow e fontes

#### 26.1 Origem das regras

Este guia foi consolidado a partir da especificação local da skill `vulcan-architecture`, incluindo suas referências de regras-base, estrutura e visibilidade, dependências, dados e contratos, casos de uso e ferramentas, compositions e boundaries, perfis de linguagem e exemplos.

Também foram consultadas as especificações do Alkimim Flow para relacionar as regras a um projeto real:

- `P0_vulcan.md`, especialmente a seção 5, que define a arquitetura inicial e as categorias.
- `P1_vulcan.md`, especialmente a seção 5, que define aplicações, domínios, Contracts e lifecycle da evolução comercial.
- `P2_vulcan.md`, como contexto de evolução do produto, não como requisito de todo novo projeto.

Esses links são referências de origem dentro deste repositório. Se o guia for copiado isoladamente, seu conteúdo normativo continua autocontido; os arquivos de origem são opcionais para consulta histórica.

#### 26.2 O que é arquitetura e o que é escolha do Alkimim Flow

| Elemento observado no projeto de origem | Classificação neste guia |
| --- | --- |
| Aplicações isoladas por Contracts, domínios e casos de uso | Regra estrutural reutilizável. |
| Compositions concretas singleton e montagem interna | Regra estrutural reutilizável. |
| Tools por interface e casos de uso sem iteração | Regra estrutural reutilizável. |
| ControlPlane, Runtime e Studio | Nomes e divisão de aplicações específicos do produto. |
| Data plane dedicado por organização em P1 | Escolha de topologia e isolamento do produto. |
| Compatibilidade com Chat Completions e Responses | Contract funcional específico do produto. |
| Python/FastAPI e frontend TypeScript | Perfil tecnológico do projeto de origem. |
| `Source/Public/Internal` em partes do P1 | Convenção física que exige mapeamento; não substitui as regras de visibilidade. |
| P0, P1 e P2 | Fases do produto, não níveis de conformidade Vulcan. |
| Bundle de reembolso maternidade | Conteúdo vertical específico, não componente obrigatório de novos projetos. |

#### 26.3 Limites da padronização

Este guia define as responsabilidades e as restrições de composição. Ele não estabelece automaticamente um SLA, capacidade de carga, segurança operacional completa ou compatibilidade com qualquer provider.

Cada projeto precisa demonstrar suas garantias concretas com implementação e evidência. A adoção do padrão começa pelo perfil e pelas capacidades reais; o checklist ajuda a verificar se o código preserva as decisões adotadas.

## Parte II — Arquitetura concreta do TQ-100

## Arquitetura da supervisão de nível TQ-100

Perfil do guia Vulcan 1.0 para este trabalho de Douglas. Este documento define o desenho para implementação. As evidências brutas dos testes ficam em `dist/verificacao/aceite/`; o resumo está em [Aceite.md](Aceite.md).

### Pontos de entrada

O [mapa das quatro aplicações](../Apps/README.md) indica como iniciar cada uma. O inicializador prepara o framework e ativa as interfaces. As chamadas de operação entram pelas boundaries e usam a composição de cada aplicação.

| Entrada | Ativação |
|---|---|
| [Backend/main.py](../Apps/Backend/main.py) | Cria a API, registra o ciclo de vida, o middleware e os tratadores. Inclui cinco [roteadores](../Apps/Backend/Boundaries/Http/README.md) com 13 operações. |
| [ServidorModbus/main.py](../Apps/ServidorModbus/main.py) | Configura o log e chama `servir()` no laço assíncrono. |
| [IhmStreamlit/main.py](../Apps/IhmStreamlit/main.py) | Configura a página e chama `apresentar()` a cada execução do Streamlit. O estado pertence à sessão. |
| [IhmScadaBR/main.js](../Apps/IhmScadaBR/main.js) | Carregado pela vista HTML, chama `iniciar()` da boundary do navegador. O Tomcat hospeda o ScadaBR. |

### Aplicações e autoridades

| Aplicação | Boundary e contrato fornecido | Domínio e operações | Recurso com dono |
|---|---|---|---|
| ServidorModbus | Servidor Modbus TCP, `src/Apps/ServidorModbus/Contracts/Modbus/map.v2.json` | LevelPlant mantém o tanque, aplica proteções e aceita leitura/escrita de campo | Estado do equipamento e cálculo de dinâmica |
| Backend | Rotas FastAPI, `src/Apps/Backend/Contracts/openapi.json` | Supervision adquire, consulta e comanda | SQLite, criação do esquema, auditoria e ordem das aquisições |
| IhmStreamlit | Sessão Streamlit e eventos de tela | Operacao solicita aquisições, histórico, comandos e feedback por REST | Estado visual, última leitura/idade, temporizador e reconhecimento por sessão |
| IhmScadaBR | Telas e controles do runtime ScadaBR, configuração exportável | Fonte HTTP, pontos, publicador, vistas, detectores e reconhecimento nativos | Configuração, eventos e séries próprias dos pontos adquiridos por REST |

```text
IhmStreamlit ──REST──┐
                    ├── Backend ──Modbus TCP── ServidorModbus
IhmScadaBR ───REST──┘      └─────sqlite3───── SQLite privado
       └── base privativa do supervisório
```

Há um domínio funcional por aplicação Python. O grafo de chamadas entre aplicações termina no dispositivo. Cada consumidor encapsula protocolo e tradução em ferramenta sua. Não há biblioteca Python de domínio compartilhada entre aplicações. A distribuição inclui os contratos declarativos do fornecedor. A rede das IHMs alcança a API. A rede do equipamento é acessível ao backend. Qualquer cenário controlado de pressão ou vazão é ativado exclusivamente na bancada do equipamento.

### Perfil Python

| Componente | Forma e verificação |
|---|---|
| Boundary | No protocolo da biblioteca, chama a composition concreta sem argumentos e acessa somente os casos públicos que ela expõe. Handlers traduzem erros e formatos de transporte. |
| Composition | Uma por grafo concreto (campo, supervisão ou operação). Carrega configuração, instancia implementações e injeta dependências nos construtores. Instância por classe concreta e processo, publicada dentro de lock apenas depois da montagem completa. Uma falha deve permitir nova tentativa. |
| Domínio | Casos públicos diretamente em `UseCases/`. Casos privados em subpastas quando necessários. Usam interfaces e valores/DTOs próprios. Delegam lote, iteração e callbacks a ferramentas. |
| Ferramentas | Interfaces explícitas na raiz de `Tools/`; implementações derivam nominalmente da interface em `Tools/Implementations/`. O cliente pymodbus, o repositório sqlite3 e o cliente REST são capacidades distintas sob seus respectivos donos. |
| Dados | Tipos nativos e DTOs próprios e neutros. Entidade do tanque mantém suas invariantes. ORM, conexões, estados de sessão, entidades e VOs ficam com seus donos. Nenhum DTO público aninha DTO de outro domínio. |
| Ciclo de vida | Servidor possui o transporte e o lock de estado. Backend prepara o esquema v2 antes de aceitar tráfego, encerra os recursos ao desligar e cria uma conexão/transação por operação; usa um worker. Streamlit guarda projeções e recursos de operador por sessão, jamais na composition compartilhada. |
| Erros | Traduzir falhas técnicas na ferramenta cliente e na boundary externa; respostas não carregam stack, erro bruto de driver ou detalhes físicos privados. |
| ScadaBR | Aplicação de terceiro declarativa. Fontes e publicador são adaptadores do runtime, pontos projetam dados, vistas organizam tarefas. Qualquer extensão funcional própria deve ter interface e composição compatíveis com o guia. Verificar tanto o arquivo importável quanto o que o runtime realmente retém. |

### Tempo e memória do equipamento

O servidor atende FC01–06 com `pymodbus`. Ele mede o tempo com `monotonic` desde a criação da imagem. A cada acesso válido, calcula `alvo = piso((agora − início) / segundos_por_passo)` e executa `alvo − passos_concluídos` intervalos completos. Não há thread de cálculo. O relógio continua correndo sem tráfego. A origem fixa preserva frações de período. A trava inclui recuperação, guardas e cópia ou alteração da memória. Uma escrita afeta somente o estado atual e os intervalos posteriores. O healthcheck TCP abre e fecha a conexão sem ler registradores.

| Instante no perfil padrão | Acesso | Intervalos calculados | Total |
|---|---|---:|---:|
| 1 s | Leitura da primeira estação | 1 | 1 |
| 1,2 s | Outra estação | 0 | 1 |
| 3 s | Nova leitura | 2 | 3 |
| 5 s | Sem requisição | 0 | 3 |
| 10 s | Escrita após a pausa | 7 antes da ordem | 10 |
| 10,1 s | Confirmação | 0 | 10 |

As IHMs determinam a periodicidade das aquisições. A passagem de tempo dentro do equipamento é privada. No fio há somente uma leitura FC04(0,10), escritas FC05/06 e confirmação FC04(8,2) pelo backend. O mesmo cliente funciona com outro equipamento compatível. Um acesso ao campo não implica criação de uma linha. Somente a aquisição REST bem-sucedida persiste a amostra. O backend serializa campo e gravação em um worker, reserva o UUID antes do envio e conserva incerteza se perder o eco. O estado mais recente de cada origem fica em memória até o reinício. O histórico global sobrevive no SQLite. O arquivo [src/Data/database.db](../Data/README.md) é compartilhado entre as modalidades nativa e Docker usadas alternadamente. Somente o backend monta a pasta. A remoção dos contêineres preserva o histórico.

Cada IHM possui uma rede com o backend e o campo ocupa uma terceira rede interna. Veja [topologia e volumes](../Docker/README.md). Os YAML privados entram na composição de cada aplicação e são copiados separadamente para as imagens.

### Grafo interno e perfil de execução

| Composition concreta | Caso público e capacidade injetada | Início e fim |
|---|---|---|
| `Composition_Plant` | `UseCase_OperateField` recebe a interface InterTool_FieldImage. A ferramenta concreta mantém estado do tanque e codifica a resposta. | Servidor inicia o listener somente com estado válido e, no encerramento, para a aceitação de pedidos e libera a porta. |
| `Composition_Supervision` | `UseCase_AcquireMeasurement`, `UseCase_ConsultSupervision` e `UseCase_CommandEquipment` recebem interfaces de acesso ao campo/armazenamento e de coordenação conforme a capacidade. `Tool_PymodbusClient` converte o mapa em DTO próprio; `Tool_SqliteHistory` converte linhas SQLite em DTO próprio. | Processo de um worker conclui a preparação do esquema, atende os pedidos e fecha conexões ao encerrar. |
| `Composition_Operation` | `UseCase_OperateSupervision` obtém as interfaces de consulta e comando REST. O transporte converte JSON externo para DTOs locais. | Temporizador e estado do operador pertencem à sessão. Sessão expirada descarta a sua projeção e a cadência de coleta. |

O caminho de execução em cada processo é boundary → caso público → interface de ferramenta. A implementação da interface pode usar entidade, VO e DTO próprios. A composition conhece as concretas apenas para construção. A verificação deve considerar imports de anotações, classes-base, callbacks, assinaturas e tipos aninhados além de diretórios. Rodar os testes de inicialização com somente o pacote de uma aplicação disponível. Confrontar os exemplos REST v2 e Modbus v2 com a saída do driver.

O perfil adota Python 3.12, tipos explícitos nas assinaturas públicas, DTOs dataclass ou equivalentes e interfaces ABC/Protocol explicitamente herdadas. Validação técnica inclui compilação, testes de tipos e revisão do grafo. Fixar os patches de Python, dependências e imagem na bancada qualificada. Origens operacionais identificam as IHMs; a autoridade de proteção e seleção de modo continua no equipamento. A topologia local restringe quem alcança cada serviço. Logs de protocolo e IDs reais de amostra/intenção permitem correlacionar solicitação, aceitação, recusa e perda de confirmação sem expor detalhes internos nas telas.

### Planta e regras

TQ-100 tem volume útil de 20 m³. Seja `u=Qentrada−Qsaída` em m³/h e `L` o nível percentual. O balanço fornece `dL/dt=5u`, com tempo em horas. Para desvios em torno de uma condição inicial, `G(s)=5/s`. Com retenção de ordem zero e amostragem interna de cinco minutos, `L[k+1]=limitar(L[k]+5u[k]/12,0,100)`. No ensaio determinístico, nível inicial 50% e +6 m³/h produzem 52,5%, 55,0% e 57,5%. A integração exata com entrada constante fornece `ΔL = (100/V) × (T/60) × u` com T em minutos. Assim `G(z) = (5/12)/(z−1)` antes de saturar. A dedução fica também em `Entity_Tank.calcular_proximo_nivel`.

Para fração cheia f e n bombas, a entrada vale `10n(1−0,15f)` m³/h. Com válvula aberta a saída é `8√f × demanda` m³/h. A demanda uniforme de 0,9 a 1,1 é sorteada uma vez por intervalo. Com válvula fechada ou tanque vazio a saída é zero. A pressão em bar vale `1,6n + 0,025L` com bombas ativas e 0,2 em repouso. As indicações são recalculadas após a atuação. Essas relações simplificadas, a saturação e as regras abaixo ficam fora do canal linear ideal.

| Regra | Decisão |
|---|---|
| R1 | AUTO liga P-101 se L < SP−8. |
| R2 | AUTO desliga P-101 se L > SP+4. Entre os limiares preserva o estado. |
| R3 | AUTO liga P-102 se L < SP−20 e a desliga quando L ≥ SP. |
| R4 | AUTO fecha XV-102 se L < 10% e reabre se L > 20%; conserva posição na banda. |
| R5 | L ≥ 95% desliga ambas as bombas em qualquer modo, mantendo bloqueio até L < 85%. |
| R6 | Pressão > 5 bar desliga e trava as duas bombas; rearme manual exige pressão ≤ 5 bar. |

### Evolução e comprovação

O backend cria o SQLite vazio no primeiro início e verifica o esquema v2 nas execuções seguintes. Bases de outra versão são recusadas; não há conversão de dados antigos. A árvore de operação usa as entradas qualificadas pelos ensaios individuais e integrados.

A consistência das interfaces é verificada nos vetores em `src/Tests/Contratos/`. Os ensaios de integração verificaram isolamento, persistência, tráfego REST/TCP, os 18 gráficos por IHM e a importação nativa do ScadaBR. A auditoria Vulcan verifica publicação sob contenção e falha e testa violações de dependências deliberadamente introduzidas em memória. [Evidências integradas](Aceite.md)

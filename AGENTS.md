# Como manter o TQ-100

Comece pelo [README](README.md), [enunciado](src/Docs/trabalho.pdf), [introdução](src/Docs/EntendaOProjeto.md) e [guia Vulcan 1.0 e arquitetura](src/Docs/Arquitetura.md). O [perfil](src/Docs/PERFIL_TRANSLATION.md) registra a organização sob `src/`. Para explicar o projeto siga o [roteiro](src/Docs/ComoApresentar.md), a [filosofia de operação](src/Docs/Operacao.md) e a [matriz de aceite](src/Docs/Aceite.md).

## Preserve as fronteiras

- Comece pelos [inicializadores](src/Apps/README.md). Cada `main.py` ou `main.js` configura o ambiente e ativa explicitamente as boundaries. Uma boundary nunca importa o inicializador. Importe as interfaces sem iniciar coleta ou listener. Ao alterar a API, confira o registro dos roteadores em `Backend/main.py` e compare os métodos e caminhos reais com o OpenAPI estático.
- O campo possui física, memória, modo e proteções. Em `Tool_AtomicImage`, valide o pedido e sob a mesma trava recupere todos os períodos completos pelo relógio monotônico, antes de copiar a leitura ou aplicar a escrita. Sem requisição não há cálculo periódico. Nunca crie um comando de avanço. Preserve o mesmo comportamento externo de um equipamento Modbus real.
- O backend é dono do REST e do SQLite. Consome exclusivamente o mapa publicado e fala `pymodbus`. Mantenha um worker, uma conexão `sqlite3` por operação, transações curtas, reserva durável do UUID e confirmação por eco e leitura. A qualidade por origem fica no processo. Histórico e configurações de ensaio têm responsabilidades distintas.
- Streamlit e ScadaBR conhecem apenas REST e os respectivos recursos locais. Preserve a cadência de cada estação, um trabalho por sessão Streamlit, Retriever e Sender nativos e Derby privado. Nenhuma IHM acessa o campo, a outra estação ou o SQLite.
- A boundary obtém a composition sem argumentos. Monte o grafo uma vez por classe e processo ou contexto. Use casos públicos, DTOs neutros, interfaces na raiz de `Tools/` e concretas em `Implementations/`. Transforme coleções nas ferramentas. Cada aplicação recebe apenas seu YAML de `src/Config/` e os contratos necessários.

## Onde editar e como comprovar

| Mudança | Ações |
|---|---|
| Tag, tipo ou escala | Comece em `ServidorModbus/Contracts/`. Confira vetores, codec, SQLite, catálogo, OpenAPI e ambas as projeções. Versione quebras de contrato. |
| Física ou regra | Edite `Entity_Tank` e teste o degrau, saturação, limiares, histerese, pressão e leituras concorrentes. Atualize a derivação na docstring e no guia. |
| Banco ou comando | Proteja `src/Data/database.db`. Para ensaios use arquivos temporários ou os scripts de inicialização com `COMPOSE_PROJECT_NAME=tq100-ensaio-...` e confirme a montagem em `.operacao/<projeto>/Data/`. O Compose principal sozinho monta a base de operação. Verifique versão, integridade, unicidade, rollback, deduplicação, perda de eco e reinício. Preserve bases de usuários. |
| IHM | Confira os 18 gráficos por estação, idade, pausa, falha, dados inválidos, reconhecimento, normalização, bloqueio e resultado incerto. |
| ScadaBR | Use Compose de teste e Derby próprio. Exporte antes de alterar um volume utilizado. A fonte é `src/Apps/IhmScadaBR/Config/projeto.json`. Reimporte em outra base, compare e opere as telas. |
| Docker | Confira três redes, mounts, ausência de porta de campo publicada, equipamento substituto e inicialização em checkout limpo. |

## Convenções e verificação

Use português para lógica e documentação, nomes públicos dos contratos e prefixos Vulcan estáveis. Mantenha os inventários dos READMEs de pasta. Documente Python em estilo Google com entradas, retorno e falhas aplicáveis. Explique decisões de aquisição, concorrência, histerese, persistência e deduplicação no código.

Siga `src/Tests/README.md`. Execute os testes afetados, `python -B src/Tests/Integracao/arquitetura.py` e `python -B src/Tests/Entrega/editorial.py`. Use projetos e volumes de ensaio próprios. Registre comandos, esperado, observado e limitações em `dist/verificacao/aceite/`. Mantenha exportações e resultados fora do Git. A entrega é pelo Git e o commit final cabe a Douglas.

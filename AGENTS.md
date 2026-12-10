# Como manter o TQ-100

Comece pelo [README](README.md), pelo [enunciado](src/Docs/trabalho.pdf), pelo [mapa de arquitetura](src/Docs/Arquitetura.md) e pelo [guia Vulcan 1.0](src/Docs/Arquitetura.md). A [filosofia de IHM](src/Docs/Operacao.md) define as tarefas do operador e a [auditoria Vulcan](src/Docs/Aceite.md) mostra como as quatro aplicações concretizam as regras. O [roteiro da apresentação](src/Docs/Operacao.md) é a referência de operação da revisão entregue.

## Contratos e autoridade

- O servidor é dono da física, do mapa Modbus, do avanço autônomo, do modo e dos intertravamentos. O laço de simulação evolui a planta; FC04 apenas devolve a fotografia corrente. A interface de campo pertence a `src/Apps/ServidorModbus/Contracts/`.
- O backend é dono do contrato REST, das intenções e da base SQLite. O único worker serializa leitura e gravação e usa uma conexão/transação `sqlite3` por operação. O backend conhece o mapa publicado do fornecedor e fala `pymodbus` com o campo. Controles, relógios e cenários internos de ensaio pertencem ao servidor.
- Cada IHM define sua cadência, apresenta qualidade e idade e envia intenções por REST. O Streamlit tem um trabalho de comunicação por sessão. O ScadaBR usa o Retriever e o HTTP Sender. Seus eventos e configurações ficam no Derby privado.
- A composição concreta monta o grafo uma vez por classe e processo ou contexto. A boundary obtém a composition sem argumentos. Tipos de domínio, bibliotecas de drivers e conexões pertencem à aplicação que os cria. Use casos públicos, DTOs neutros e interfaces da raiz de `Tools/`. Coloque transformação de coleções nas ferramentas.

## Alterações recorrentes

| Mudança | Onde editar e como comprovar |
|---|---|
| Tag, tipo ou escala | Comece nos contratos dos fornecedores, atualize o mapa e vetores, o codec do backend, a evolução do esquema quando houver coluna nova, o catálogo e as duas projeções de tela. Confira endereços, limites e matriz atual/histórica nos testes de contratos e de cada aplicação. Uma quebra de compatibilidade exige versionamento do contrato. |
| Modelo ou regra | Altere a entidade do tanque e seu ensaio de fronteiras. Atualize equação, unidades, amostragem, tabela de referência e regras em `src/Docs/Arquitetura.md`. Verifique concorrência, saturação, confirmação e passividade. |
| Banco ou auditoria | Use base temporária. Adicione criação ou verificação de esquema com versão, transação e caminho de reversão; teste falha antes e depois da escrita, deduplicação e reinício. Este projeto não mantém banco antigo nem conversão de dados anteriores. |
| IHM, alarme ou comando | Consulte o perfil ISA e edite a aplicação consumidora. Verifique normal, alarme ativo/normalizado/reconhecido, dado antigo, falta de comunicação e pedido incerto. Mantenha os 18 gráficos por IHM e sua identificação acessível. |
| Objetos do ScadaBR | Trabalhe em cópia do volume Derby ou num projeto Compose de ensaio. Exporte antes da alteração, reimporte em outra base e opere as vistas/controles. A fonte é `src/Apps/IhmScadaBR/Config/projeto.json`; a exportação de runtime fica em `.operacao/exportacoes/`. |
| Implantação ou pacote | Atualize `src/Docker/` e `src/Scripts/`, verifique isolamento das duas redes e mounts, execute o roteiro após extrair o ZIP em nova pasta. Confira os hashes, o cenário de restauração e a apresentação. |

## Verificação e manutenção

Os testes de cada aplicação têm instruções em `src/Tests/`. Os ensaios integrados atuam em instalações de teste com variáveis e volumes próprios. Rode os testes locais aplicáveis, a auditoria de arquitetura e o ensaio integrado afetado. Registre o esperado, o observado e os comandos em `dist/verificacao/aceite/`. Preserve os resultados finais de restauração em `dist/verificacao/` fora da pasta compactada. `.opencode/` e `.wop/` são ferramentas e estado local de planejamento; não entram na distribuição nem no commit final.

Ao criar ou mudar arquivos, atualize o inventário do README no diretório correspondente. Documente em estilo Google as entradas, retornos e falhas de funções Python, inclusive auxiliares complexos. Explique no código decisões que afetam aquisição, concorrência, deduplicação e evolução do esquema. Execute `python -B src/Tests/Entrega/editorial.py` na raiz, e confira a distribuição em nova pasta antes de anunciar o aceite.

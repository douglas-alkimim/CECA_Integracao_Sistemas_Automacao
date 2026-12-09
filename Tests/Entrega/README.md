# Verificação da entrega

`editorial.py` percorre o projeto ou uma raiz fornecida por `--raiz`, localiza cada README e confere os filhos imediatos, inclusive configuração oculta. O auditor inspeciona os módulos, classes e funções de produção em `Apps/` e `Infrastructure/`, incluindo os auxiliares privados. Verifica as seções aplicáveis e o apontamento de `CLAUDE.md`. Execute `python -B Tests/Entrega/editorial.py` na raiz. Saída zero indica que todas as verificações passaram.

`ensaio.py` usa o [roteiro da apresentação](../../docs/apresentacao.md), voz pt-BR do Windows e Chromium para cronometrar a fala junto às ações reais nas duas IHMs da bancada restaurada. Execute conforme as instruções ao final do roteiro. A opção `--preflight` reproduz uma frase curta para verificar a voz e o navegador em separado.

`restauracao.py` confere a exportação nativa, as aquisições e a persistência no projeto de ensaio já iniciado. As fases `inicio`, `antes-reinicio` e `depois-reinicio` geram recibos JSON no diretório escolhido por `--saida`. Configure `COMPOSE_PROJECT_NAME` e `TQ_TEST_API` para selecionar a bancada. Consulte os parâmetros com `python Tests/Entrega/restauracao.py --help`.

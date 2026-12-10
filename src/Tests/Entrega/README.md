# Verificação da entrega

`editorial.py` percorre o projeto ou uma raiz fornecida por `--raiz`, localiza cada README e confere os filhos imediatos, inclusive configuração oculta. O auditor inspeciona os módulos, classes e funções de produção em `src/Apps/`, incluindo os auxiliares privados. Verifica as seções aplicáveis e o apontamento de `CLAUDE.md`. Execute `python -B src/Tests/Entrega/editorial.py` na raiz. Saída zero indica que todas as verificações passaram.


`restauracao.py` confere a exportação nativa, as aquisições e a persistência no projeto de ensaio já iniciado. A importação e a comparação da reexportação usam `src/Apps/IhmScadaBR/Config/projeto.json`, parametrizado com a URL pública e o período do ensaio; não há fixture duplicada. As fases `inicio`, `antes-reinicio` e `depois-reinicio` geram recibos JSON no diretório escolhido por `--saida`. Configure `COMPOSE_PROJECT_NAME` e `TQ_TEST_API` para selecionar a bancada. Consulte os parâmetros com `python src/Tests/Entrega/restauracao.py --help`.

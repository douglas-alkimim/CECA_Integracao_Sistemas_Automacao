# Verificação da entrega

`editorial.py` percorre o projeto ou uma raiz fornecida por `--raiz`, localiza cada README e confere os filhos imediatos, inclusive configuração oculta. Em `src/Data/` somente o README é versionado. O banco e os diários do SQLite ficam fora do inventário. O auditor inspeciona os módulos, classes e funções em `src/Apps/`, `src/Scripts/` e `src/Tests/`, incluindo os auxiliares privados. Verifica as seções aplicáveis e o apontamento de `CLAUDE.md`. Execute `python -B src/Tests/Entrega/editorial.py` na raiz. Saída zero indica que todas as verificações passaram.


`restauracao.py` confere a exportação nativa, as aquisições e a persistência no projeto de ensaio já iniciado. O teste compara a reexportação com `src/Apps/IhmScadaBR/Config/projeto.json` após ajustar a URL pública e o período da bancada. As fases `inicio`, `antes-reinicio` e `depois-reinicio` geram recibos JSON no diretório escolhido por `--saida`. Configure `COMPOSE_PROJECT_NAME` e `TQ_TEST_API` para selecionar a bancada. Consulte os parâmetros com `python src/Tests/Entrega/restauracao.py --help`.

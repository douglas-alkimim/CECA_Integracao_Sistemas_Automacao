# Ensaios de aquisição nas quatro aplicações

O ensaio abre sessões de operador das duas IHMs, altera os controles reais de aquisição e conta os pedidos do backend, os ciclos do servidor Modbus e as amostras no SQLite. A leitura do banco usa uma conexão em modo somente leitura dentro do contêiner do backend. A consulta de saúde, última amostra, histórico e a observação dos logs são passivas. A conta nativa do ScadaBR volta ao estado de coleta inicial ao encerrar a prova.

`resultado.json` guarda os instantes, intervalos observados, todas as linhas SQLite da execução e os registros HTTP e de campo pertinentes. Os deltas de cada janela indicam quantos GETs vieram de cada IHM e quantas amostras e etapas físicas corresponderam. A fase de transição ao pausar uma IHM é delimitada separadamente. Os IDs são contíguos e crescentes e cada campo das linhas é comparado à projeção REST no histórico. As medianas observadas excluem os intervalos entre fases em que uma fonte estava pausada.

## Resultado na imagem final

Em 7 de dezembro de 2026, às 12h03 de São Paulo, a versão assíncrona do Streamlit completou o ensaio. O backend registrou **20 aquisições HTTP**, o campo registrou **20 avanços** e o SQLite recebeu **20 linhas**, de ID 441 a 460. O histórico REST reproduziu cada campo das 20 medições. A mediana entre chegadas durante os períodos ativos foi de 2.001 ms para o ScadaBR e 997 ms para o Streamlit.

| Janela | GETs do ScadaBR | GETs do Streamlit | Passos no campo | Linhas SQLite |
|---|---:|---:|---:|---:|
| Ambas pausadas, oito rodadas de consultas passivas | 0 | 0 | 0 | 0 |
| Somente ScadaBR | 3 | 0 | 3 | 3 |
| Somente Streamlit | 0 | 3 | 3 | 3 |
| As duas IHMs ativas | 4 | 6 | 10 | 10 |
| Transição até a confirmação da pausa* | 1 | 1 | 2 | 2 |
| ScadaBR ativo após a confirmação da pausa de Streamlit | 2 | 0 | 2 | 2 |

*A janela de transição abrange a interação com o controle e sua confirmação. O registro completo guarda a origem e o instante de cada pedido, inclusive os que chegaram nessa janela.*

Imagens Docker identificadas pelo SHA-256 da configuração em execução:

| Serviço | SHA-256 |
|---|---|
| streamlit | `a6350e1d4c7ec4a2f1105cba1d23a31d7c9211f32371a53700fb1b92a5195ae4` |
| scadabr | `d3eecf0ffe54b4eea9d0486f468a5bdae0ac0662c46de516535d18b37f2e1faf` |
| backend | `f34eb272866024a9afd8af93c241c592e5cb841e09fa86d7a87e55149d8d985d` |
| campo | `683fb25b586cb39de5bf1a61525e1c09ceb893ec9891ef2d8f6adeacfd11e178` |

## Reprodução

Usar a bancada integrada exclusiva, com a API na porta 19300, Streamlit em 19301 e ScadaBR em 19302, identificado pelo projeto Compose `tq100-w003`. Disponibilizar Playwright e Chromium para Node. Fechar outras sessões ativas de Streamlit desta bancada. A partir da raiz de Douglas, executar:

```powershell
$env:COMPOSE_PROJECT_NAME = 'tq100-w003'
node Tests/Integracao/cadencias.cjs
```

Quando necessário, definir `NODE_PATH` para a pasta que contém Playwright, `CHROMIUM_PATH` para o navegador instalado e `CAD_BACKEND`, `CAD_STREAMLIT` ou `CAD_SCADA` para outras portas locais do mesmo projeto. A variável `TQ_PERIODO_SCADA=2` na implantação programa o Retriever a cada dois segundos. A prova seleciona um segundo no Streamlit e mantém ambas as IHMs pausadas por pelo menos dois períodos da mais lenta.

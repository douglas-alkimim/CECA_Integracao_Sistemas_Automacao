# Aceite do TQ-100

Revisão de 14 de dezembro de 2026. O [enunciado](trabalho.pdf) orienta a avaliação. A [introdução](EntendaOProjeto.md) explica o caminho dos dados e o [roteiro](ComoApresentar.md) reserva 20 minutos para apresentação individual. Os ensaios usaram projetos Docker, portas e volumes próprios, com Chromium em 1440 × 1080.

## Requisitos e evidências

| Requisito | Verificação realizada | Resultado |
|---|---|---|
| Contexto e variáveis, pág. 3 | Comparar [catálogo](../Apps/Backend/Contracts/catalogo.json), mapa, tipos, unidades e faixas com as telas. | Nove variáveis do tanque, cinco analógicas e quatro discretas. Dois bits adicionais indicam proteção. |
| Automação, pág. 4 | Testar [R1 a R6](Arquitetura.md#planta-e-regras) abaixo, no limite e acima dos limiares. | Histerese da principal, reserva, válvula e duas proteções conferidas, inclusive retenção de pressão. |
| Campo e FastAPI, pág. 4 | Comparar os vetores no fio, leituras do cliente independente, eco de escrita e confirmação. | FC01–06 verificadas. O backend usa o contrato v2. Em perda de eco, o resultado do pulso fica incerto. |
| Geração por requisição, pág. 5 | Avançar o relógio de teste sem tocar a memória. Escrever após dez períodos e ler concorrentemente três períodos depois. | Zero cálculos em repouso, dez antes da ordem, mais três no acesso seguinte. Cinquenta leituras simultâneas devolveram uma única fotografia. |
| Período por IHM, pág. 5 | Pausar as fontes separadamente e juntas. Contar pedidos, FC04 e linhas de medições. | As medianas foram 2,009 s no Streamlit e 5,006 s no ScadaBR. Veja os contadores abaixo. |
| SQLite, pág. 5 | Confrontar aquisições, data, hora e leituras persistidas. Reiniciar o backend e consultar por SQL e REST. | As 8 medições e os 4 eventos de referência permaneceram idênticos em SQL e REST após o reinício. Houve confirmações das duas origens. |
| Duas IHMs, págs. 3 e 6 | Comparar tags, valores, horários e marcadores de cada gráfico com o histórico da API. Exercitar as duas vistas e o recorte de um minuto. | 9 atuais e 9 históricos por IHM, 36 de 36 conferidos em operação. |
| Operação, pág. 3 | Exercitar o [perfil de IHM](Operacao.md), modos, reconhecimento, proteção, falhas de campo e API e retorno. | Condição ativa reconhecida permanece indicada. As telas identificam o último dado válido e bloqueiam comandos sem qualidade. O histórico continua disponível quando só o campo falha. |
| Fronteiras, pág. 7 | Inspecionar imagens, redes, volumes, imports e conectividade TCP. Parar o campo local e mudar o destino do backend. | Somente o backend alcançou a porta de campo. As IHMs mantiveram os 36 gráficos e quatro comandos confirmados com o equipamento de teste independente. |
| ScadaBR, pág. 8 | Importar a [exportação nativa](../Apps/IhmScadaBR/Config/projeto.json), reexportar, reimportar em outra instância e operar. | Duas vistas, duas fontes, 13 pontos, cinco detectores, um publicador e uma lista de leitura conferidos. |

## Aquisições observadas

Ensaio sem envio de comandos. Em uma pausa simultânea de pelo menos 11,1 s foram feitas 17 rodadas de três consultas passivas, totalizando 51 requisições a `/saude`, `/planta/medicoes/ultima` e `/planta/medicoes/historico`. Cada linha abaixo corresponde a uma janela separada.

| Fontes | Aquisições REST | Leituras FC04 | Novas medições |
|---|---:|---:|---:|
| Ambas pausadas | 0 | 0 | 0 |
| ScadaBR | 3 | 3 | 3 |
| Streamlit | 2 | 2 | 2 |
| Ambas ativas | 8 | 8 | 8 |
| ScadaBR após pausar Streamlit | 2 | 2 | 2 |

Uma aquisição bem-sucedida persiste uma medição. A quantidade de intervalos físicos depende do tempo transcorrido. Apenas o servidor conhece essa conta. Comandos podem usar leituras adicionais de confirmação sem criar amostras. Consultas à última medição e ao histórico utilizam somente a supervisão.

## Inicialização e histórico externo

O [backend](../Apps/Backend/main.py) registra cinco roteadores. Os 13 pares de método e caminho coincidem com a versão anterior e com o contrato OpenAPI. As quatro entradas foram exercitadas na instalação limpa, incluindo o carregamento de `main.js` pelas vistas do ScadaBR.

O teste `dados.py isolamento` confirmou que somente o backend monta a pasta do SQLite em `/Data`. O teste `dados.py dados` parou a API, abriu `.operacao/<projeto>/Data/database.db` no computador e verificou a integridade do SQLite. A API devolveu a mesma medição após a recriação do contêiner.

Na instalação limpa, o Compose padrão criou `src/Data/database.db`. Depois do ensaio de reinício, com as coletas ainda ativas, o histórico chegou a 19 medições e 4 eventos. Com os contêineres parados, o backend nativo leu o mesmo arquivo e a API devolveu os mesmos registros. A recriação de todos os contêineres preservou os dados de referência. Consulte as [instruções de cópia e recuperação](../Data/README.md).

Em uma instalação existente, as duas vistas ScadaBR ainda apontavam para a porta 18000. Os [scripts de inicialização](../Scripts/README.md) salvaram as vistas antigas e corrigiram a porta para 8000 e o período para 5 s. A reexportação confirmou que somente `GV_PLANTA_SUP` e `GV_PLANTA_HIST` mudaram entre os 19 objetos do projeto. A segunda inicialização não regravou as vistas. As duas IHMs indicaram qualidade boa no navegador.

## Reprodução

1. Prepare o ambiente e execute os [testes locais](../Tests/README.md). Foram aprovados 7 de contratos, 11 do equipamento, 12 do backend, 7 do Streamlit, 4 do ScadaBR e 10 de arquitetura e projeções, totalizando **51 testes**.
2. Execute `python -B src/Tests/Entrega/editorial.py` na raiz. A auditoria encontrou 65 pastas, 188 entradas inventariadas, 69 módulos Python e 402 definições, sem divergências nas verificações automáticas.
3. Siga os ensaios individuais de [Streamlit](../Tests/IhmStreamlit/README.md) e [ScadaBR](../Tests/IhmScadaBR/README.md). Depois use o [roteiro integrado](../Tests/Integracao/README.md) para verificar as cadências, telas, bloqueios, alarmes, isolamento e substituição.
4. Em uma pasta nova com os arquivos de projeto e volumes novos, faça `build` e `up` conforme o [README](../../README.md). Use [restauracao.py](../Tests/Entrega/README.md) com `--saida dist/verificacao/limpo` nas fases `inicio`, `antes-reinicio` e `depois-reinicio`. Entre as duas primeiras opere as duas telas. Entre as duas últimas reinicie somente o backend e aguarde a prontidão.

## Alcance

A avaliação ISA-101 segue o perfil acadêmico descrito em [Operação](Operacao.md). As evidências cobrem as tarefas exercitadas no navegador. Não houve certificação formal, ensaio de campo com equipamento físico ou cronometragem de uma apresentação oral. O segundo servidor Modbus implementa o mesmo contrato de endereços, funções, escalas, tipos e comandos.

A entrega combinada é pelo Git. A configuração nativa, os recursos do painel e o código acompanham o repositório. A instalação limpa usou uma cópia dos arquivos de projeto, incluindo os novos ainda em preparo para o commit. Os ensaios gravam os resultados locais em `dist/verificacao/`, fora do Git. O registro do teste de armazenamento externo fica em `dist/verificacao/aceite/entradas/`.

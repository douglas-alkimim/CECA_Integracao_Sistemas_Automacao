# Aceite técnico da entrega

Em 09/12/2026, a entrega foi extraída em uma pasta nova com espaços no caminho e operada com dois volumes próprios. O projeto Compose `tq100-entrega-1209` publicou backend, Streamlit e ScadaBR apenas no loopback. O ZIP final tem **242 arquivos** e SHA-256 `df5f485dc9b6e352da76cd5dc45b713dca1aad4a3445283caf5a6e1e586628d8`.

| Requisito | Resultado observado | Evidência |
|---|---|---|
| Remoção dos resíduos antigos | `api/`, fixtures, acervo de código antigo e evidências históricas ausentes da árvore e do ZIP. | [Extração](extracao.json) e [regressões](regressoes.md) |
| Banco novo | Esquema v2, primeira aquisição com ID 1, sem tabelas de compatibilidade. Base antiga é recusada. | [Início](inicio.json) e [antes do reinício](sqlite-antes-reinicio.json) |
| Persistência e reinício | 23 medições e 4 eventos preservados após reiniciar os quatro serviços; 33 aquisições na nova janela. | [Antes](antes-reinicio.json) e [depois](depois-reinicio.json) |
| ScadaBR em base nova | Duas vistas, duas fontes, 13 pontos, cinco detectores, um publicador e uma lista, reexportados da instância. | [Reexportação](reexportacao.json) |
| Isolamento | As IHMs não alcançam o campo; o backend é o único serviço com `/dados` e acesso TCP ao equipamento. | [Isolamento](../../docs/aceite/integracao/isolamento.json) |
| Funcionalidades atuais | 7 testes de backend, 7 de contratos, 6 do servidor, 6 do Streamlit e 8 de arquitetura aprovados; 36 representações nas duas IHMs. | [Regressões](regressoes.md) |
| Documentação e guia | 64 pastas com README, 241 filhos inventariados e 0 divergências; guia com 9 páginas sem a frase antiga. | [Editorial](editorial.json) e [guia](../../Guia_Planta_de_Nivel.pdf) |
| Distribuição | ZIP com raiz única, manifesto e SHA-256 verificados; extração nova com os quatro serviços saudáveis. | [Instalação](instalacao.json), [serviços](servicos.json) e [SHA-256](zip.sha256) |

## Distribuição e repetição

Foram extraídos 242 arquivos em uma pasta nova. Os volumes `tq100-entrega-1209_dados` e `tq100-entrega-1209_supervisao` foram criados do zero. Após `parar`, `iniciar` e `exportar`, o SQLite e o ScadaBR conservaram as medições, eventos e objetos nativos.

O aceite usa o [README da raiz](../../README.md) para iniciar a instalação e o [verificador de restauração](../../Tests/Entrega/restauracao.py) para repetir as três fases. O [roteiro de apresentação](../../docs/apresentacao.md) permanece como documento de operação, mas o ensaio narrado não foi concluído nesta revisão e seus artefatos foram removidos por decisão do solicitante.

## Arquivos desta verificação

| Registro | Conteúdo |
|---|---|
| [extracao.json](extracao.json) | Hash do ZIP, contagem de membros, raiz única e ausência de caminhos antigos. |
| [editorial.json](editorial.json) | Inventários e docstrings da cópia extraída. |
| [instalacao.json](instalacao.json) e [servicos.json](servicos.json) | Projeto Compose, volumes, redes, imagens, saúde e montagens. |
| [inicializacao.log](inicializacao.log) | Saída da construção e da primeira inicialização. |
| [inicio.json](inicio.json), [antes-reinicio.json](antes-reinicio.json) e [depois-reinicio.json](depois-reinicio.json) | Contagens, persistência e eventos das duas janelas. |
| [reexportacao.json](reexportacao.json) | Objetos nativos recuperados da instância restaurada. |
| [regressoes.md](regressoes.md) | Resultado das suítes independentes. |

# Aceite técnico da entrega de Douglas

Em 07/12/2026, a restauração do [ZIP de Douglas](../Integracao_Douglas.zip) passou nos treze requisitos do plano WOP `ad5dde96-2963-460e-b1fa-d153af289df3`. A apresentação técnica individual durou **8 min 12,7 s**, incluindo narração por voz sintetizada em português do Brasil e operação real do Streamlit e ScadaBR em Chromium. O cronômetro compreendeu a reprodução a 1× e a espera pelas ações nas telas. A preparação das imagens precedeu a exposição. A apresentação pessoal e o envio acadêmico cabem a Douglas.

| ID | Requisito e resultado | Comprovação |
|---|---|---|
| R001 | Nove tags de processo e seis regras de controle e proteção ensaiadas pelos limites. | [Ensaios do equipamento](../../docs/aceite/servidor/README.md) e [catálogo](../../Apps/Backend/Contracts/catalogo.json) |
| R002 | Na qualificação, dez aquisições de cada IHM produziram 20 passos e 20 registros completos. Oito rodadas de consultas passivas preservaram os contadores. | [Pedidos, cadências e SQL](../../docs/aceite/integracao/cadencias/resultado.json) |
| R003 | As duas IHMs acessam somente os serviços REST de processo. O backend acessa o equipamento por Modbus TCP e a base de medições por SQLAlchemy. O equipamento fica na rede interna. | [Provas negativas de rede e volumes](../../docs/aceite/integracao/isolamento.json) e [instalação final](servicos.json) |
| R004 | Um equipamento Modbus alternativo respondeu às mesmas operações de leitura e comando. O backend confirmou SP de 66,4% e voltou ao campo original pela configuração. | [Substituição, amostras e intenção](../../docs/aceite/integracao/dados-e-reinicio.json) |
| R005 | A migração preservou as 25 medições originais. Após reiniciar os quatro serviços, SQL e REST recuperaram as 221 medições e os 4 eventos capturados ao término do ensaio. | [Fotografia antes do reinício](sqlite-antes-reinicio.json) e [verificação posterior](depois-reinicio.json) |
| R006 | Na cópia extraída, cada IHM exibiu os nove indicadores atuais e as nove tendências. O avaliador confrontou os 36 resultados com amostras de referência. | [Matriz e capturas](apresentacao/operador/restauro.md) |
| R007 | As tarefas do perfil acadêmico ISA-101 exercitaram reconhecimento, normalização, recusas, indisponibilidade, conservação da última leitura e retorno. | [Filosofia](../../docs/filosofia-ihm.md) e [rodada de alarmes e falhas](../../docs/aceite/integracao/telas/alarmes.md) |
| R008 | A planta de 20 m³ usa G(s)=5/s com retenção de ordem zero e saturação. A comparação numérica inclui entradas positivas, negativas, equilíbrio e os dois limites. | [Modelo, regras e unidades](../../docs/arquitetura.md) e [oráculo de degrau](../../Tests/Contratos/degrau.json) |
| R009 | Os 46 itens do checklist Vulcan foram revisados. Oito testes verificaram dependências, composition, concorrência, falha/retentativa e encerramento. | [Revisão por regra](../../docs/aceite/integracao/vulcan.md) e [regressão final](regressoes.md) |
| R010 | As duas IHMs confirmaram pedidos por UUID na extração. Eventos confirmados do Streamlit [1, 4] e do ScadaBR [2, 3] permaneceram após reinício. Recusas e rearme foram também exercitados na integração. | [Comandos do ZIP](apresentacao/operador/restauro.json) e [ensaio de alarme](../../docs/aceite/integracao/telas/alarmes.md) |
| R011 | 69 diretórios mantidos têm README. 217 definições Python de produção foram conferidas em 38 módulos. O guia ilustrado foi atualizado e o CLAUDE aponta ao AGENTS. | [Auditoria da cópia extraída](editorial.json) e [guia ilustrado](../../Guia_Planta_de_Nivel.pdf) |
| R012 | O ZIP foi extraído em caminho novo com espaços; os quatro serviços entraram em operação com dois volumes novos. O ambiente voltou após parada completa com histórico e vistas preservados. | [Instalação e volumes](instalacao.json), [inventário](servicos.json) e [reinício](depois-reinicio.json) |
| R013 | ZIP com raiz única, exportação nativa, recursos gráficos, dependências declaradas e roteiro. Reimportação efetiva, operação das duas IHMs e exposição dentro dos vinte minutos. | [Reexportação da cópia instalada](reexportacao.json), [SHA-256](../Integracao_Douglas.zip.sha256) e [ensaio cronometrado](apresentacao/apresentacao.md) |

## Distribuição e repetição do ensaio

Foram extraídos e conferidos 267 arquivos. O SHA-256 do ZIP é `2964b9fe7f6d1c50a53f6204c88ca03c30717636a5e0f604e4aa04c5facabfc9`. O [manifesto](../MANIFESTO.sha256) lista a soma de cada membro. As referências do anexo original a P0, P1 e P2 são externas ao projeto; os 176 links locais restantes foram resolvidos.

A instalação partiu da [exportação nativa](../../Entrega/scadabr.json), SHA-256 `2946521771251aa7572ddf17ecad65db1655fa5c4bea5edc63119991a161c057`. A bancada de integração gerou-a com período de 2 s. O [inicializador](../../Infrastructure/operar.ps1) aplicou o valor padrão de 5 s na instalação limpa. A comparação incluiu todos os atributos dos objetos e verificou a única parametrização esperada. O [artefato reexportado](reexportacao.json) contém duas vistas, duas fontes, treze pontos, cinco detectores nativos, um publicador e uma lista, além da referência ao fundo `uploads/fundo-tq100.png`.

Até a fotografia anterior ao reinício, as leituras de ScadaBR (109) e Streamlit (87) produziram 196 passos de campo e 196 linhas novas no SQLite. As 25 linhas da migração foram contadas separadamente. O script comparou cada linha de medição e evento por ID, incluindo os valores e os instantes.

Use o [README da raiz](../../README.md) para iniciar a instalação. O [roteiro de apresentação](../../docs/apresentacao.md) explica como reproduzir a parte cronometrada. Na pasta extraída, com `COMPOSE_PROJECT_NAME`, `TQ_TEST_API` e as portas apontando para a bancada, o [verificador de restauração](../../Tests/Entrega/restauracao.py) aceita, em ordem, `inicio`, `antes-reinicio` e `depois-reinicio` com o mesmo diretório em `--saida`. Entre as duas últimas fases, execute `parar`, `iniciar` e `exportar` pelo inicializador.

## Arquivos desta verificação

| Registro | Conteúdo |
|---|---|
| [extracao.json](extracao.json) e [editorial.json](editorial.json) | Integridade dos arquivos extraídos, links locais, inventários e documentação. |
| [instalacao.json](instalacao.json), [inicializacao.log](inicializacao.log) e [servicos.json](servicos.json) | Novo projeto Compose, criação de volumes, saúde e redes efetivas das imagens. |
| [inicio.json](inicio.json) e [reexportacao.json](reexportacao.json) | Primeira medição dos contadores e objetos recuperados do ScadaBR instalado. |
| [apresentacao](apresentacao/README.md) | Relatório de tempos, reprodução de voz, ações dos dois supervisórios e capturas. |
| [antes-reinicio.json](antes-reinicio.json), [sqlite-antes-reinicio.json](sqlite-antes-reinicio.json) e [depois-reinicio.json](depois-reinicio.json) | Contagens e comparação de registros e comandos entre as duas inicializações. |
| [regressoes.md](regressoes.md) | Resultado das suítes independentes depois da revisão editorial. |

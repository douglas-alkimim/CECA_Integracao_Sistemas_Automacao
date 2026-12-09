# Projeto nativo do ScadaBR

`scadabr.json` é a exportação do TQ-100 obtida da instalação `tq100-w003` em 07/12/2026 às 12h11 (Brasília), após os ensaios com as duas IHMs. O ScadaBR 1.2 executava o WAR derivado de `cmdviegas/scadabr:1.2`, digest da imagem base `sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9`. A operação administrativa `./Infrastructure/operar.ps1 exportar` solicitou os objetos ao servidor e selecionou os XIDs deste projeto.

| Conteúdo da exportação | Quantidade |
|---|---:|
| Vistas gráficas de supervisão e histórico | 2 |
| Fontes HTTP Retriever e virtual | 2 |
| Pontos de dados | 13 |
| Detectores nativos associados aos pontos | 5 |
| Publicador HTTP Sender | 1 |
| Lista de observação | 1 |

SHA-256 do JSON: `2946521771251aa7572ddf17ecad65db1655fa5c4bea5edc63119991a161c057`. A [cópia de referência](../docs/aceite/integracao/exportacao-referencia.json) guarda a exportação obtida ao fechar a integração.

Em uma cópia recém-extraída da entrega, `./Infrastructure/operar.ps1 iniciar` importa este arquivo automaticamente na primeira abertura. A imagem inclui o [fundo, os gráficos e os controles do projeto](../Apps/IhmScadaBR/recursos/README.md). O instalador configura a URL interna do backend e o período de coleta escolhido para o ambiente (5 s por padrão, 2 s na bancada de qualificação). Alterações feitas em uma instalação existente persistem em seu volume. Para reimportar explicitamente os objetos, exporte a configuração vigente antes e execute `./Infrastructure/operar.ps1 importar`. O [modelo de desenvolvimento](../Apps/IhmScadaBR/projeto.json) permanece disponível para manutenção.

# Aceite individual da IHM ScadaBR

Em 07/12/2026, o ScadaBR 1.2 foi testado com a API REST de ensaio, em Chromium 158, com resolução 1440 × 1080, fuso America/Sao_Paulo e aquisição programada a cada 2 s. A [bancada](../../../Tests/IhmScadaBR/README.md) contém os comandos exatos e as asserções. A aplicação foi instalada em base nova, atualizada a partir de uma cópia do projeto original e restaurada a partir de uma exportação em outra instância.

| Arquivo | O que foi observado |
|---|---|
| `limpa.json` | Exportação nativa da primeira instalação limpa. |
| `exportacao.json`, `reimportada.json` | Objetos ativos do TQ-100 exportados após a migração e após reimportar em outra base. Incluem as duas vistas, duas fontes, 13 pontos, um publicador e uma lista de observação. |
| `legado-valores.json`, `migracao.json` | Valores reais da cópia legada e resultado da comparação por XID, instante e valor. A fonte antiga foi arquivada desabilitada. |
| `navegador.json` | Valores e quantidade de marcadores dos gráficos de cada instalação, versão, dimensões, comandos observados com UUID e reenvios. |
| `normal.png`, `restaurada.png` | Nove indicadores instantâneos, sinótico, qualidade da amostra e controles. |
| `tendencias.png`, `tendencias-restauradas.png` | Nove gráficos com dados. Grandezas contínuas têm trajetória linear, estados e referência têm patamares. |
| `pausa.png`, `falha.png`, `recuperacao.png` | Efeito sobre os controles e visibilidade da qualidade e última leitura. |
| `alarme-reconhecido.png` | Nível muito alto permanece ativo após o operador reconhecer o alarme. |
| `recusa-auto.png` | O equipamento mudou para AUTO durante uma solicitação; a operação foi recusada e a bomba permaneceu ligada. |
| `rearme-bloqueado.png`, `rearme-disponivel.png`, `rearme-incerto.png` | Proteção retida com 5,1 bar e com 4,9 bar; perda de resposta após aplicação e resultado incerto correlacionado à intenção. |

As aquisições vieram do HTTP Retriever. O navegador consultou passivamente a amostra na memória do ScadaBR, o histórico REST e o resultado de cada UUID. A troca de vistas utilizou o seletor real do supervisor. A pausa desabilitou somente a fonte de aquisição. O segundo clique no ícone retomou a coleta. Na falha exclusiva do histórico, a supervisão continuou apresentando a qualidade da leitura atual.

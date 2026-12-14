# API REST do TQ-100 · versão 2

[openapi.json](openapi.json) descreve os métodos, esquemas, códigos e exemplos. [catalogo.json](catalogo.json) é o vocabulário operacional das duas IHMs. Os ensaios em `src/Tests/Contratos/` partem de valores fixos. O adaptador de formulário foi caracterizado com o HTTP Sender do ScadaBR 1.2.

## Aquisição e relógio

Somente `GET /planta/medicoes/atual?origem=streamlit` (ou `scadabr`) adquire uma fotografia e devolve uma linha já confirmada no SQLite. Cada pedido tem exatamente uma tentativa de campo. Proibir cache (`Cache-Control: no-store`), prefetch, retry de transporte e aquisição por renderização. Perder uma resposta pode deixar uma linha confirmada sem entrega à IHM. Consultar `/planta/medicoes/ultima` ou o histórico e aguardar a próxima coleta. Falha de persistência deixa uma lacuna, mesmo se o dispositivo já atendeu a leitura. Uma falha não cria uma amostra preenchida com os últimos valores.

`id` ordena as aquisições aceitas sob o lock do único worker. `instante` é RFC 3339 com offset, obtido no backend. `data` e `hora` usam America/Sao_Paulo com precisão de microssegundos. O histórico busca os últimos N IDs e os devolve em ordem crescente. Uma amostra íntegra traz `qualidade="boa"`. A IHM calcula idade e avalia a falha de comunicação atual independentemente da qualidade registrada na última amostra. `/saude`, catálogo, última amostra, histórico, feedback e auditoria são passivos. Coleções sem registros devolvem []; busca da última sem registro retorna 204.

`GET /planta/medicoes/ultima?origem=scadabr` acompanha a tentativa mais recente do Retriever no worker em execução. Responde 204 antes da primeira tentativa, 503 depois de falha e 200 após sucesso. As demais origens têm a mesma semântica. Sem o parâmetro, a consulta devolve a última linha global do SQLite. A aquisição usa GET por compatibilidade com o Retriever nativo e persiste uma amostra por requisição bem-sucedida.

## Intenções e confirmação

Ação deliberada gera UUID novo. Para JSON enviar `X-Intencao` e `X-Origem: streamlit` (ou `operador`). Exemplos de corpos:

| POST em /planta/comandos/ | Corpo | Confirmação no equipamento |
|---|---|---|
| modo | `{"automatico":false}` | Modo efetivo em manual. |
| equipamento | `{"equipamento":"bomba_1","ligar":true}` | Estado efetivo do atuador escolhido. Também se aceitam bomba_2 e valvula_saida. |
| setpoint | `{"valor":62.5}` | SP efetivo em décimos. Aceitar de 20,0 a 90,0 em passos de 0,1. |
| rearme | `{}` | Eco do pulso e condição de pressão confirmada segura. Registrar 1 como pedido, 0 como trip final quando confirmado. |

O adaptador `/planta/comandos/scadabr` traduz uma única intenção de formulário no mesmo caso público. O canal atribui a origem. Formato de bancada: `intencao=27d18f2a-e2ea-45cf-8634-71c6da0c971c%7Crearme%7C1`. Para modo/atuador, 0 ou 1; para setpoint, percentual decimal; para rearme, 1. Rejeitar campos ou valores de operação inválidos. O HTTP Sender 1.2 pode agrupar no corpo várias ocorrências de `intencao`, inclusive um primeiro valor vazio. Ler todos os pares na ordem, descartar apenas sentinelas vazias e validar todo o lote antes de atuar. Apenas sentinelas retornam 204. Para várias intenções válidas, retornar 207 com `status` e `corpo` por intenção, na ordem de chegada. O runtime exige `changesOnly=false` para o ponto alfanumérico e `sendSnapshot=false`. Com a resposta perdida observou-se reenvio imediato do mesmo UUID. Ver o corpo literal em `src/Tests/Contratos/formularios.json` e as chegadas atuais em `dist/verificacao/aceite/scadabr/`. A origem identifica o canal da bancada, sem constituir identidade autenticada.

Gravar a intenção com chave única durável e conteúdo normalizado **antes** de escrever no campo. Uma repetição da mesma chave, origem, alvo e valor devolve o resultado já registrado sem nova atuação. Conteúdo divergente para chave existente gera 409. Ações intencionais iguais têm chaves distintas. Após reinício, uma intenção interrompida entre gravação e confirmação continua pendente/incerta e jamais é reenviada automaticamente. Leitura passiva reconcilia o estado observado sem atribuir autoria a um pulso perdido. A resposta ao pedido e `/planta/eventos` diferenciam o que foi solicitado e o que foi efetivamente confirmado. Para o ScadaBR, a tela correlaciona o UUID do clique com `/planta/comandos/intencoes/{intencao}` ou o resultado da origem. Um retorno de outro UUID nunca confirma o clique atual.

| HTTP | Situação | Ação da IHM |
|---|---|---|
| 200 | Campo e auditoria confirmados. | Mostrar solicitado, confirmado e instante. |
| 202 | Em processamento, escrita possivelmente aplicada ou falha de persistência após atuação. | Exibir pendente/incerto e consultar passivamente a intenção. O último registro durável pode permanecer pendente. |
| 409 | AUTO, proteção, rearme inseguro ou reutilização incompatível do UUID. | Exibir recusa e motivo, manter indicação do estado efetivo. |
| 422 | Tag, tipo, faixa, precisão ou chave inválida. | Identificar o campo ao operador. |
| 503 | Falha técnica de aquisição/consulta ou impossibilidade de enviar o comando. | Mostrar indisponibilidade, conservar última medição identificada e voltar a consultar passivamente. |

Os seis formulários de referência e seus contraexemplos estão em `src/Tests/Contratos/formularios.json`. A implementação valida o UUID, o alvo, a faixa e a precisão após decodificar o formulário. Grava e devolve a mesma recusa (409) ou indisponibilidade (503) para repetições da intenção já registrada. Um novo clique pode solicitar nova tentativa. Depois de uma falha no próprio armazenamento anterior ao envio, nenhum comando de campo foi emitido.

## Versão do contrato

O contrato v2 mantém os prefixos e os quatro comandos industriais. Clientes operacionais usam esta versão por causa das chaves de intenção, dos registros de confirmação e da projeção explícita do histórico. O backend não atende o contrato anterior. O contrato do operador contém apenas tags industriais, diagnósticos, dados reais de aquisição e auditoria. A configuração dos drivers pertence ao backend.

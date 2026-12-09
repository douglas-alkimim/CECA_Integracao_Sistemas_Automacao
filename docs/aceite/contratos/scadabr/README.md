# Bancada de compatibilidade do ScadaBR 1.2

Em 7 de dezembro de 2026, a vista de origem exibiu o nível fixo de 47,25% recebido por HTTP Retriever. O ensaio clicou duas vezes em **Solicitar rearme** pelo Chromium. A primeira solicitação sofreu perda da resposta TCP após o receptor aplicar o pulso. O HTTP Sender repetiu a solicitação com o mesmo UUID e o receptor conservou um único efeito. O segundo clique produziu outro UUID e um segundo efeito. Uma segunda instância recebeu a exportação, mostrou o mesmo nível e enviou um terceiro comando pelo botão restaurado.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `compose.yaml` | Duas instâncias independentes do ScadaBR, um receptor e portas de ensaio publicadas no loopback. |
| `entrada.json` | Ponto de nível, fonte HTTP, fonte virtual, ponto de intenção, publicador e vista submetidos ao importador nativo. |
| `receptor.py` | Substituto HTTP de ensaio. Fornece um valor fixo, registra os formulários, deduplica intenções na memória da bancada e provoca o fechamento da conexão solicitada. |
| `prova.cjs` | Prepara duas sessões de operador, importa pela interface DWR nativa, opera os botões pelo navegador e verifica os dados exportados. |
| `exportacao-origem.json` e `exportacao-restaurada.json` | Resultados de **Exportar JSON** obtidos nas duas instâncias, com os quatro grupos da bancada. A ordem de entidades em um grupo pode variar. O teste compara os conteúdos por XID e conserva a ordem dos componentes da vista. |
| `vista-origem.png` e `vista-restaurada.png` | Capturas reais da indicação de nível e do botão. |
| `resultado.json` | Versões, estado da instância vazia, retornos do importador, leituras e registros com corpos literais, UUID e resultado de cada aplicação. |

## Reprodução

Usar Docker Engine 28.3.3 com Compose v2.39.2, Node.js, Playwright 1.62.1 e Chromium. O ensaio usou Chrome 158.0.8127.108 do Windows. O diretório indicado por `NODE_PATH` deve conter o pacote Playwright. As duas instâncias usam a conta inicial de uma base de ensaio nova. Os comandos abaixo partem deste diretório.

```powershell
docker compose up -d --wait
node prova.cjs
docker compose down
```

Se a instalação do Playwright não trouxer o Chromium, definir `CHROMIUM_PATH` com o caminho do executável. Aguardar a página `/ScadaBR/login.htm` em ambas as portas 19481 e 19482 antes do ensaio. Para repetir, encerrar a bancada e criar novas instâncias com os mesmos comandos. O receptor escuta na porta 19483. A imagem do ScadaBR é `cmdviegas/scadabr:1.2`, digest `sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9`, com Tomcat 9.0.91.

## Interface observada

O publicador envia formulários `application/x-www-form-urlencoded` com uma ou mais ocorrências ordenadas de `intencao`. O valor tem formato `UUID|rearme|1`. O botão gera um UUID por clique com `crypto.randomUUID()` na origem local. O remetente pode reunir a sentinela vazia da inicialização e uma intenção no mesmo POST. A aplicação deve ignorar entradas vazias e tratar todo o lote preservando sua ordem. Um lote composto apenas de sentinelas é reconhecido com HTTP 204. O reenvio do mesmo UUID deve recuperar o resultado registrado pelo backend. O receptor desta bancada descarta o estado ao ser recriado.

O ponto virtual é `ALPHANUMERIC`, `settable`, com mudança `NO_CHANGE`. A configuração aceita usa `changesOnly=false`, `sendSnapshot=false` e `retries=0` no HTTP Retriever. Na tentativa com `changesOnly=true`, o log do ScadaBR registrou `AlphanumericValue has no double value` e o pulso não chegou. A opção por atualização entrega os comandos mesmo nessa versão. O log pode registrar a mesma mensagem na notificação de mudança alfanumérica, por isso a evidência de entrega vem do receptor.

# Ensaio individual do ScadaBR

Esta bancada usa duas instâncias reais do ScadaBR 1.2 e um substituto REST do tanque. As portas 19200, 19201 e 19202 ficam no loopback. O projeto Compose tem nome próprio. As bases de ensaio podem ser recriadas para repetir o teste.

| Arquivo | Responsabilidade |
|---|---|
| `compose.yaml` | Supervisores principal e restaurado, serviço de instalação e substituto REST. |
| `substituto.py` | Aquisições e eventos de referência, retorno correlacionado, falhas controladas e registro dos reenvios. |
| `navegador.cjs` | Opera o Chromium, confere a matriz dos gráficos e exerce estados, alarmes, comandos e falhas. |
| `verificar.py` | Verifica a atualização das vistas antigas, cópia de segurança, repetição da partida, conflitos e confirmação nativa com sessões simuladas. |

## Reprodução a partir da raiz do projeto

Para verificar a atualização sem Docker, execute `python -B src/Tests/IhmScadaBR/verificar.py` no ambiente dos [testes locais](../README.md), com Python 3.12 e PyYAML.

Instalar Docker Compose, Python 3, Node.js, Playwright e Chromium. O navegador foi testado com Playwright 1.62.1 e Chrome 158. Se Playwright estiver em outro diretório, definir `NODE_PATH` com sua pasta de módulos. Para usar o Chrome já instalado, configurar `CHROMIUM_PATH` com o executável.

```powershell
$compose = 'src/Tests/IhmScadaBR/compose.yaml'
docker compose -f $compose build scadabr instalador
docker compose -f $compose up -d backend scadabr restaurado
docker compose -f $compose run --rm instalador
docker compose -f $compose run --rm -e SCADABR_URL=http://restaurado:8080/ScadaBR -e PROJECT_FILE=/provas/exportacao.json -e EXPORT_FILE=/provas/reimportada.json instalador
node src/Tests/IhmScadaBR/navegador.cjs
docker compose -f $compose down
```

O primeiro instalador importa o projeto atual na instância principal e grava `dist/verificacao/aceite/revisao/scadabr/exportacao.json`. O segundo reimporta essa exportação em uma instância restaurada. O programa de navegador verifica a entrada única `main.js`, 9 indicadores e 9 tendências em cada uma das duas instalações, troca de vista, pausa/retorno da coleta, interrupções independentes de histórico e aquisição, ACK, condição de corrida de modo AUTO e os seis alvos de comando. O primeiro pulso de rearme é aplicado e tem sua resposta descartada; repetir o mesmo pedido não soma outro pulso, e um novo clique gera outro pedido. A comparação nativa do `restauracao.py` é derivada de `src/Apps/IhmScadaBR/Config/projeto.json`. Os arquivos resultantes ficam em `dist/verificacao/aceite/revisao/scadabr/`.

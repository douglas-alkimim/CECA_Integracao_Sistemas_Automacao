# Apresentação individual · Supervisão do tanque TQ-100

Trabalho de Douglas para 09/12/2026. O limite da apresentação é de 20 minutos. Cada bloco combina a fala em destaque com a ação a demonstrar. O cronômetro do ensaio inclui a narração reproduzida a velocidade normal e o tempo de espera das ações de operador.

Antes da exposição, iniciar os quatro serviços seguindo o [README do projeto](../README.md), importar a exportação nativa do ScadaBR e conferir a comunicação normal. Deixar abertas a supervisão do Streamlit, a vista do ScadaBR e o histórico da API. Durante a apresentação os únicos pedidos de comando são os da bancada acadêmica local.

## 1. Cenário e instrumentação

**Mostrar** o sinótico e percorrer o caminho da água da esquerda para a direita.

> Este é o meu trabalho de integração para supervisão de um tanque de nível. O tanque recebe água por duas bombas em paralelo, uma principal e outra de reserva. A água sai por uma válvula. A operação precisa conciliar capacidade de enchimento, consumo e proteção contra transbordamento e pressão alta. No sinótico, acompanhem o líquido desde as bombas até o tanque e depois até a saída.
>
> São nove variáveis. As cinco grandezas numéricas são nível em porcentagem, vazão de entrada, vazão de saída, pressão de recalque e referência de nível. As vazões são medidas em metros cúbicos por hora e a pressão em bar. Os quatro valores discretos indicam as duas bombas, a posição da válvula e o modo da estação. Cada indicação tem tag, escala ou texto de estado. As duas proteções aparecem como diagnósticos adicionais.

## 2. Modelo e aquisição

**Mostrar** a equação do balanço. Use como verificação numérica o degrau do [ensaio do modelo](../Tests/Contratos/degrau.json).

> No equipamento, o volume útil é de vinte metros cúbicos. A variação do volume é a vazão de entrada menos a vazão de saída. Ao expressar o nível em porcentagem e o tempo em horas, a função de transferência da vazão líquida para o nível é cinco dividido por ésse. O equipamento mantém a vazão constante no intervalo de cálculo de cinco minutos. A atualização discreta soma ao nível anterior cinco doze avos da vazão líquida e respeita os limites físicos de zero e cem por cento.
>
> Um exemplo permite conferir o sinal e a escala. Partindo de cinquenta por cento, com entrada líquida de seis metros cúbicos por hora, os três níveis seguintes são cinquenta e dois e meio, cinquenta e cinco, e cinquenta e sete e meio por cento. Na operação há também demanda, pressão e variação dos instrumentos. O equipamento aplica o modelo ao receber a leitura completa. O horário da amostra armazenada é a hora real de aquisição.

## 3. Regras e intertravamentos

**Mostrar** a referência, P-101, P-102, XV-102 e a lista de alarmes. Distinguir o aviso de nível a 90 % do bloqueio de proteção a 95 %.

> Há seis regras. A primeira liga a bomba principal quando o nível cai mais de oito pontos abaixo da referência. A segunda desliga essa bomba quando o nível passa de quatro pontos acima da referência. Essa diferença entre os limites evita comutação a cada pequena variação. A terceira liga a bomba de reserva com queda superior a vinte pontos e a desliga quando o nível alcança a referência.
>
> A quarta regra protege contra esvaziamento. A válvula fecha abaixo de dez por cento e volta a abrir acima de vinte. A quinta bloqueia as duas bombas quando o nível alcança noventa e cinco por cento. Elas só são liberadas abaixo de oitenta e cinco. A sexta retém a proteção quando a pressão supera cinco bar. O rearme exige pressão segura e pedido do operador. Essas duas proteções valem tanto em automático como em manual. Reconhecer um alarme registra ciência. O rearme atua sobre a retenção no equipamento.

## 4. Arquitetura e qualidade da informação

**Mostrar** o diagrama do [guia de arquitetura](arquitetura.md) e, em seguida, a hora e a idade da última amostra nas IHMs.

> As duas telas operam o mesmo tanque através da interface de supervisão. Streamlit e ScadaBR só trocam dados de processo pela API REST. O backend FastAPI faz a leitura industrial por Modbus TCP e grava a fotografia com o SQLAlchemy no SQLite. Ele é o único participante das duas redes. O histórico e a auditoria de comandos também passam pela API.
>
> Na arquitetura Vulcan, cada aplicação é responsável por suas capacidades. As entradas de protocolo e de tela chamam os casos públicos montados pela composição concreta. O equipamento decide a dinâmica e os intertravamentos. O backend decide a ordem da aquisição, a transação e a auditoria. As interfaces decidem a cadência de coleta e como apresentar a informação ao operador. No uso diário, horário, qualidade e idade ajudam a distinguir uma leitura atual da última leitura conhecida. Quando a comunicação cai, o valor antigo continua identificado e o comando dependente fica bloqueado.

## 5. Operação nas duas IHMs

**Executar** a sequência do [roteiro restaurado](../Tests/Integracao/operador.py). Em cada tela, identificar um tag, ler sua indicação e abrir as tendências. Selecionar MANUAL no Streamlit e aplicar uma referência pelo ScadaBR. Conferir auditoria e restabelecer referência inicial e AUTO.

> Agora vamos operar as duas interfaces restauradas. Primeiro abro a supervisão no Streamlit. A barra identifica a amostra e a qualidade. O sinótico mostra o caminho do líquido e os indicadores exibem as nove variáveis. A vista de tendências mostra as mesmas nove grandezas ao longo do tempo. Para as bombas, a válvula e o modo, observem os degraus. O nível, a pressão e as vazões permitem acompanhar variações contínuas.
>
> Vou para o ScadaBR. As fontes, os pontos, os detectores e as vistas foram recuperados da exportação nativa. O supervisório mostra o mesmo processo com sua própria periodicidade. Por isso os identificadores mais recentes das duas telas podem ser diferentes. O valor de cada tela deve corresponder ao seu identificador armazenado.
>
> Solicito o modo manual pelo Streamlit. Pelo ScadaBR, altero a referência de nível. Em ambos os casos, acompanho o resultado informado pela supervisão e procuro o mesmo identificador de intenção na auditoria. Essa associação mostra quem pediu, o que pediu e o que o equipamento confirmou. Ao final volto à referência original e seleciono automático. As duas interfaces têm nove indicadores e nove tendências cada uma, totalizando trinta e seis representações verificadas com dados.

## 6. Persistência e encerramento

**Mostrar** a origem, o solicitado e o confirmado dos eventos. Abrir a amostra inicial do ensaio e conferir os valores após a demonstração. A verificação de reinício do conjunto restaurado é registrada pelo integrador.

> Para concluir, volto ao histórico. A leitura tem identificador, data, hora, grandezas numéricas e estados. A consulta recupera as amostras já gravadas e não faz o equipamento avançar. A migração conserva as vinte e cinco medições recebidas com o trabalho original. No ensaio, uma medição existente no início da exposição é recuperada novamente ao final e seus campos são comparados. Também recuperamos os eventos dos dois operadores por identificador.
>
> Isso fecha o percurso desde o equipamento, passando pela aquisição e persistência, até a decisão do operador e a confirmação do comando. O pacote reúne as quatro aplicações, a exportação nativa e o procedimento para repetir a restauração e a demonstração.

## Reprodução do ensaio cronometrado

Em Windows, usar Python 3.12, Playwright 1.56.0, Chromium e uma voz instalada do Windows em português do Brasil. A partir da raiz extraída, informar uma pasta de saída fora do projeto e as URLs da instalação restaurada. `TQ_TEST_CHROMIUM` permite apontar para um executável Chromium existente. A autenticação de bancada do ScadaBR aceita as variáveis descritas no [ensaio de integração](aceite/integracao/telas/README.md).

```powershell
$env:TQ_TEST_API = 'http://127.0.0.1:19400'
$env:TQ_TEST_STREAMLIT = 'http://127.0.0.1:19401'
$env:TQ_TEST_SCADA = 'http://127.0.0.1:19402/ScadaBR'
python -B Tests/Entrega/ensaio.py --saida E:/BancadaTQ100/dist/verificacao
```

O programa lê as falas deste arquivo, sintetiza um WAV por bloco com a voz registrada, toca cada áudio integralmente a 1× e mede o tempo decorrido. Por padrão, a saída para os alto-falantes fica silenciada. Os seis WAVs preservam o conteúdo falado para escuta posterior. O cronômetro começa na primeira fala, ambos os navegadores são exercitados durante a exposição, e a última conferência ocorre antes de encerrar a medição. A prova registra voz, duração de cada áudio, duração total observada, 36 representações e eventos de campo. O resultado é um ensaio técnico automatizado da apresentação individual. Douglas pode usar os mesmos blocos para ensaiar pessoalmente.


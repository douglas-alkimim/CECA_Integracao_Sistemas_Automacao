# Operação do TQ-100

Este manual reúne a filosofia das duas IHMs, as tarefas do operador, as escalas,
os alarmes com limites explícitos, os comandos e o roteiro de demonstração. O
reconhecimento remove o alarme da lista e mantém a condição suprimida até ela
normalizar.

## Filosofia das IHMs

### Referência e alcance

O projeto adota o escopo público da **ISA-101.01-2015** para estruturar telas,
navegação, interação e avaliação de usabilidade. A ISA também identifica a
filosofia de IHM no relatório ISA-TR101.01-2022 e a avaliação de usabilidade no
ISA-TR101.02-2019. Foram consultadas as descrições públicas em 07/12/2026. As
prioridades, faixas e convenções deste documento são decisões do TQ-100. Uma
conclusão de aderência se limita às tarefas ensaiadas, às versões utilizadas e ao
ambiente registrado; a certificação integral por cláusula exigiria o texto
normativo completo e uma avaliação própria.
[Série ISA-101](https://www.isa.org/standards-and-publications/isa-standards/isa-101-standards) ·
[Escopo do comitê ISA101](https://www.isa.org/standards-and-publications/isa-standards/isa-standards-committees/isa101)

### Supervisão e tendências

A tela de supervisão identifica o TQ-100, o modo efetivamente lido, a qualidade
da comunicação, a última aquisição, os alarmes e as indicações atuais. O percurso
do fluido identifica a entrada com as bombas P-101/P-102 e a saída pela XV-102.
Uma ação visível leva às tendências e permite retornar à supervisão identificando
o mesmo equipamento. Navegar, reconhecer alarmes e consultar o histórico usam
dados já adquiridos. Cada IHM controla sua própria coleta.

O fundo neutro e os traços de processo deixam os desvios em primeiro plano.
Equipamentos em operação normal usam rótulos diretos e formas distintas. Por
exemplo, representar P-101 ligada com símbolo preenchido e texto **Ligada**,
desligada com símbolo vazado e texto **Desligada**. A válvula tem posições
**Aberta/Fechada**. O modo distingue **Automático/Manual**. Cor, animação e
posição do botão de comando sozinhas são insuficientes para ler um estado.
Conferir as distinções em escala de cinza e na resolução do equipamento de
apresentação.

Os dois supervisórios apresentam a mesma matriz. O indicador atual mostra
graficamente a última amostra válida do tag. Cada tendência identifica o eixo de
tempo real com fuso, a unidade ou os dois estados e a janela consultada. Um
intervalo conhecido de indisponibilidade aparece como lacuna. Uma amostra isolada
aparece como ponto. A tendência do setpoint acompanha o valor efetivo até a
próxima alteração.

| Tag e chave REST | Grandeza e escala do indicador atual | Tendência |
|---|---|---|
| LT-101 · `nivel` | Nível do TQ-100, barra 0–100 %, valor e unidade | Linha por amostras, % |
| FT-101 · `vazao_entrada` | Vazão de entrada, barra 0–25 m³/h | Linha por amostras, m³/h |
| FT-102 · `vazao_saida` | Vazão de saída, barra 0–25 m³/h | Linha por amostras, m³/h |
| PT-101 · `pressao_recalque` | Pressão de recalque, barra 0–8 bar | Linha por amostras, bar |
| LIC-101.SP · `setpoint_nivel` | Referência confirmada, barra 20–90 % | Patamares da referência, % |
| P-101 · `bomba_1` | Bomba principal, símbolo e estado desligada/ligada | Degrau 0/1, estados nomeados |
| P-102 · `bomba_2` | Bomba reserva, símbolo e estado desligada/ligada | Degrau 0/1, estados nomeados |
| XV-102 · `valvula_saida` | Válvula da saída, símbolo e estado fechada/aberta | Degrau 0/1, estados nomeados |
| HS-100 · `modo_automatico` | Seletor de modo, símbolo e estado manual/automático | Degrau 0/1, estados nomeados |

Os limites de alarme identificam-se por valor e rótulo nas variáveis pertinentes.
Os bits de intertravamento `trip_nivel` e `trip_pressao` servem ao diagnóstico de
proteção. A matriz de nove tags refere-se às variáveis de processo. Cada IHM deve
demonstrar nove representações atuais e nove históricas com valores conhecidos.
[Matriz individual das 36 verificações](../Tests/Contratos/Telas/matriz.json)

### Comunicação e qualidade

Exibir a hora da última amostra informada pelo backend, seu fuso e a idade. O
relógio do navegador serve para calcular a idade. Mesmo que o histórico continue
disponível, uma falha explícita na coleta atual marca a comunicação como
**Falha** imediatamente. Enquanto não houver primeira amostra válida, indicar
**Sem amostra**, com campos de processo indisponíveis. Preservar o último valor
válido com indicação **Última leitura** e idade quando houver perda.

Uma amostra com idade superior a duas vezes o período de aquisição configurado
nesta IHM passa a **Vencida**. Na pausa voluntária, indicar **Aquisição pausada**
e continuar informando a idade. A pausa tem sinalização própria. Dados vencidos
ou indisponíveis impedem ações dependentes de estado e mantêm o motivo junto ao
comando. O retorno do histórico sozinho não recupera a qualidade do atual. Uma
nova leitura válida reconcilia modo, equipamentos e proteções. Se somente o
histórico falhar, preservar o atual e sinalizar **Histórico indisponível** na
área de tendências. Histórico vazio tem a mensagem **Sem amostras no intervalo**.

### Alarmes, limites e reconhecimento

Cada alarme visível apresenta prioridade, tag ou canal afetado, condição, valor
atual, limite explícito com unidade, horário de entrada e ação recomendada. Usar
**P1 · Alta** com losango e **P2 · Média** com triângulo, acompanhados dos rótulos
ou de equivalentes distinguíveis em escala de cinza nas duas IHMs. Ordenar
primeiro por prioridade e destacar ocorrências que ainda exigem ação.

| Ocorrência | Condição em dado válido | Prioridade | Ação recomendada |
|---|---|---|---|
| LT-101 · nível muito alto | Nível ≥ 90 % | P1 | Comparar nível e referência, conferir bombas e estado da proteção de nível. |
| LT-101 · nível baixo | Nível < 20 % | P2 | Conferir entrada, saída, bombas e tendência. |
| PT-101 · pressão alta | Pressão > 4,5 bar | P2 | Consultar tendência e indicação da proteção de pressão. |
| TQ-100 · proteção de nível | `trip_nivel` ativo | P1 | Conferir bloqueio e leituras seguintes até a liberação automática da proteção. |
| PT-101 · proteção de pressão | `trip_pressao` ativo | P1 | Verificar pressão e condição de rearme; conferir o resultado retornado pelo campo. |
| LT-101 / LIC-101.SP · desvio | Diferença absoluta entre nível e referência > 20 pontos percentuais | P2 | Conferir sinal do desvio, modo e vazões. |
| Aquisição da IHM | Erro de aquisição de dados atuais ou perda da atualização esperada com aquisição habilitada | P1 | Identificar o último horário válido e verificar a recuperação da leitura. |

A matriz de limites fica visível junto aos indicadores ou em painel próprio:
nível ≥ 90 % e < 20 %; pressão > 4,5 bar; rearme > 5 bar; desvio > 20 p.p.;
proteção de nível ≥ 95 % e liberação < 85 %; setpoint de 20 % a 90 %.

Uma ocorrência nova entra como **Ativa · pendente de reconhecimento**.
**Reconhecer** remove o alarme da lista imediatamente. A ocorrência reconhecida
fica suprimida enquanto a condição estiver ativa; se normalizar primeiro, a
condição também sai da lista. Uma nova incidência só volta como alarme pendente
depois de a condição ter normalizado. Em falha de comunicação, conservar o
último estado de alarme conhecido com indicação de qualidade desconhecida.
Apenas informação válida posterior pode normalizar uma condição de processo. O
reconhecimento na IHM é uma operação de apresentação e não transmite rearme ou
outro comando ao campo.

### Comandos e confirmação

Identificar o equipamento, seu estado lido e a ação pretendida. Mostrar
**Pedido em andamento** durante a solicitação. Só sinalizar **Confirmado** quando
o backend informar a confirmação de campo correspondente. Diferenciar
**Recusado** (por exemplo, atuação manual em automático), **Indisponível** e
**Resultado incerto**. Em caso de recusa, apresentar o motivo e continuar
mostrando o estado observado. Bloqueios de interface refletem a última leitura
válida, e o campo arbitra a ordem efetiva quando ocorrerem ações concorrentes.

As duas IHMs permitem solicitar modo, P-101, P-102, XV-102, referência e rearme
pela API. Os comandos de atuação nos equipamentos requerem modo manual e
respeitam as proteções. A referência aceita 20,0 a 90,0 %. Antes do rearme, o
operador confere a pressão atual e identifica a proteção retida. A mensagem de
confirmação identifica o retorno do equipamento. Uma resposta perdida produz
resultado incerto e leitura passiva de reconciliação. Se a proteção aparecer
liberada, indicar o estado observado e preservar a incerteza sobre a autoria
daquele pulso. Reenvio exige nova ação deliberada do operador.

### Como avaliar em bancada

Executar o [roteiro das tarefas](../Tests/Contratos/Telas/README.md) em cada IHM
com as mesmas entradas observáveis. Registrar avaliador, versão, janela,
resolução e fuso, período de coleta, amostra de referência e hora da observação.
Para cada tarefa, guardar a ação executada, o resultado e a divergência. Repetir
a tarefa após qualquer correção. A aceitação das telas depende dos registros das
duas execuções e da matriz preenchida com as observações da versão testada. As
evidências brutas ficam em `dist/verificacao/`, fora do Git e do ZIP.

## Roteiro de demonstração

Trabalho de Douglas para 09/12/2026. O limite da apresentação é de 20 minutos.
Cada bloco combina a fala em destaque com a ação a demonstrar. O roteiro é
operado manualmente; o tempo inclui as ações de operador.

Antes da exposição, iniciar os quatro serviços seguindo o
[README do projeto](../../README.md), importar a exportação nativa do ScadaBR e
conferir a comunicação normal. Deixar abertas a supervisão do Streamlit, a vista
do ScadaBR e o histórico da API. Durante a apresentação, os únicos pedidos de
comando são os da bancada acadêmica local.

### 1. Cenário e instrumentação

**Mostrar** o sinótico e percorrer o caminho da água da esquerda para a direita.

> Este é o meu trabalho de integração para supervisão de um tanque de nível. O
> tanque recebe água por duas bombas em paralelo, uma principal e outra de
> reserva. A água sai por uma válvula. A operação precisa conciliar capacidade de
> enchimento, consumo e proteção contra transbordamento e pressão alta. No
> sinótico, acompanhem o líquido desde as bombas até o tanque e depois até a
> saída.
>
> São nove variáveis. As cinco grandezas numéricas são nível em porcentagem,
> vazão de entrada, vazão de saída, pressão de recalque e referência de nível. As
> vazões são medidas em metros cúbicos por hora e a pressão em bar. Os quatro
> valores discretos indicam as duas bombas, a posição da válvula e o modo da
> estação. Cada indicação tem tag, escala ou texto de estado. As duas proteções
> aparecem como diagnósticos adicionais.

### 2. Modelo e aquisição

**Mostrar** a equação do balanço. Use como verificação numérica o degrau do
[ensaio do modelo](../Tests/Contratos/degrau.json).

> No equipamento, o volume útil é de vinte metros cúbicos. A variação do volume é
> a vazão de entrada menos a vazão de saída. Ao expressar o nível em porcentagem
> e o tempo em horas, a função de transferência da vazão líquida para o nível é
> cinco dividido por ésse. O equipamento mantém a vazão constante no intervalo de
> cálculo de cinco minutos. A atualização discreta soma ao nível anterior cinco
> doze avos da vazão líquida e respeita os limites físicos de zero e cem por
> cento.
>
> Um exemplo permite conferir o sinal e a escala. Partindo de cinquenta por cento,
> com entrada líquida de seis metros cúbicos por hora, os três níveis seguintes
> são cinquenta e dois e meio, cinquenta e cinco, e cinquenta e sete e meio por
> cento. Na operação há também demanda, pressão e variação dos instrumentos. O
> equipamento evolui o modelo em laço próprio; a leitura apenas devolve a
> fotografia corrente. O horário da amostra armazenada é a hora real de
> aquisição.

### 3. Regras e intertravamentos

**Mostrar** a referência, P-101, P-102, XV-102 e a lista de alarmes. Distinguir o
aviso de nível a 90 % do bloqueio de proteção a 95 %.

> Há seis regras. A primeira liga a bomba principal quando o nível cai mais de
> oito pontos abaixo da referência. A segunda desliga essa bomba quando o nível
> passa de quatro pontos acima da referência. Essa diferença entre os limites
> evita comutação a cada pequena variação. A terceira liga a bomba de reserva com
> queda superior a vinte pontos e a desliga quando o nível alcança a referência.
>
> A quarta regra protege contra esvaziamento. A válvula fecha abaixo de dez por
> cento e volta a abrir acima de vinte. A quinta bloqueia as duas bombas quando o
> nível alcança noventa e cinco por cento. Elas só são liberadas abaixo de oitenta
> e cinco. A sexta retém a proteção quando a pressão supera cinco bar. O rearme
> exige pressão segura e pedido do operador. Essas duas proteções valem tanto em
> automático como em manual. Reconhecer um alarme remove o aviso da lista e o
> mantém suprimido até normalizar. O rearme atua sobre a retenção no equipamento.

### 4. Arquitetura e qualidade da informação

**Mostrar** o diagrama do [guia de arquitetura](Arquitetura.md) e, em seguida, a
hora e a idade da última amostra nas IHMs.

> As duas telas operam o mesmo tanque através da interface de supervisão.
> Streamlit e ScadaBR só trocam dados de processo pela API REST. O backend
> FastAPI faz a leitura industrial por Modbus TCP e grava a fotografia no SQLite
> com sqlite3. Ele é o único participante das duas redes. O histórico e a
> auditoria de comandos também passam pela API.
>
> Na arquitetura Vulcan, cada aplicação é responsável por suas capacidades. As
> entradas de protocolo e de tela chamam os casos públicos montados pela
> composição concreta. O equipamento decide a dinâmica e os intertravamentos. O
> backend decide a ordem da aquisição, a transação e a auditoria. As interfaces
> decidem a cadência de coleta e como apresentar a informação ao operador. No uso
> diário, horário, qualidade e idade ajudam a distinguir uma leitura atual da
> última leitura conhecida. Quando a comunicação cai, o valor antigo continua
> identificado e o comando dependente fica bloqueado.

### 5. Operação nas duas IHMs

**Executar** a sequência do [roteiro restaurado](../Tests/Integracao/operador.py).
Em cada tela, identificar um tag, ler sua indicação e abrir as tendências.
Selecionar MANUAL no Streamlit e aplicar uma referência pelo ScadaBR. Conferir a
auditoria e restabelecer a referência inicial e AUTO.

> Agora vamos operar as duas interfaces restauradas. Primeiro abro a supervisão
> no Streamlit. A barra identifica a amostra e a qualidade. O sinótico mostra o
> caminho do líquido e os indicadores exibem as nove variáveis. A vista de
> tendências mostra as mesmas nove grandezas ao longo do tempo. Para as bombas, a
> válvula e o modo, observem os degraus. O nível, a pressão e as vazões permitem
> acompanhar variações contínuas.
>
> Vou para o ScadaBR. As fontes, os pontos, os detectores e as vistas foram
> recuperados da exportação nativa. O supervisório mostra o mesmo processo com
> sua própria periodicidade. Por isso os horários mais recentes das duas telas
> podem ser diferentes. O valor de cada tela deve corresponder à sua própria
> leitura.
>
> Solicito o modo manual pelo Streamlit. Pelo ScadaBR, altero a referência de
> nível. Em ambos os casos, acompanho o resultado informado pela supervisão e
> procuro o mesmo pedido na auditoria. Essa associação mostra quem pediu, o que
> pediu e o que o equipamento confirmou. Ao final volto à referência original e
> seleciono automático. As duas interfaces têm nove indicadores e nove tendências
> cada uma, totalizando trinta e seis representações verificadas com dados.

### 6. Persistência e encerramento

**Mostrar** o pedido, o resultado e a confirmação dos eventos. Abrir a amostra
inicial do ensaio e conferir os valores após a demonstração. A verificação de
reinício do conjunto restaurado é registrada pelo integrador.

> Para concluir, volto ao histórico. O registro tem data, hora, grandezas
> numéricas e estados. A consulta recupera as amostras já gravadas e não faz o
> equipamento avançar. O backend cria o banco vazio no primeiro início e recusa
> bases antigas. No ensaio, uma medição existente no início da exposição é
> recuperada novamente ao final e seus campos são comparados. Também recuperamos
> os eventos dos dois operadores pelo mesmo pedido.
>
> Isso fecha o percurso desde o equipamento, passando pela aquisição e
> persistência, até a decisão do operador e a confirmação do comando. O pacote
> reúne as quatro aplicações, a exportação nativa e o procedimento para repetir a
> restauração e a demonstração.

### Reprodução manual da demonstração

A apresentação é operada manualmente pelas duas IHMs; não há ensaio narrado
nem capturas de apresentação. Use uma instalação restaurada,
portas livres e outro `COMPOSE_PROJECT_NAME`. Abra o Streamlit e o ScadaBR,
percorra a supervisão, as tendências, os alarmes e os comandos descritos acima e
confira o resultado no campo. As evidências de ensaio ficam em
`dist/verificacao/`, fora do Git e do ZIP.

## Matriz de tarefas das IHMs

A bancada integrada usa os quatro serviços do TQ-100. O Chromium entra nas telas
reais, solicita os comandos pelas interfaces e consulta o histórico e a auditoria
da API como observador independente. O ensaio não usa a rota de aquisição para
conferir valores. A filosofia e as condições de ocorrência são as definidas neste
manual.

### Como reproduzir

A partir da raiz extraída, utilizar Python 3.12, `playwright==1.56.0`, Chromium
e os quatro serviços iniciados na configuração de teste. Para uma instalação de
Playwright sem navegador, usar `python -m playwright install chromium`. Configure
as origens, a conta de operação do ScadaBR se tiver sido alterada e o diretório
de saída. As variáveis abaixo mostram os padrões utilizados na bancada de
qualificação.

```powershell
$env:TQ_TEST_API = 'http://127.0.0.1:19300'
$env:TQ_TEST_STREAMLIT = 'http://127.0.0.1:19301'
$env:TQ_TEST_SCADA = 'http://127.0.0.1:19302/ScadaBR'
python -B src/Tests/Integracao/operador.py --modo integrado
```

Para usar um Chromium já instalado, informar `--chromium CAMINHO` ou
`TQ_TEST_CHROMIUM`. Os parâmetros adicionais são `SCADABR_USER`,
`SCADABR_PASSWORD` e `TQ_TEST_OUT`. Esta última variável define a pasta de
evidências. `--saida PASTA` sobrescreve esse valor. O script não grava
credenciais no resultado.

| Modalidade | Operações e provas |
|---|---|
| `--modo integrado` | Compara os 18 atuais e as 18 tendências, envia modo e atuação pela IHM Streamlit e referência e atuação pelo ScadaBR, confronta os pedidos com a auditoria e volta para AUTO. Pausa as duas origens, confere por seis segundos que o histórico fica estável e retoma. Verifica a indisponibilidade das ações manuais ao voltar para AUTO. |
| `--modo restauro` | Repete a matriz de 36 representações na instalação restaurada. Comanda modo e referência em canais distintos, verifica o resultado de campo, restaura referência e modo AUTO e registra o tempo das tarefas no navegador. O tempo de inicialização e da importação integra o cronômetro externo do ensaio do ZIP. |
| `--modo alarmes --controle PASTA_NOVA` | Mantém abertas as mesmas sessões e aguarda estímulos exclusivamente de bancada. Grava tarefas, ocorrências, reconhecimento, bloqueio durante indisponibilidade e valores após retorno. A opção `--espera` define o tempo máximo por sinal em segundos, padrão 480. |

### Sincronização das condições de operação

Iniciar o teste com o campo normal e as duas IHMs aptas a receber dados. Manter a
fonte do ScadaBR a 2 s na bancada. A sessão Streamlit escolhe 2 s. Para cada
fase, o programa grava `FASE.pronto` na pasta de controle. O integrador aplica a
condição privada de campo e cria `FASE.ok`, mantendo-a até o próximo pedido.
Somente o integrador altera o equipamento ou interrompe a comunicação.

| Fase | Condição aplicada pelo integrador |
|---|---|
| `01-alto` | Nível ≥ 95 %, com ocorrência de nível muito alto e proteção de nível ativa. |
| `02-baixo` | Nível < 20 % e diferença absoluta do setpoint superior a 20 pontos percentuais. |
| `03-pressao` | Pressão > 5 bar com proteção retida e advertência de pressão alta. |
| `03b-retida` | Reduzir pressão a valor seguro e conservar o intertravamento retido até o pedido de rearme pelo ScadaBR. |
| `04-falha` | Interromper o caminho de aquisição da bancada, mantendo as IHMs disponíveis. |
| `04b-api` | Interromper também a API. Os dois históricos passam a indicar indisponibilidade, mantendo a última amostra identificada. |
| `05-retorno` | Restaurar aquisição e dados de qualidade boa em ambas as sessões. |

### Leitura dos resultados

Cada modalidade gera um JSON com início, fim, duração, tarefas, resultado e
auditoria. Na matriz, cada indicador tem instante de referência e valor exibido.
Cada tendência tem o intervalo e os instantes conferidos. No Streamlit
comparam-se instante e valor do marcador. No ScadaBR, em que o marcador gráfico
contém a coordenada e a janela temporal, identificam-se o intervalo e a série
por todas as ordenadas e pelos dois horários apresentados. A correlação exige um
único recorte compatível. Os arquivos de evidência ficam em
`dist/verificacao/aceite/integracao`, fora do índice.

A avaliação documenta o comportamento visível durante as tarefas na resolução e
no navegador registrados. A referência consultada é o escopo público da
ISA-101.01-2015. O relatório não substitui avaliação formal de desempenho por uma
equipe de operadores em uma instalação industrial.

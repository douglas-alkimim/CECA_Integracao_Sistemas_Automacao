# Avaliação de operador nas duas IHMs

A bancada integrada usa os quatro serviços do TQ-100. O Chromium entra nas telas reais, solicita os comandos pelas interfaces e consulta o histórico e a auditoria da API como observador independente. O ensaio não usa a rota de aquisição para conferir valores. A filosofia e as condições de ocorrência são as definidas no [perfil acadêmico de IHM](../../../filosofia-ihm.md).

## Como reproduzir

A partir da raiz extraída de Douglas, utilizar Python 3.12, `playwright==1.56.0`, Chromium e os quatro serviços iniciados na configuração de teste. Para uma instalação de Playwright sem navegador, usar `python -m playwright install chromium`. Configure as origens, a conta de operação do ScadaBR se tiver sido alterada e o diretório de saída. As variáveis abaixo mostram os padrões utilizados na bancada de qualificação.

```powershell
$env:TQ_TEST_API = 'http://127.0.0.1:19300'
$env:TQ_TEST_STREAMLIT = 'http://127.0.0.1:19301'
$env:TQ_TEST_SCADA = 'http://127.0.0.1:19302/ScadaBR'
python -B Tests/Integracao/operador.py --modo integrado
```

Para usar um Chromium já instalado, informar `--chromium CAMINHO` ou `TQ_TEST_CHROMIUM`. Os parâmetros adicionais são `SCADABR_USER`, `SCADABR_PASSWORD` e `TQ_TEST_OUT`. Esta última variável define a pasta de evidências. `--saida PASTA` sobrescreve esse valor. O script não grava credenciais no resultado.

| Modalidade | Operações e provas |
|---|---|
| `--modo integrado` | Compara os 18 atuais e as 18 tendências, envia modo e atuação pela IHM Streamlit e referência e atuação pelo ScadaBR, confronta UUIDs com a auditoria e volta para AUTO. Pausa as duas origens, confere por seis segundos que o ID do histórico fica estável e retoma. Verifica indisponibilidade das ações manuais ao voltar para AUTO. |
| `--modo restauro` | Repete a matriz de 36 representações na instalação restaurada. Comanda modo e referência em canais distintos, verifica resultado de campo, restaura referência e modo AUTO e registra o tempo das tarefas no navegador. O tempo de inicialização e da importação integra o cronômetro externo do ensaio do ZIP. |
| `--modo alarmes --controle PASTA_NOVA` | Mantém abertas as mesmas sessões e aguarda estímulos exclusivamente de bancada. Grava tarefas, ocorrências, reconhecimento, bloqueio durante indisponibilidade e valores após retorno. A opção `--espera` define o tempo máximo por sinal em segundos, padrão 480. |

### Sincronização das condições de operação

Iniciar o teste com o campo normal e as duas IHMs aptas a receber dados. Manter a fonte do ScadaBR a 2 s na bancada. A sessão Streamlit escolhe 2 s. Para cada fase, o programa grava `FASE.pronto` na pasta de controle. O integrador aplica a condição privada de campo e cria `FASE.ok`, mantendo-a até o próximo pedido. Somente o integrador altera o equipamento ou interrompe a comunicação.

| Fase | Condição aplicada pelo integrador |
|---|---|
| `01-alto` | Nível ≥ 95 %, com ocorrência de nível muito alto e proteção de nível ativa. |
| `02-baixo` | Nível < 20 % e diferença absoluta do setpoint superior a 20 pontos percentuais. |
| `03-pressao` | Pressão > 5 bar com proteção retida e advertência de pressão alta. |
| `03b-retida` | Reduzir pressão a valor seguro e conservar o intertravamento retido até o pedido de rearme pelo ScadaBR. |
| `04-falha` | Interromper o caminho de aquisição da bancada, mantendo as IHMs disponíveis. |
| `04b-api` | Interromper também a API. Os dois históricos passam a indicar indisponibilidade, mantendo a última amostra identificada. |
| `05-retorno` | Restaurar aquisição e dados de qualidade boa em ambas as sessões. |

## Leitura dos resultados

Cada modalidade gera um JSON com início, fim, duração, tarefas, capturas, resultado e auditoria. Na matriz, cada indicador tem ID, instante de referência e valor exibido. Cada tendência tem o intervalo e os IDs conferidos. No Streamlit comparam-se instante e valor do marcador. No ScadaBR, em que o marcador gráfico contém a coordenada e a janela temporal, identificam-se o intervalo e a série por todas as ordenadas e pelos dois horários apresentados. A correlação exige um único recorte compatível. Os arquivos PNG carregam o prefixo da modalidade e a vista ou fase observada.

A avaliação documenta o comportamento visível durante as tarefas na resolução e no navegador registrados. A referência consultada é o escopo público da ISA-101.01-2015. O relatório não substitui avaliação formal de desempenho por uma equipe de operadores em uma instalação industrial. [Fontes e critérios adotados](../../../filosofia-ihm.md)

## Arquivos de evidência

| Arquivo | Observação preservada |
|---|---|
| `alarmes-01-alto-sc.png` | ScadaBR em condição de nível alto e proteção do tanque. |
| `alarmes-01-alto-st.png` | Streamlit em condição de nível alto e proteção do tanque. |
| `alarmes-02-baixo-sc.png` | ScadaBR em condição de nível baixo e desvio da referência. |
| `alarmes-02-baixo-st.png` | Streamlit em condição de nível baixo e desvio da referência. |
| `alarmes-03-pressao-sc.png` | ScadaBR em condição de proteção de pressão retida. |
| `alarmes-03-pressao-st.png` | Streamlit em condição de proteção de pressão retida. |
| `alarmes-api-indisponivel-sc.png` | ScadaBR em condição de API indisponível. |
| `alarmes-api-indisponivel-st.png` | Streamlit em condição de API indisponível. |
| `alarmes-falha-sc.png` | ScadaBR em condição de perda da comunicação com o equipamento. |
| `alarmes-falha-st.png` | Streamlit em condição de perda da comunicação com o equipamento. |
| `alarmes-rearme-seguro.png` | Estado seguro para solicitação de rearme. |
| `alarmes-recusa-scada.png` | Recusa de comando observada no ScadaBR. |
| `alarmes-retorno-sc.png` | ScadaBR em condição de recuperação da aquisição. |
| `alarmes-retorno-st.png` | Streamlit em condição de recuperação da aquisição. |
| `alarmes-sc-atuais.png` | ScadaBR em condição de nove indicadores atuais. |
| `alarmes-sc-tendencias.png` | ScadaBR em condição de nove tendências históricas. |
| `alarmes-st-atuais.png` | Streamlit em condição de nove indicadores atuais. |
| `alarmes-st-tendencias.png` | Streamlit em condição de nove tendências históricas. |
| `alarmes.json` | Registro estruturado das tarefas de anormalidade e retorno. |
| `alarmes.md` | Leitura das tarefas de alarme, falha e recuperação. |
| `integrado-recusa-auto.png` | Recusa de atuação manual em modo automático. |
| `integrado-sc-atuais.png` | ScadaBR em condição de nove indicadores atuais. |
| `integrado-sc-supervisao.png` | ScadaBR em condição de vista geral de supervisão. |
| `integrado-sc-tendencias.png` | ScadaBR em condição de nove tendências históricas. |
| `integrado-st-atuais.png` | Streamlit em condição de nove indicadores atuais. |
| `integrado-st-supervisao.png` | Streamlit em condição de vista geral de supervisão. |
| `integrado-st-tendencias.png` | Streamlit em condição de nove tendências históricas. |
| `integrado.json` | Registro de supervisão e gráficos em operação conjunta. |
| `integrado.md` | Resultado das tarefas no ambiente integrado. |

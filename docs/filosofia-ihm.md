# Filosofia de operação do TQ-100

Esta especificação vale para as telas Streamlit e ScadaBR do tanque TQ-100. O operador precisa reconhecer as condições do tanque, interpretar uma mudança ao longo do tempo, atuar quando o modo permitir e verificar o resultado no campo. Os critérios abaixo correspondem às pp. 3 e 6 de [trabalho.pdf](../trabalho.pdf). A avaliação em operação das duas telas está registrada na [matriz de tarefas](aceite/integracao/telas/README.md).

## Referência e alcance

O projeto adota o escopo público da **ISA-101.01-2015** para estruturar telas, navegação, interação e avaliação de usabilidade. A ISA também identifica a filosofia de IHM no relatório ISA-TR101.01-2022 e a avaliação de usabilidade no ISA-TR101.02-2019. Foram consultadas as descrições públicas em 07/12/2026. As prioridades, faixas e convenções deste documento são decisões do TQ-100. Uma conclusão de aderência neste trabalho se limita às tarefas ensaiadas, às versões utilizadas e ao ambiente registrado. A certificação integral por cláusula exigiria o texto normativo completo e uma avaliação própria. [Série ISA-101](https://www.isa.org/standards-and-publications/isa-standards/isa-101-standards) · [Escopo do comitê ISA101](https://www.isa.org/standards-and-publications/isa-standards/isa-standards-committees/isa101)

## Supervisão e tendências

A tela de supervisão identifica o TQ-100, o modo efetivamente lido, a qualidade da comunicação, a última aquisição, os alarmes e as indicações atuais. O percurso do fluido identifica a entrada com as bombas P-101/P-102 e a saída pela XV-102. Uma ação visível leva às tendências e permite retornar à supervisão identificando o mesmo equipamento. Navegar, reconhecer alarmes e consultar o histórico utilizam dados já adquiridos. Cada IHM controla sua própria coleta.

O fundo neutro e os traços de processo deixam os desvios em primeiro plano. Equipamentos em operação normal usam rótulos diretos e formas distintas. Por exemplo, representar P-101 ligada com símbolo preenchido e texto **Ligada**, desligada com símbolo vazado e texto **Desligada**. A válvula tem posições **Aberta/Fechada**. O modo distingue **Automático/Manual**. Cor, animação e posição do botão de comando sozinhas são insuficientes para ler um estado. Conferir as distinções em escala de cinza e na resolução do equipamento de apresentação.

Os dois supervisórios apresentam a mesma matriz. O indicador atual mostra graficamente a última amostra válida do tag. Cada tendência identifica o eixo de tempo real com fuso, a unidade ou os dois estados e a janela consultada. Um intervalo conhecido de indisponibilidade aparece como lacuna. Uma amostra isolada aparece como ponto. A tendência do setpoint acompanha o valor efetivo até a próxima alteração.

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

Os limites de alarme identificam-se por valor e rótulo nas variáveis pertinentes. Os bits de intertravamento `trip_nivel` e `trip_pressao` servem ao diagnóstico de proteção. A matriz de nove tags refere-se às variáveis de processo. Cada IHM deve demonstrar nove representações atuais e nove históricas com valores conhecidos. [Matriz individual das 36 verificações](../Tests/Contratos/Telas/matriz.json)

## Comunicação e qualidade

Exibir a hora da última amostra informada pelo backend, seu fuso e a idade. O relógio do navegador serve para calcular a idade. Mesmo que o histórico continue disponível, uma falha explícita na coleta atual marca a comunicação como **Falha** imediatamente. Enquanto não houver primeira amostra válida, indicar **Sem amostra**, com campos de processo indisponíveis. Preservar o último valor válido com indicação **Última leitura** e idade quando houver perda.

Uma amostra com idade superior a duas vezes o período de aquisição configurado nesta IHM passa a **Vencida**. Na pausa voluntária, indicar **Aquisição pausada** e continuar informando a idade. A pausa tem sinalização própria. Dados vencidos ou indisponíveis impedem ações dependentes de estado e mantêm o motivo junto ao comando. O retorno do histórico sozinho não recupera a qualidade do atual. Uma nova leitura válida reconcilia modo, equipamentos e proteções. Se somente o histórico falhar, preservar o atual e sinalizar **Histórico indisponível** na área de tendências. Histórico vazio tem a mensagem **Sem amostras no intervalo**.

## Alarmes e reconhecimento

Para cada ocorrência, apresentar tag ou canal afetado, condição, prioridade, hora de entrada e situação de reconhecimento. Usar **P1 · Alta** com losango e **P2 · Média** com triângulo, acompanhados dos rótulos ou de equivalentes distinguíveis em escala de cinza nas duas IHMs. Ordenar primeiro por prioridade e destacar ocorrências que ainda exigem ação ou reconhecimento.

| Ocorrência | Condição em dado válido | Prioridade | Interpretação pelo operador |
|---|---|---|---|
| LT-101 · nível muito alto | Nível ≥ 90 % | P1 | Comparar nível e referência, conferir bombas e estado da proteção de nível. |
| LT-101 · nível baixo | Nível < 20 % | P2 | Conferir entrada, saída, bombas e tendência. |
| PT-101 · pressão alta | Pressão > 4,5 bar | P2 | Consultar tendência e indicação da proteção de pressão. |
| TQ-100 · proteção de nível | `trip_nivel` ativo | P1 | Conferir bloqueio e leituras seguintes até a liberação automática da proteção. |
| PT-101 · proteção de pressão | `trip_pressao` ativo | P1 | Verificar pressão e condição de rearme, conferir resultado retornado pelo campo. |
| LT-101 / LIC-101.SP · desvio | Diferença absoluta entre nível e referência > 20 pontos percentuais | P2 | Conferir sinal do desvio, modo e vazões. |
| Aquisição da IHM | Erro de aquisição de dados atuais ou perda da atualização esperada com aquisição habilitada | P1 | Identificar o último horário válido e verificar a recuperação da leitura. |

Uma ocorrência nova entra como **Ativa · pendente de reconhecimento**. Reconhecer registra ciência local e mantém visível a condição enquanto ativa. Se normalizar primeiro, manter **Normalizada · pendente de reconhecimento**. Retirar da lista pendente após normalização e reconhecimento. Uma reincidência volta a pedir reconhecimento. Em falha de comunicação, conservar o último estado de alarme conhecido com indicação de qualidade desconhecida. Apenas informação válida posterior pode normalizar uma condição de processo. O reconhecimento na IHM é uma operação de apresentação e não transmite rearme ou outro comando ao campo.

## Comandos e confirmação

Identificar o alvo, seu estado lido e a ação pretendida. Mostrar **Pendente** durante o pedido. Só sinalizar **Confirmado** quando o backend informar a confirmação de campo correspondente. Diferenciar **Recusado** (por exemplo, atuação manual em automático), **Indisponível** e **Resultado incerto**. Em caso de recusa, apresentar o motivo e continuar mostrando o estado observado. Bloqueios de interface refletem a última leitura válida, e o campo arbitra a ordem efetiva quando ocorrerem ações concorrentes.

As duas IHMs permitem solicitar modo, P-101, P-102, XV-102, referência e rearme pela API. Os comandos de atuar nos equipamentos requerem modo manual e respeitam as proteções. A referência aceita 20,0 a 90,0 %. Antes do rearme, o operador confere a pressão atual e identifica a proteção retida. A mensagem de confirmação identifica o retorno do equipamento. Uma resposta perdida produz resultado incerto e leitura passiva de reconciliação. Se a proteção aparecer liberada, indicar o estado observado e preservar a incerteza sobre a autoria daquele pulso. Reenvio exige nova ação deliberada do operador.

## Como avaliar em bancada

Executar o [roteiro das tarefas](../Tests/Contratos/Telas/README.md) em cada IHM com as mesmas entradas observáveis. Registrar avaliador, versão, janela, resolução e fuso, período de coleta, amostra de referência e hora da observação. Para cada tarefa, guardar evidência visual legível, ação executada, resultado e divergência. Repetir a tarefa após qualquer correção. A aceitação das telas depende dos registros das duas execuções e da matriz preenchida com capturas da versão testada.

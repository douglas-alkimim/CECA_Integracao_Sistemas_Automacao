# Filosofia de operação do TQ-100

A tarefa do operador é manter o nível próximo da referência, perceber desvios e distinguir um processo anormal de uma leitura antiga. O perfil acadêmico aplica princípios de hierarquia, consistência, fatores humanos e validação de tarefas da [ISA-101.01](https://www.isa.org/standard/isa-101-01) e da [ISA-TR101.02](https://www.isa.org/standard/isa-tr101-02). A avaliação é funcional e visual. Não há certificação formal nem estudo de usabilidade com uma população de operadores.

## Navegação e leitura

**Supervisão** apresenta o fluxo, o estado das bombas, a válvula, o modo, a referência e as grandezas com unidades. O sinótico do Streamlit é dinâmico. No ScadaBR o desenho mostra a topologia e os indicadores mostram os estados. Barras e marcas mostram grandezas analógicas. Forma e texto identificam discretas. Cores neutras indicam operação normal. P1 e P2 distinguem prioridades por texto e cor.

**Tendências** mostra até 120 medições comuns, uma série por variável. Para aproximar, selecione o último minuto ou os últimos cinco minutos desse conjunto. A janela termina na medição mais recente e mostra os horários efetivamente cobertos. Marcadores identificam amostras. Discretas e referência usam degraus. Intervalos maiores que duas cadências da tela interrompem o traço. O resumo dos alarmes continua acessível. A lista completa e os comandos ficam na supervisão. Os horários operacionais usam São Paulo.

## Qualidade e aquisição

| Estado | Conduta |
|---|---|
| Boa | A fotografia da própria fonte é válida e tem idade de até dois períodos. Confira o modo antes de agir. |
| Aquisição pausada | A fonte foi suspensa deliberadamente. Retome a aquisição para operar. |
| Sem amostra | Ainda não há resultado da fonte. Aguarde o primeiro ciclo. |
| Vencida | O dado excedeu dois períodos. Confira fonte e comunicação. |
| Falha de aquisição ou Falha | A última tentativa falhou. Verifique REST e disponibilidade do equipamento. |
| Dado inválido | A resposta viola tipo, faixa, instante ou qualidade. Confira o contrato. |

Fora de Boa, os comandos ficam bloqueados. Os últimos valores válidos mantêm horário e idade. O histórico pode continuar disponível quando o equipamento falha. A estação Streamlit permite 1, 2, 5 ou 10 segundos. No ScadaBR use **Fontes e cadência** para a fonte TQ-100 · Aquisição, em segundos. O painel consulta pelo DWR nativo se a fonte está habilitada e qual o período. Fechar a vista não desliga o Retriever.

## Alarmes e ações

| Prioridade | Condição | Ação no exercício |
|---|---|---|
| P1 | LT-101 ≥ 90% | Reduzir entrada e conferir saída. |
| P1 | Proteção de nível a partir de 95% | Verificar bombas paradas. Aguardar nível inferior a 85%. |
| P1 | Proteção de pressão acima de 5 bar | Conferir pressão e rearmar somente com retenção ativa e pressão ≤ 5 bar. |
| P1 | Aquisição indisponível, inválida ou vencida | Conferir fonte, API e equipamento. |
| P2 | LT-101 < 20% | Conferir entrada e consumo. |
| P2 | PT-101 > 4,5 bar | Verificar as bombas e a condição de recalque. |
| P2 | Desvio absoluto > 20 pontos percentuais | Conferir referência e modo. |

O reconhecimento confirma ciência na estação. Streamlit reconhece o conjunto e ScadaBR permite selecionar a ocorrência. Uma condição reconhecida continua visível enquanto ativa. Se normalizar antes da ciência, permanece marcada como normalizada com o último valor válido. Sai da lista após normalização e reconhecimento. Uma reincidência inicia nova ocorrência. Alarmes do painel e eventos nativos do Derby têm registros distintos.

## Comandos

Selecione o modo e aguarde confirmação e uma nova leitura. Em MANUAL controle bombas e válvula. As proteções bloqueiam partidas em ambos os modos. A referência admite 20,0% a 90,0% em décimos. Um retorno confirmado exige eco e leitura coerentes. Uma recusa exige examinar o estado atual. Um pedido pendente ou incerto deve ser consultado pelo mesmo identificador, sem repetir a escrita. A perda de eco do rearme não permite atribuir a liberação ao pulso.

Use a [matriz de telas](../Tests/Contratos/Telas/README.md) e o [roteiro](ComoApresentar.md) para revalidar mudanças de operação.

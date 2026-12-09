# Contrato Modbus TCP do TQ-100 · versão 2

O [mapa legível por máquina](mapa-v2.json) pertence ao fornecedor do equipamento. A especificação usa endereços relativos a zero, Unit ID 1 e IEEE 754 com bytes e palavra mais significativos primeiro. Um cliente pode operar somente a partir deste contrato.

| Operação | Semântica |
|---|---|
| FC04, endereço 0, quantidade **10** | Adquire uma fotografia. Sob a mesma exclusão mútua o equipamento atualiza seu estado, publica os dez registradores e copia a resposta. Dois pedidos completos são duas aquisições. |
| FC04, qualquer subintervalo próprio de 0–9 | Fotografia passiva da faixa. Em particular, IR8–9 confirmam SP e estados sem aquisição. Bits 6–15 de IR9 valem zero. |
| FC02, DI0–4 | Estados efetivos das duas bombas, válvula, trip de nível e trip de pressão. Uma leitura corresponde a um instante. |
| FC01, CO0–2, CO10 e CO11 | Leitura dos comandos mantidos, modo e pulso autoextinto. CO11 em repouso vale zero. |
| FC05, CO0–2 | Em MANUAL solicita 0/1; o modo e as proteções são decididos pelo equipamento no mesmo bloqueio da escrita. Ligar uma bomba com proteção ativa retorna 06. Desligar em MANUAL é permitido. Em AUTO a escrita de atuador é recusada. |
| FC05, CO10 | 1 seleciona AUTO; 0 seleciona MANUAL. Ao transferir para MANUAL, os comandos acompanham o estado efetivo. A mudança de modo não gera aquisição. |
| FC05, CO11 | Valor ON solicita um pulso. Se pressão >5 bar retorna 06; em condição segura limpa o latch de pressão. Sem latch, confirma condição já segura. OFF não gera pulso. |
| FC03/06, HR0 | SP em décimos, inteiro entre 200 e 900. A confirmação está em IR8. Valor fora do limite retorna 03. |

FC05 recebe exclusivamente FF00/0000 no fio. Guardas são avaliadas na escrita. O destinatário aplica os comandos aceitos antes do eco de escrita e atualiza os estados passivos. O eco sozinho não comprova um efeito. Um cliente confirma com FC04(8,2). O echo recebido e o trip de pressão limpo confirmam o rearme em condição segura. **Se a resposta à escrita se perder, a leitura passiva não identifica a autoria do pulso**. O resultado continua incerto e o cliente não repete a escrita automaticamente.

Leitura/escrita que cruza um endereço não publicado retorna 02 e não tem efeito parcial. Quantidade zero retorna 03. Somente as seis funções listadas são suportadas. FC05 atua no espaço CO e FC06 no HR. Os sensores pertencem aos espaços IR/DI, cuja escrita não é oferecida pelo protocolo. Consultas, comandos, erros e falta de tráfego não geram valores. Uma repetição da leitura completa após timeout seria nova aquisição.

## Transição da versão anterior

A versão 1 usava IR8 para o relógio interno e a leitura parcial desde zero avançava a planta. A versão 2 usa IR8 para SP e IR9 para estados. A antiga CO12 deixa de existir. Atualizar o cliente e o mapa em conjunto e manter a versão anterior em uma bancada separada durante a migração. A dinâmica, os cenários de ensaio e o relógio interno são privados do equipamento.

## Exemplo no fio

O formato de FC01–06 segue a especificação Modbus V1.1b3. Neste perfil, a exceção 06 numa escrita de campo informa que o equipamento não aceita o pedido no estado atual. Interpretar o código com a operação e o estado passivo; repetir um pulso automaticamente é inadequado. [Especificação de protocolo da Modbus Organization](https://www.modbus.org/docs/Modbus_Application_Protocol_V1_1b3.pdf)

O vetor em `Tests/Contratos/campo.json` contém a ADU completa, os dez registradores e os valores esperados. O identificador de transação é ecoado. Para recuperar comunicação, testar uma leitura passiva e retomar a aquisição no próximo período da IHM.

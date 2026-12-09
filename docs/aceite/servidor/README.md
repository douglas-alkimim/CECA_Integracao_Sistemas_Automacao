# I002 · servidor Modbus

**Aceite individual de bancada em 07/12/2026.** Foram exercitados o modelo, as seis regras, a imagem concorrente e a entrada TCP no Windows. O processo da imagem Linux também abriu a porta e respondeu a uma leitura industrial comum.

| Ensaio | Observado |
|---|---|
| Degrau com 50%, vazão +6 m³/h e retenção de 5 min | 52,5%, 55,0% e 57,5%, erro zero nos três valores. Com 0 e −6: 50 e 47,5%. Saturações em 0 e 100%. |
| Regras e retorno | R1 a R5 foram exercitadas nos limiares e ±0,1 ponto de nível. R6 em 4,99/5,00/5,01 bar e nos dois modos. A retenção sobreviveu à queda de pressão e um pulso em condição segura liberou o trip. |
| Contenção de leitura | 12 fotografias, cinco clientes concorrentes e 12 passos. Nível de 52,5 a 80% em passos de 2,5. Em cada resposta, a pressão manteve a relação configurada com o nível e as entradas/estados foram os esperados. |
| Passividade | Em equilíbrio e saturação, repouso, sete operações de consulta/parâmetro e leituras parciais FC04 iniciadas em zero somaram zero passos. Três leituras completas somaram três passos mesmo com o nível constante. |
| Comandos e falhas | Verificados SP, modo e atuação confirmados passivamente; função, endereço, intervalo e valor recusados. Oito escritas concorrentes de partida contra nível bloqueado retornaram 06. Sem aquisição de processo por escrita ou leitura de confirmação. |
| Composition | 100 construções sob contenção publicaram o mesmo caso público. Após falha inicial de configuração a classe estava sem instância e uma tentativa válida funcionou. Outra classe concreta manteve sua própria instância. |
| Encerramento em contêiner | O listener recebeu o SIGTERM do Docker. O comando de parada terminou em 0,16 segundo com timeout configurado em quatro segundos. |
| Cliente externo | O cliente pyModbusTCP 0.3.0 leu FC01/02/03/04 pelo loopback da máquina com a imagem final em contêiner. Os IR retornados foram `[16972,15721,0,0,16663,19469,15921,23593,600,12]`. SP, modo e todos os estados das quatro áreas concordaram. |
| Imagem isolada | Imagem construída usando só `Apps/ServidorModbus`. Contêiner em rede `none`; cliente na própria interface de loopback, pedido `00 13 00 00 00 06 01 04 00 00 00 0a`. Resposta `00 13 00 00 00 17 01 04 14 42 4b 8d 9c 00 00 00 00 41 1d e3 c2 3e 5c 02 dc 02 58 00 0c`. LT-101 = 50,888290%, SP = 60,0%, modo automático, válvula aberta. |

Na raiz: `python -B Tests/ServidorModbus/verificar.py` (seis testes, Python 3.12.14). Construção: `docker build -t tq100-campo:w002 Apps/ServidorModbus`. Execução: `docker run --rm -p 127.0.0.1:1502:1502 tq100-campo:w002`. O fonte do ensaio permite repetir limitações, condições iniciais e os pedidos TCP. Na imagem Linux a versão Python é 3.12.13; o digest base foi fixado no Dockerfile. [Operação e modelo](../../../Apps/ServidorModbus/README.md) e [ensaio TCP](../../../Tests/ServidorModbus/verificar.py).

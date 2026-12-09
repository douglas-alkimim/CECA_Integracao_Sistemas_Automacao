# Servidor Modbus TCP do TQ-100

O equipamento controla duas bombas e a válvula de saída do tanque. Em `Apps/ServidorModbus`, execute `python main.py` com Python 3.11 ou superior. A imagem Docker usa Python 3.12.13 e apenas a biblioteca padrão. Pare com Ctrl+C ou encerre o contêiner. `TQ_MODBUS_HOST` e `TQ_MODBUS_PORT` configuram o listener (padrão 127.0.0.1:1502, Unit ID 1). Consulte [as funções e exemplos no fio](Contracts/README.md).

| Caminho | Conteúdo |
|---|---|
| `main.py` | Entrada e ciclo de vida do listener. |
| `excecoes.py` | Exceção neutra que transporta o código de recusa de campo. |
| `Boundaries/` | Framing TCP e tradução da resposta do caso público para Modbus. |
| `Compositions/` | Montagem concreta, privativa do processo, com publicação protegida por trava. |
| `PlantaNivel/` | Modelo, intertravamentos, caso público e imagem de campo. |
| `Contracts/` | Mapa v2 do equipamento e semântica das funções. |
| `Dockerfile` e `.dockerignore` | Imagem independente e exclusão dos caches locais. |

## Modelo e bancada

Na avaliação das telas, os cenários privados `alto-estavel` e `baixo-estavel` conservam níveis de 97% e 8% por balanço de vazão líquida nula. `pressao-persistente` mantém 6 bar, e `retida` inicializa pressão normal com trip ainda ativo para testar o rearme. Cada cenário inicia em outro processo de campo.

Se surgir um trip em MANUAL, o equipamento desliga ambas as bombas e limpa seus comandos mantidos. FC01 e FC02 passam a indicar zero. Após o rearme, a bomba permanece desligada até nova solicitação do operador. O ensaio TCP verifica as leituras antes e depois do pulso.

Para volume útil de 20 m³, `dL/dt = 5 (Qentrada − Qsaída)` com tempo em horas e nível em pontos percentuais. A função entre desvios de vazão líquida e nível é `G(s)=5/s`. Reter a vazão durante 1/12 hora produz o incremento `(5/12)·(Qentrada−Qsaída)` por aquisição. O nível satura em 0 e 100%. Bombas e carga do tanque influem na pressão e na entrada. A demanda de consumo tem picos de manhã e à noite. A válvula e a raiz quadrada do nível modulam a vazão de saída. Há ruído de instrumentação em vazão/pressão. O balanço usa as próprias vazões publicadas, e independe do intervalo de parede entre pedidos.

As seis regras e suas fronteiras estão na [ficha arquitetural](../../docs/arquitetura.md). Uma leitura completa FC04(0,10) produz um único intervalo; FC04(8,2) devolve SP/estados efetivos sem evoluir o processo. O servidor registra no log privado a contagem de aquisições. A imagem é copiada sob o mesmo lock da evolução. Cada resposta conserva os valores daquele instante mesmo sob contenção.

Somente no processo do equipamento, `TQ_SEMENTE` fixa a semente aleatória, e `TQ_CENARIO=normal|alto|pressao` seleciona condições iniciais para bancada. `alto` inicializa nível 97% e bloqueio ativo. `pressao` mantém 6 bar nas duas primeiras aquisições e uma retenção que persiste após normalização até um rearme. Nunca configurar esses parâmetros na API ou nos supervisórios. O teste determinístico injeta vazão constante apenas dentro do processo do ensaio. Rodar na raiz `python -B Tests/ServidorModbus/verificar.py`.

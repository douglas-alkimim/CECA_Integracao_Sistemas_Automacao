# Entenda o TQ-100

Um reservatório de 20 m³ fornece água pela válvula XV-102. A bomba principal P-101 repõe o volume perdido. A reserva P-102 ajuda quando a diferença para a referência é grande. O objetivo é manter o nível próximo do valor desejado sem ficar ligando e desligando as bombas a cada pequena oscilação.

## Comece pelo inicializador

O [main do backend](../Apps/Backend/main.py) cria o FastAPI e inclui cinco grupos de rotas. Procure `app.include_router(medicoes.router)` e siga para [medicoes.py](../Apps/Backend/Boundaries/Http/medicoes.py). O prefixo `/planta/medicoes` junto da rota `/atual` forma o endereço de aquisição.

O [main do servidor](../Apps/ServidorModbus/main.py) chama `servir()`. O [main do Streamlit](../Apps/IhmStreamlit/main.py) abre o painel da sessão. A vista ScadaBR carrega [main.js](../Apps/IhmScadaBR/main.js) para ativar a interface do navegador.

## Acompanhe uma medição

1. Em [coleta.py](../Apps/IhmStreamlit/Boundaries/Browser/coleta.py), uma sessão reserva o próximo vencimento. No ScadaBR o HTTP Retriever de [projeto.json](../Apps/IhmScadaBR/Config/projeto.json) cumpre o mesmo papel, inclusive com o navegador fechado.
2. A rota `GET /planta/medicoes/atual` de [medicoes.py](../Apps/Backend/Boundaries/Http/medicoes.py) registra a origem. [UseCase_AcquireMeasurement](../Apps/Backend/Domains/Supervision/UseCases/UseCase_AcquireMeasurement.py) ordena leitura e armazenamento.
3. [Tool_PymodbusClient](../Apps/Backend/Domains/Supervision/Tools/Implementations/Tool_PymodbusClient.py) solicita uma fotografia FC04. Quatro números de 32 bits ocupam oito palavras. A nona guarda a referência em décimos. A décima guarda seis bits, quatro estados e duas proteções.
4. [Tool_AtomicImage](../Apps/ServidorModbus/Domains/LevelPlant/Tools/Implementations/Tool_AtomicImage.py) atualiza a memória pelo tempo transcorrido. A [entidade](../Apps/ServidorModbus/Domains/LevelPlant/Entities/Entity_Tank.py) calcula os estados, o fluxo, o próximo nível e as proteções.
5. [Tool_SqliteHistory](../Apps/Backend/Domains/Supervision/Tools/Implementations/Tool_SqliteHistory.py) grava a medição em [src/Data/database.db](../Data/README.md). O Streamlit recebe a resposta. O painel do ScadaBR lê o último resultado do seu Retriever. O [catálogo](../Apps/Backend/Contracts/catalogo.json) identifica as nove variáveis monitoradas.
6. Ambas as estações mostram o histórico comum de `medicoes`. Os dados do próprio ScadaBR, como eventos e objetos de configuração, ficam no Derby.

## Faça a conta

Com 50% de nível o tanque contém 10 m³. Se entram 12 e saem 6 m³/h por cinco minutos, o volume aumenta `6 × 5/60 = 0,5 m³`. Divida por 20 e multiplique por 100. O nível passa a 52,5%. Repetindo com vazões constantes chega a 55% e 57,5%. Esse é o [degrau de referência](../Tests/Contratos/degrau.json).

Sem requisições o processo não gasta ciclos calculando a planta. Depois de uma pausa de dez períodos, a próxima leitura recupera os dez. Outra leitura no mesmo período não duplica o cálculo. A física permanece interna ao equipamento. O [contrato de campo](../Apps/ServidorModbus/Contracts/README.md) independe dessa implementação.

## Acompanhe uma ordem

Ao selecionar Manual e ligar P-101, a IHM gera um UUID. O backend reserva a intenção em `eventos`. Só então envia FC05 e compara eco e estado. Uma partida bloqueada é recusada pelo equipamento. Se faltar confirmação, consulte o pedido. Repetir um pulso com novo UUID seria uma nova ordem.

Em Automático, SP de 60% liga a principal abaixo de 52% e desliga acima de 64%. Dentro da banda conserva o estado. Essa memória é a histerese. Confira as [seis regras](Arquitetura.md#planta-e-regras). Para mudar a condição inicial, ajuste [planta.yaml](../Config/planta.yaml) e reconstrua o serviço. Cada reinício do campo parte das condições configuradas.

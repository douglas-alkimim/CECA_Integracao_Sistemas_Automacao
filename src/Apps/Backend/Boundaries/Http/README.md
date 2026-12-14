# Interface HTTP

[main.py](../../main.py) cria o FastAPI e inclui os cinco roteadores. Cada operação usa os casos públicos obtidos por `Composition_Supervision()`. A [especificação v2](../../Contracts/openapi.json) descreve os 13 endpoints.

| Arquivo | Função |
|---|---|
| `sistema.py` | Inicia e encerra a supervisão. Expõe a prontidão e o catálogo de variáveis. |
| `medicoes.py` | Adquire e grava uma medição em `/atual`. Consulta `/ultima` e `/historico` sem ler o campo. |
| `comandos.py` | Valida modo, atuador, referência e rearme em JSON. Compartilha a execução das intenções com o canal ScadaBR. |
| `eventos.py` | Consulta eventos, último pedido por origem e resultado de um UUID. |
| `scadabr.py` | Valida o formulário do HTTP Sender por inteiro antes de encaminhar as intenções na ordem recebida. |
| `contrato.py` | Carrega o OpenAPI, o padrão do formulário, os tipos de origem e os cabeçalhos de intenção. |
| `erros.py` | Padroniza falhas e registra os tratadores de validação e indisponibilidade. |

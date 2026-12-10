# Interface HTTP

`Http/app.py` publica as rotas FastAPI do contrato v2, valida parâmetros, converte o formulário do ScadaBR e encaminha ações aos casos públicos da composition. O ciclo de vida da aplicação inicializa a persistência e libera suas conexões.

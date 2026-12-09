# Montagem da IHM

`ComposicaoOperacao.py` lê e valida `API_URL`, monta o cliente REST e o detector de alarmes e expõe o caso público de operação. O lock protege a construção por classe e processo. O cliente não retém conexão nem sessão de operador.

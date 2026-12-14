# Transporte Modbus TCP

`server.py` inicia o listener pymodbus. O adaptador `Pedido` conserva a palavra original de FC05, encaminha FC01–06 ao caso público e responde com eco ou exceção do mapa.

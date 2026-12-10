# Boundary Modbus TCP

`server.py` inicia `Composition_Plant`, o relógio autônomo e o `ModbusTcpServer`. Os blocos de coils, entradas discretas e registradores consultam `UseCase_OperateField` sem evoluir a planta.

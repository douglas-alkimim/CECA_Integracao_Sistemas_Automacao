# Implementações de infraestrutura

| Arquivo | Responsabilidade |
|---|---|
| `Tool_PymodbusClient.py` | Implementa `InterTool_Field` com `pymodbus`, lê FC04 e escreve FC05/FC06. |
| `Tool_SqliteHistory.py` | Implementa `InterTool_History` com `sqlite3`, esquema v2 e uma transação por operação. |

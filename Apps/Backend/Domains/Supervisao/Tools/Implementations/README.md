# Implementações de infraestrutura

| Arquivo | Responsabilidade |
|---|---|
| `modbus_tcp.py` | Implementa `Campo`, verifica o quadro Modbus e diferencia a perda antes/depois de um envio. |
| `sqlalchemy_historico.py` | Implementa `Historico` com uma sessão SQLAlchemy por operação. |
| `persistencia.py` | Apoia a implementação de armazenamento com criação e verificação transacional do esquema v2. |

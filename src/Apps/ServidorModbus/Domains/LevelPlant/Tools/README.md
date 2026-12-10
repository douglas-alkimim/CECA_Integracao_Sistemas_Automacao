# Interfaces de LevelPlant

| Arquivo | Capacidade |
|---|---|
| `InterTool_FieldImage.py` | Leitura e escrita atômicas da imagem Modbus. |
| `InterTool_SimulationClock.py` | Início e parada do laço autônomo. |
| `Implementations/` | Adaptadores concretos da imagem e do relógio. |

As leituras nunca chamam `Entity_Tank.advance()`; o avanço pertence ao relógio.

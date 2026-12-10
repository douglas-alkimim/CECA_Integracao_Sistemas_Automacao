# Servidor Modbus do TQ-100

O equipamento controla duas bombas e a válvula de saída do tanque. A implementação usa Python 3.12 e `pymodbus`; a simulação evolui em um laço próprio, com `TQ_SIM_INTERVAL` (padrão 1 s real por passo de 5 min simulados). FC01/FC02/FC03/FC04 apenas devolvem a fotografia corrente e não avançam a planta.

| Entrada | Responsabilidade |
|---|---|
| `Boundaries/ModbusTcp/server.py` | Listener `pymodbus`, datastore e ciclo do relógio. |
| `Composition/Composition_Plant.py` | Monta entidade, imagem atômica, casos e relógio. |
| `Contracts/Modbus/map.v2.json` | Mapa v2 publicado pelo fornecedor. |
| `Domains/LevelPlant/` | Entidade do tanque, imagem, casos e ferramentas. |
| `Exceptions/` | Recusa operacional e erro de protocolo. |
| `requirements.txt` | Dependência `pymodbus` fixada. |

## Executar

Na raiz, com o ambiente do servidor:

```powershell
python -m Boundaries.ModbusTcp.server
```

Variáveis: `TQ_MODBUS_HOST` e `TQ_MODBUS_PORT` (padrão `127.0.0.1:1502`), `TQ_SIM_INTERVAL`, `TQ_SEMENTE` e `TQ_CENARIO=normal|alto|pressao|...`. Os cenários são exclusivos do processo do equipamento. O teste determinístico fica em `src/Tests/ServidorModbus/verificar.py`.

Consulte [as funções e exemplos no fio](Contracts/README.md) e o [mapa v2](Contracts/Modbus/map.v2.json).

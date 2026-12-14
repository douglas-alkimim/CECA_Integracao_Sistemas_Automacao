# Servidor Modbus do TQ-100

O equipamento controla duas bombas e a válvula de saída do tanque. A memória calcula apenas os períodos completos pendentes no instante de um acesso. O perfil inicial de `src/Config/planta.yaml` representa cinco minutos por segundo real. A abertura de uma conexão TCP sem uma operação de memória não calcula a planta.

| Entrada | Responsabilidade |
|---|---|
| `main.py` | Configura os logs e inicia o laço assíncrono do servidor TCP. |
| `Boundaries/ModbusTcp/server.py` | Listener `pymodbus` e tradução das funções do mapa. |
| `Composition/Composition_Plant.py` | Monta entidade, imagem atômica, caso público e parâmetros. |
| `Contracts/Modbus/map.v2.json` | Mapa v2 publicado pelo fornecedor. |
| `Domains/LevelPlant/` | Entidade do tanque, imagem, casos e ferramentas. |
| `Exceptions/` | Recusa operacional e erro de protocolo. |
| `requirements.txt` | Versões de pymodbus e PyYAML. |

## Executar

Em `src/Apps/ServidorModbus` com as dependências do servidor, execute

```powershell
python main.py
```

Variáveis: `TQ_MODBUS_HOST` e `TQ_MODBUS_PORT` (padrão `127.0.0.1:1502`), `TQ_SIM_INTERVAL`, `TQ_SEMENTE` e `TQ_CENARIO=normal|alto|pressao|...`. Os cenários são exclusivos do processo do equipamento. O teste determinístico fica em `src/Tests/ServidorModbus/verificar.py`.

Consulte [as funções e exemplos no fio](Contracts/README.md) e o [mapa v2](Contracts/Modbus/map.v2.json).

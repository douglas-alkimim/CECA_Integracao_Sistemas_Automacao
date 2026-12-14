# Ensaio do equipamento

Execute `uv run --with pymodbus==3.8.6 --with PyYAML==6.0.4 python -B src/Tests/ServidorModbus/verificar.py` na raiz. O verificador inicia o servidor real em subprocesso com `TQ_SIM_INTERVAL` curto e confere, por `pymodbus`:

- duas leituras próximas não avançam a planta;
- na próxima operação, todos os intervalos completos são recuperados uma única vez;
- FC01/02/03/04/05/06, recusas, modo manual, setpoint e rearme;
- eco e códigos de exceção conferidos no transporte TCP.

Com um equipamento isolado já em execução:

```powershell
uv run --with pymodbus==3.8.6 src/Tests/ServidorModbus/cliente_independente.py --host 127.0.0.1 --porta 1502
```

O cliente independente valida as quatro leituras no mapa v2. Os resultados de aceite são consolidados em `src/Docs/Aceite.md`.

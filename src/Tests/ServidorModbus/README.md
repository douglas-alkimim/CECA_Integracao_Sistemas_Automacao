# Ensaio do equipamento

Execute `uv run --with pymodbus==3.8.6 python -B src/Tests/ServidorModbus/verificar.py` na raiz. O verificador inicia o servidor real em subprocesso com `TQ_SIM_INTERVAL` curto e confere, por `pymodbus`:

- duas leituras próximas não avançam a planta;
- após o intervalo, a fotografia muda sem leitura externa;
- FC01/02/03/04/05/06, recusas, modo manual, setpoint e rearme;
- ausência de `socketserver`, `struct` e MBAP manual na boundary.

Com um equipamento isolado já em execução:

```powershell
uv run --with pymodbus==3.8.6 src/Tests/ServidorModbus/cliente_independente.py --host 127.0.0.1 --porta 1502
```

O cliente independente valida as quatro leituras no mapa v2. Os resultados de aceite são consolidados em `src/Docs/Aceite.md`.

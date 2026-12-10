# Ensaio independente do backend

Na raiz de Douglas, com os pacotes de `src/Apps/Backend/requirements.txt` disponíveis, execute `python -B src/Tests/Backend/verificar.py`. O programa usa portas efêmeras de loopback e bancos temporários. Copia o backend para um diretório isolado e inicia `Boundaries.Http.app:app` com Uvicorn, sem módulos de outras aplicações.

O substituto `equipamento.py` usa `pymodbus` como servidor Modbus TCP, mantém os contadores de leitura, observação passiva e escrita, e injeta perda de eco, falha passiva e valor inválido. A suíte cobre criação e recusa de esquema, rollback de DDL, concorrência, comandos, deduplicação de UUID, auditoria, lote do ScadaBR e reinício.

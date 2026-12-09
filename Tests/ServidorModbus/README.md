# Ensaio do equipamento

Execute `python -B Tests/ServidorModbus/verificar.py` na raiz do projeto. O verificador inicia listeners em portas aleatórias de loopback, acessa o protocolo por sockets independentes e consulta uma sonda privada do processo de teste para contar aquisições. Ele usa a biblioteca padrão, o equipamento e os vetores numéricos versionados.

Com um equipamento isolado já em execução, `uv run Tests/ServidorModbus/cliente_independente.py --host 127.0.0.1 --porta 1502` verifica a interoperabilidade das quatro funções de leitura com pyModbusTCP 0.3.0. Usar uma bancada sem outras fontes de aquisição durante essa comparação. Os resultados estão em `docs/aceite/servidor/`.

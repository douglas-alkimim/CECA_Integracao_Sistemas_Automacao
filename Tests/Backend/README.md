# Ensaios independentes do backend

Na raiz de Douglas, com os pacotes de `Apps/Backend/requirements.txt` disponíveis, execute `python -B Tests/Backend/verificar.py`. O programa usa portas efêmeras de loopback e bancos temporários. Copia o backend para um diretório isolado para exercitar a entrada `main.py` sem módulos de outras aplicações.

| Arquivo | Finalidade |
|---|---|
| `verificar.py` | Ensaios de criação e verificação do esquema v2, rollback, recusa de base incompatível, concorrência, singleton, histórico, persistência de intenções, falhas, reinício e formulário do ScadaBR sobre REST real. |
| `equipamento.py` | Substituto Modbus TCP determinístico com controle de exceção, perda de eco e falha de confirmação. Possui contadores independentes de leituras e pulsos. |

A suíte cria todas as bases em diretórios temporários e não usa fixtures antigas. A produção não importa estes módulos.

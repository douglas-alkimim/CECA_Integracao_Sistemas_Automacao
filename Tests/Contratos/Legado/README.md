# Oráculo de migração do histórico

| Arquivo | Finalidade |
|---|---|
| `planta_nivel_v0.db` | Cópia byte a byte antes da refatoração. Usar uma cópia temporária desta fixture para cada ensaio que escreva dados. |
| `linhas-v0.json` | Valores de todas as colunas das 25 medições e coleção vazia das ocorrências, ordenados por ID. |
| `evento-de-ensaio.json` | Evento sintético para testar migração quando houver texto legado. Inserir apenas em cópia descartável. |
| `verificar.py` | Confere os arquivos arquivados, restaura o banco em diretório temporário e compara esquema e linhas. |

## Contrato de conservação

| Origem v0 | Transformação verificável |
|---|---|
| `medicoes.id` | Preservar o inteiro e a ordem de aquisição. Após a carga fornecida, a próxima medição recebe ID maior que 25. |
| `medicoes.data`, `medicoes.hora` | Preservar o dia civil e a hora local com precisão de segundos. A base não registra fuso. Para esta entrega usar a hipótese explícita `America/Sao_Paulo` na interpretação desses campos. O primeiro instante corresponde a `2026-11-11T23:25:20Z`. Uma projeção em UTC deve ser reversível para os valores civis de origem. |
| `medicoes.nivel`, `vazao_entrada`, `vazao_saida`, `pressao_recalque`, `setpoint_nivel` | Manter os cinco números de engenharia célula a célula, inclusive zeros. Comparar a precisão armazenada, sem arredondamento adicional. |
| `medicoes.bomba_1`, `bomba_2`, `valvula_saida`, `modo_automatico` | Manter os quatro estados 0/1 e a associação com o ID. |
| `medicoes.trip_nivel`, `trip_pressao` | Manter os dois indicadores de proteção no registro da aquisição correspondente. |
| `medicoes.hora_simulada` | Preservar o texto por ID no acervo privado. O horário industrial do histórico REST provém de `data` e `hora`. |
| `eventos.id`, `data`, `hora`, `descricao` | Preservar ID, instantes locais e texto integral. Na auditoria identificar os registros como legados. Origem da IHM, resultado efetivo e confirmação de campo eram desconhecidos. Conservar essa incerteza, inclusive quando a descrição contém um pedido de operador. |
| Metadados novos | Identificar a proveniência histórica dos registros importados. As colunas opcionais originais admitem `NULL`. Em um arquivo de entrada diferente, uma célula ausente exige preservação ou recusa explícita anterior ao corte. |

## Ensaio de migração e reversão

1. Executar `python -B Tests/Contratos/Legado/verificar.py`. Havendo divergência de hash, integridade, estrutura ou dados, guardar a saída e obter uma cópia verificada antes de migrar.
2. Fechar as conexões do serviço ao destino. Preparar um arquivo novo de trabalho na pasta de ensaio, preservando tanto a origem quanto qualquer destino anterior. Verificar SHA-256 e abrir a origem para leitura.
3. Migrar a cópia de trabalho pelo procedimento do backend. Fazer a gravação das tabelas, da correspondência com o legado e do marcador de versão em transação. Verificar contagens, IDs, todos os campos acima e o marcador apenas ao fim da carga. Repetir o mesmo comando e comparar as chaves e os dados. A segunda passagem deve produzir zero linhas adicionais.
4. Ensaiar a entrada com eventos em uma segunda cópia, inserindo a linha de `evento-de-ensaio.json` na tabela `eventos` antes da migração. Conferir acentos, caracteres especiais, instante, ID e origem legada no registro migrado.
5. Interromper uma migração em cópia descartável após as primeiras inserções e antes do commit. Conferir o rollback, comparar o SHA-256 da origem e repetir o procedimento. Usar data e hora reais mais o ID para comprovar a ordenação dos registros com o mesmo instante. Exercitar a próxima aquisição e o reinício somente após aprovação da cópia.
6. Para desfazer o corte, suspender a escrita, guardar o arquivo migrado com suas transações pelo mecanismo de backup do SQLite, e verificar a cópia. Extrair a entrada `api/planta_nivel.db` de `originais.zip` para uma pasta nova, conferir o hash e o esquema v0 e retomar com a versão de aplicação compatível. Se houve novas aquisições desde o corte, manter o banco migrado para reconciliá-las. A restauração do acervo representa o instante anterior à migração.

A captura e a restauração do v0 foram executadas em W001. Os ensaios com o migrador e com as entradas reais pertencem aos itens I003 e I006 do plano.

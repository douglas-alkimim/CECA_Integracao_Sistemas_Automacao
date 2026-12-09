# Acervo anterior à refatoração do TQ-100

Em 7 de dezembro de 2026, o arquivo `api/planta_nivel.db` ocupava 24.576 bytes e usava SQLite com `user_version=0`. As 25 medições vão do ID 1, em 11/11/2026 às 20h25min20s, ao ID 25, às 20h26min08s. O banco registrava zero eventos e o último valor de autoincremento de `medicoes` era 25.

| Arquivo | Uso |
|---|---|
| `inventario.json` | Caminho original, SHA-256, tamanho e destino planejado de cada arquivo. Inclui o cache Python, que pode ser regenerado a partir do fonte. |
| `originais.zip` | Cópia dos 17 arquivos de autoria, dados e enunciado, incluindo os inicializadores, o tema oculto do Streamlit, a configuração ScadaBR e os fundos de tela. Usar para recuperação do legado em pasta separada. |
| `sqlite-v0.json` | Estrutura completa das duas tabelas, primeiro e último registros, versão do esquema, integridade e sequência de IDs. |

O SHA-256 de `originais.zip` é `be540eca78f71abf52ef39c0992efa7172a25c3a6f1ccd775ed30ddc6f9a806d`. O SHA-256 do banco original é `e9ac7fd2b5e27e882ff98c8174bd55265473541c8eee181dbaa54cfc92ca3fac`. O acervo contém a configuração original das IHMs, onde ainda existia comunicação ScadaBR–Modbus. A finalidade dessa configuração é recuperação e comparação histórica.

## Ensaio realizado

Na raiz de `Integracao_Douglas`, com Python 3.12.14 e SQLite 3.53.1, foi executado o comando abaixo.

```powershell
python -B Tests/Contratos/Legado/verificar.py
```

O verificador comparou o SHA-256 do ZIP, seu índice, o tamanho e o SHA-256 dos 17 membros. Restaurou o banco em pasta temporária, verificou a igualdade byte a byte com a fixture, obteve `ok` em `PRAGMA integrity_check` e conferiu esquema, sequência e conteúdo das 25 linhas com os registros de referência. O teste usa apenas a biblioteca padrão. O banco de operação não participa do ensaio.

A receita de migração, os dados de referência e as condições de reversão estão no [diretório de testes do legado](../../../../Tests/Contratos/Legado/README.md).

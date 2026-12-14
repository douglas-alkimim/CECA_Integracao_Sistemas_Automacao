# Backend de supervisão do TQ-100

Esta aplicação atende as duas IHMs por REST, lê e comanda um equipamento Modbus TCP com `pymodbus` e mantém o histórico e a auditoria em SQLite com `sqlite3`. Apenas a consulta de aquisição lê o bloco completo de campo. O SQLite fica sob autoridade exclusiva deste processo.

| Entrada | Responsabilidade |
|---|---|
| `requirements.txt` | Dependências da aplicação, incluindo `pymodbus`. |
| `main.py` | Cria o FastAPI com o ciclo de vida, middleware, contrato e cinco roteadores. |
| [Boundaries/Http/](Boundaries/Http/README.md) | Rotas por assunto, validação e tradução de resultados. |
| `Composition/` | Construção do grafo de supervisão. |
| `Contracts/` | OpenAPI e catálogo público das IHMs. |
| `Domains/Supervision/` | Casos de uso, DTOs, entidades e portas. |
| `Exceptions/` | Falhas neutras de campo, armazenamento e conflito de intenção. |

## Iniciar

Na raiz do projeto, crie um ambiente virtual e instale `src/Apps/Backend/requirements.txt`. Entre em `src/Apps/Backend` e execute o comando abaixo.

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

A documentação interativa fica em `http://127.0.0.1:8000/docs`. Para conferir a prontidão use `GET /saude`. O transporte do campo é aberto sob demanda por operação.

| Variável | Padrão | Significado |
|---|---|---|
| `TQ_HTTP_PORT` | `8000` | Porta publicada pelo Compose em `127.0.0.1`. Na execução nativa, use `--host` e `--port` do Uvicorn. |
| `TQ_MODBUS_HOST`, `TQ_MODBUS_PORT`, `TQ_MODBUS_UNIT` | `127.0.0.1`, `1502` | Destino Modbus com unidade 1 por padrão. No Compose indicar o nome do serviço de campo. |
| `TQ_MODBUS_TIMEOUT` | `2.0` | Timeout de uma transação, sem repetição automática. |
| `TQ_DB_PATH` | `src/Data/database.db` no projeto, `/Data/database.db` no contêiner | [Banco único](../../Data/README.md). Um valor relativo parte da pasta que contém `Config/`. |
| `TQ_CORS_ORIGINS` | Vazio | Origens HTTP permitidas, separadas por vírgula. O cliente servidor a servidor dispensa CORS. |

Para criar a imagem isoladamente, use `docker build -f src/Docker/Backend.Dockerfile -t tq100-backend src` a partir da raiz. O lock do processo mantém aquisição e commit na mesma ordem e serializa as escritas com as confirmações passivas. O perfil de bancada exige uma única instância e um único worker.

## Banco, confirmação e recuperação

No primeiro início, o backend cria o diretório e o esquema v2 em um arquivo vazio. Reinícios reutilizam o mesmo arquivo. Uma base de outra versão ou com esquema divergente é recusada com `Exception_StorageFailure`; preserve o arquivo e use um novo destino. Não há conversão de dados anteriores.

As tabelas de trabalho são `medicoes` e `eventos`. Cada operação abre uma conexão própria, configura `BEGIN IMMEDIATE`, executa SQL explícito e fecha a conexão após commit ou rollback. O esquema é criado e verificado em uma única transação; uma falha desfaz as tabelas parciais.

O cliente realiza uma única escrita industrial após gravar uma intenção com UUID único. Comando confirmado exige o eco e uma leitura passiva do valor efetivo. Se a resposta se perde, a tentativa fica incerta mesmo que uma consulta posterior encontre o rearme seguro. O estado durável de uma intenção interrompida pode continuar pendente, inclusive após reiniciar. Consultar seu UUID permite reconciliar a operação sem enviar novo pulso. Ver os formatos de lote, códigos de status e exemplos em [Contracts](Contracts/README.md).

Para outra bancada, siga o [roteiro de integração](../../Tests/Integracao/README.md) com uma pasta de teste isolada. Os testes independentes da API ficam em `src/Tests/Backend/`.

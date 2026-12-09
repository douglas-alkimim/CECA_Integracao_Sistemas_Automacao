# Backend de supervisão do TQ-100

Esta aplicação atende as duas IHMs por REST, lê e comanda um equipamento Modbus TCP e mantém o histórico e a auditoria em SQLite pelas sessões do SQLAlchemy. Apenas a consulta de aquisição lê o bloco completo de campo. O SQLite fica sob autoridade exclusiva deste processo.

| Entrada | Responsabilidade |
|---|---|
| `main.py` | Inicialização do Uvicorn com um worker. |
| `requirements.txt` | Dependências da aplicação. |
| `Dockerfile`, `.dockerignore` | Imagem autocontida e filtros do contexto de construção. |
| `Boundaries/` | Rotas, validação HTTP e tradução de resultados. |
| `Compositions/` | Construção do grafo de supervisão. |
| `Contracts/` | OpenAPI e catálogo público das IHMs. |
| `Domains/` | Domínio de supervisão com casos de uso, DTOs e portas. |
| `Exceptions/` | Falhas neutras de campo, armazenamento e conflito de intenção. |
| `dados/` | Pasta gerada na primeira execução nativa com o banco padrão. |

## Iniciar

Na raiz de Douglas, crie um ambiente virtual e instale `Apps/Backend/requirements.txt`. Entre em `Apps/Backend` e execute `python main.py` com o ambiente ativo. A documentação interativa fica em `http://127.0.0.1:8000/docs`. Para conferir a prontidão use `GET /saude`. O transporte do campo é aberto sob demanda por operação.

| Variável | Padrão | Significado |
|---|---|---|
| `TQ_API_HOST`, `TQ_API_PORT` | `127.0.0.1`, `8000` | Escuta HTTP. A imagem Docker define `0.0.0.0` dentro do contêiner. |
| `TQ_MODBUS_HOST`, `TQ_MODBUS_PORT` | `127.0.0.1`, `1502` | Destino Modbus, Unit ID 1. No Compose indicar o nome do serviço de campo. |
| `TQ_MODBUS_TIMEOUT` | `2.0` | Timeout de socket em segundos, sem repetição automática. |
| `TQ_DB_PATH` | `dados/planta_nivel.db` no app, `/dados/planta_nivel.db` na imagem | Destino gravável. Montar um volume local exclusivo em `/dados`. |
| `TQ_CORS_ORIGINS` | Vazio | Origens HTTP permitidas, separadas por vírgula. O cliente servidor a servidor dispensa CORS. |

Para criar a imagem isoladamente, use `docker build -t tq100-backend Apps/Backend` a partir da raiz de Douglas. O lock do processo mantém aquisição e commit na mesma ordem e serializa as escritas com as confirmações passivas. O perfil de bancada exige uma única instância e um único worker.

## Banco, confirmação e recuperação

No primeiro início, o backend cria o diretório e o esquema v2 em um arquivo vazio. Reinícios reutilizam o mesmo arquivo. Uma base de outra versão ou com esquema divergente é recusada com `FalhaArmazenamento`; o operador deve apagar/recriar o volume. Não há conversão de dados anteriores.

As tabelas de trabalho são `medicoes` e `eventos`. A consulta REST projeta apenas as colunas operacionais. O esquema é criado e verificado em uma única transação; uma falha desfaz as tabelas parciais.

O cliente realiza uma única escrita industrial após gravar uma intenção com UUID único. Comando confirmado exige o eco e uma leitura passiva do valor efetivo. Se a resposta se perde, a tentativa fica incerta mesmo que uma consulta posterior encontre o rearme seguro. O estado durável de uma intenção interrompida pode continuar pendente, inclusive após reiniciar. Consultar seu UUID permite reconciliar a operação sem enviar novo pulso. Ver os formatos de lote, códigos de status e exemplos em [Contracts](Contracts/README.md).

Para reiniciar do zero, pare os escritores, preserve uma cópia consistente do destino se quiser mantê-la e apague o arquivo do volume; o próximo início cria o esquema v2. Os testes independentes da API ficam em `Tests/Backend/`.

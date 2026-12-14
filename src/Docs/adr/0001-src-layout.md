# ADR 0001 · Layout e configuração do TQ-100

Decisão aceita para este trabalho. O perfil local da Vulcan coloca `Apps/` sob `src/` para separar os fontes das evidências de bancada. As aplicações são `ServidorModbus`, `Backend`, `IhmStreamlit` e `IhmScadaBR`. As demais pastas agrupam `Config/`, `Data/`, `Docs/`, `Docker/`, `Scripts/` e `Tests/`.

Cada YAML tem um consumidor. Não há código de domínio compartilhado. A imagem do backend recebe o contrato público do campo. A configuração nativa ScadaBR permanece junto da IHM. A raiz contém instruções, o inventário e as regras Git. `dist/` e `.operacao/` são saídas locais de ensaio.

## Inicialização e armazenamento

Um leitor deve conseguir abrir a raiz de cada aplicação e seguir a ativação de suas interfaces. Os processos Python começam em `main.py` e o painel do ScadaBR em `main.js`. Esses módulos configuram o ambiente e chamam as boundaries explicitamente. O FastAPI inclui os roteadores por assunto. Cada interface permanece responsável pela tradução do protocolo e pelo acesso aos casos públicos.

A execução nativa e o Compose usam `src/Data/database.db` para preservar um único histórico entre inicializações. O banco fica fora do Git e das imagens. As bancadas de teste usam cópias privadas para evitar gravações na base de operação.

Consulte o [perfil](../PERFIL_TRANSLATION.md) e o [guia](../Arquitetura.md) para limites e dependências.

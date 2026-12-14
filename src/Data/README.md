# Histórico do TQ-100

`database.db` guarda as medições (`medicoes`) e a auditoria dos comandos (`eventos`) em SQLite v2. O backend cria o arquivo no primeiro uso. O banco, os diários temporários `database.db-*` e as cópias de segurança ficam fora do Git e das imagens Docker.

A execução nativa e o Compose padrão usam o mesmo arquivo em `src/Data/database.db`. Inicie uma modalidade por vez. Apenas o backend monta esta pasta em `/Data`. As IHMs consultam a API. O ScadaBR conserva seus objetos nativos em um volume Derby separado.

## Preservar e restaurar

1. Feche o backend nativo ou use `.\src\Scripts\start.ps1 down` na raiz do projeto.
2. Guarde uma cópia da pasta inteira em outro local. Antes de restaurar, preserve a versão atual e recupere a cópia completa, mantendo os arquivos auxiliares junto do banco.
3. Inicie com `.\src\Scripts\start.ps1 up` e confira [as três últimas medições](http://127.0.0.1:8000/planta/medicoes/historico?quantidade=3) ou abra **Tendências**.

Ao mudar de computador, leve a cópia em separado. Para migrar da estrutura antiga, com os escritores parados, copie o banco íntegro de `dados/tq100-douglas/planta_nivel.db` para `src/Data/database.db` antes da primeira inicialização. Se já existir um destino, preserve ambos e confira os históricos antes de escolher a base.

As [bancadas de integração](../Tests/Integracao/README.md) usam `.operacao/<projeto>/Data/database.db`. Um teste nunca deve apagar nem substituir o histórico de operação.

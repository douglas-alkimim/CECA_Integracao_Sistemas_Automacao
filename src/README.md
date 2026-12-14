# Código e documentação do TQ-100

| Pasta | Conteúdo |
|---|---|
| `Apps/` | Quatro aplicações com contratos e dependências próprias. |
| `Config/` | Configurações YAML próprias de cada aplicação. |
| `Data/` | Histórico SQLite local do backend e instruções de recuperação. |
| `Docs/` | Arquitetura, operação, aceite, perfil de tradução e ADR. |
| `Tests/` | Verificadores de contratos, aplicações, integração e entrega. |
| `Scripts/` | Inicialização, importação e exportação. |
| `Docker/` | Compose e Dockerfiles centralizados. |
| `.dockerignore` | Filtros do contexto de build `src/`. |

`dist/` permanece na raiz como saída gerada, fora do índice e do contexto Docker.

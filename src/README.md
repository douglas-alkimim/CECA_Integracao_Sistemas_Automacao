# Código e documentação do TQ-100

| Pasta | Conteúdo |
|---|---|
| `Apps/` | Quatro aplicações com contratos e dependências próprias. |
| `Docs/` | Arquitetura, operação, aceite, perfil de tradução e ADR. |
| `Tests/` | Verificadores de contratos, aplicações, integração e entrega. |
| `Scripts/` | Inicialização, exportação e empacotamento. |
| `Docker/` | Compose e Dockerfiles centralizados. |
| `.dockerignore` | Filtros do contexto de build `src/`. |

`dist/` permanece na raiz como saída gerada, fora do índice e do contexto Docker.

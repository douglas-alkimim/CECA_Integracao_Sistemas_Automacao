# Scripts de operação

| Arquivo | Responsabilidade |
|---|---|
| `start.ps1` | Entrada PowerShell para `up`, `down`, `status`, `export`, `build` e `import`. |
| `start.sh` | Equivalente POSIX de `start.ps1`. |
| `exportar.py` | Exportação nativa do ScadaBR executada dentro da imagem importadora. |
| `package.py` | Empacotamento opcional da árvore em `dist/`; não é necessário para executar. |

A partir da raiz, use `./src/Scripts/start.ps1 up` ou `./src/Scripts/start.sh up`. As portas são configuráveis por `TQ_HTTP_PORT`, `TQ_STREAMLIT_PORT` e `TQ_SCADA_PORT`; o projeto Compose pode ser isolado com `COMPOSE_PROJECT_NAME`.

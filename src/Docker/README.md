# Docker do TQ-100

| Arquivo | Responsabilidade |
|---|---|
| `compose.yaml` | Quatro serviços e o importador do ScadaBR. |
| `Backend.Dockerfile` | Imagem FastAPI/SQLite. |
| `ModbusServer.Dockerfile` | Imagem do equipamento Modbus. |
| `ScadaBrHmi.Dockerfile` | Imagens do supervisor e do importador ScadaBR. |
| `StreamlitHmi.Dockerfile` | Imagem da IHM Streamlit. |

O contexto de build é `src/`; o filtro efetivo é `src/.dockerignore`. A partir da raiz, use `./src/Scripts/start.ps1 up` ou `./src/Scripts/start.sh up`.

# Bancada Docker

`compose.yaml` cria cinco serviços. A primeira construção usa o contexto `src/`. O projeto padrão é `tq100-douglas`. Use um nome de projeto e portas distintos para os ensaios.

| Imagem | Rede e armazenamento |
|---|---|
| `ModbusServer.Dockerfile` | `campo` em `backend_campo` interna. A porta 1502 fica privada. O estágio `dependencias` serve também à bancada substituta. |
| `Backend.Dockerfile` | `backend` une as três redes. Recebe o mapa v2 e monta `src/Data/` em `/Data` por bind mount. Porta local 8000. |
| `StreamlitHmi.Dockerfile` | `streamlit` em `streamlit_backend`, porta local 8501. |
| `ScadaBrHmi.Dockerfile` | `scadabr` e `importador` em `scadabr_backend`. Só o supervisor monta `supervisao:/root/db`. Porta local 8080. O importador recebe JSON e script de exportação em leitura e grava em `.operacao/exportacoes/`. |

O [histórico](../Data/README.md) fica em `src/Data/database.db` e é excluído do build por `src/.dockerignore`. Recriar os contêineres mantém o arquivo. A execução nativa reutiliza o mesmo caminho, com o backend Docker parado.

Para uma [bancada de teste](../Tests/Integracao/README.md), use os scripts com nome de projeto reservado. Eles acrescentam `src/Tests/Integracao/substituto.yaml` que troca a origem de `/Data` por `.operacao/<projeto>/Data/`. Usar apenas `compose.yaml` monta a pasta principal, inclusive ao trocar o nome do projeto.

Os [inicializadores](../Apps/README.md) são copiados com cada aplicação. O WAR inclui `uploads/main.js` junto das pastas da interface ScadaBR.

Para usar um equipamento compatível defina `TQ_HOST_EQUIPAMENTO`, `TQ_PORTA_EQUIPAMENTO` e, se necessário, `TQ_MODBUS_UNIT`. Os scripts iniciam as IHMs e o backend sem solicitar o serviço de campo local quando o host é externo. A substituição foi projetada para o mesmo contrato de funções, unidades, bits, tipos, escalas e ecos.

Para portas locais diferentes configure `TQ_HTTP_PORT`, `TQ_STREAMLIT_PORT` e `TQ_SCADA_PORT` antes de chamar os scripts. `TQ_SCADA_API` ajusta a URL pública e `TQ_CORS_ORIGINS` define as origens autorizadas pelo navegador. `TQ_SCADA_PROJECT` troca o JSON montado e `TQ_EXPORT_DIR` o destino das exportações. Caminhos relativos são resolvidos a partir desta pasta.

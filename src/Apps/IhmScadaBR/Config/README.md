# Configuração do ScadaBR

| Arquivo | Responsabilidade |
|---|---|
| `projeto.json` | Exportação nativa com fontes, pontos, vistas, publicador, alarmes e lista de leitura. |

A exportação usa a URL pública padrão `http://127.0.0.1:8000` e período de 5 s. O importador adapta endereços e período à bancada. As vistas dependem dos arquivos do painel incluídos na [imagem ScadaBR](../../../Docker/ScadaBrHmi.Dockerfile).

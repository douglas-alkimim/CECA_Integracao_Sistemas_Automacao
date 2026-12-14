# ScadaBR do TQ-100

O ScadaBR 1.2 continua sendo o runtime Java de terceiro. O TQ-100 não possui Java/JSP autoral: a configuração é importada por Python e o painel embarcado consome a API REST do backend. O ponto virtual `DP_INTENCAO_TQ100` envia ao HTTP Sender uma intenção com UUID novo por clique.

## Estrutura

| Entrada | Responsabilidade |
|---|---|
| `main.js` | Módulo de entrada do painel, chama `iniciar()` na interface do navegador. |
| `Config/projeto.json` | Fontes, 13 pontos, detectores de alarme, vistas, publicador e lista de leitura nativos. |
| `Boundaries/Browser/` | Painel HTML/CSS, boundary JavaScript e recursos do sinótico. |
| `Composition/Composition_Operation.js` | Monta o grafo de apresentação do navegador. |
| `Domains/Operation/` | Casos de uso, ferramentas, alarmes e projeções do operador. |
| `cliente_nativo.py`, `instalar.py` | Cliente da API nativa e importador Python do projeto. |

## Instalar e operar

O Compose principal usa `src/Docker/ScadaBrHmi.Dockerfile`. O alvo `importador` executa `instalar.py` e o alvo `supervisor` inicia o Tomcat do ScadaBR. Os recursos do painel são copiados para `uploads/` dentro do WAR, sem `javac`.

| Variável | Padrão | Significado |
|---|---|---|
| `PROJECT_FILE` | `/app/Config/projeto.json` | Projeto declarativo ou exportação nativa a importar. |
| `EXPORT_FILE` | `/entrega/scadabr.json` | Exportação nativa gravada após a instalação. |
| `TQ_API_URL` | `http://127.0.0.1:8000` | Origem pública do backend usada pelo painel no navegador. |
| `BACKEND_URL` | `http://backend:8000` | Origem interna usada pela fonte e pelo publicador HTTP. |
| `SCADABR_PERIODO` | `5` | Período da fonte HTTP, em segundos. |

O painel não exibe UUID, `alvo`, `origem` ou `intencao`. Os comandos mostram rótulos como “Bomba P-101”; o retorno usa “Pedido em andamento”, “Confirmado”, “Recusado” ou “Resultado incerto”. Os alarmes mostram prioridade, tag, condição, último valor válido, limite, horário e ação recomendada. O reconhecimento mantém um alarme ativo visível. Um alarme normalizado sem reconhecimento permanece pendente. O painel consulta a própria fonte via DWR e lê `/ultima?origem=scadabr`.

A página inicial abre a vista de supervisão. As vistas nativas de fonte e eventos continuam disponíveis para diagnóstico. A instalação usa uma base nova ou uma exportação nativa; a restauração usa `PROJECT_FILE` apontado ao JSON exportado e um volume novo.

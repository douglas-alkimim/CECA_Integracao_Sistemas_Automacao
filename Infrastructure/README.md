# Ambiente e utilitários de bancada

`empacotar.py` gera a distribuição de uma única raiz em `dist/`, o manifesto por arquivo e o SHA-256 do ZIP. Execute `python Infrastructure/empacotar.py --verificar` para conferir uma distribuição existente.

`compose.yaml` inicia quatro serviços e um importador que termina depois da configuração. `operar.ps1` é a entrada dos inicializadores Windows. `exportar.py` acessa a exportação nativa da instância já instalada. O banco histórico é montado apenas no backend; o Derby pertence ao supervisório. Somente o backend participa da rede de interfaces e da rede interna de campo.

No PowerShell, a partir da raiz, execute `./Infrastructure/operar.ps1 iniciar`. As imagens em falta são construídas pelo Compose. A primeira inicialização instala os objetos no supervisório. As seguintes preservam uma configuração já completa. Após alterações nos fontes, use `instalar` para reconstruir as imagens e `iniciar` para executá-las. Para consultar o estado ou parar conservando os dados, use `estado` ou `parar`. A operação `exportar` recupera do ScadaBR as alterações manuais vigentes em `.operacao/exportacoes/scadabr.json`. Para aplicar uma nova configuração ao volume existente, exporte primeiro e execute `importar`.

Portas publicadas em loopback: `TQ_HTTP_PORT` (8000), `TQ_STREAMLIT_PORT` (8501), `TQ_SCADA_PORT` (8080). Identifique bancadas independentes com `COMPOSE_PROJECT_NAME`; cada projeto terá seus próprios volumes. `TQ_EXPORT_DIR` e `TQ_SCADA_PROJECT` permitem selecionar um diretório de saída e arquivo de entrada por bancada. Paths relativos nesses parâmetros partem de `Infrastructure/`. As duas IHMs definem separadamente o período de aquisição. `TQ_PERIODO_SCADA` inicializa a fonte na importação (padrão 5 s).

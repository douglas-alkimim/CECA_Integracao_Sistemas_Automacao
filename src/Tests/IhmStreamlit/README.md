# Bancada de validação da IHM Streamlit

`stub.py` serve em loopback os vetores de `src/Tests/Contratos/Telas/`, registra requisições e permite introduzir falhas de aquisição, histórico e resposta de comando. `testes.py` exercita o cliente REST, as seis intenções, a composição, o reconhecimento independente e as regras de agenda. `navegador.py` inicia a IHM real, controla duas sessões Chromium por Playwright e salva os resultados com capturas. A bancada grava apenas no diretório de evidências indicado.

## Reproduzir

Com um ambiente Python 3.12 ativo, executar a partir da raiz do projeto:

```powershell
python -m pip install -r src/Apps/IhmStreamlit/requirements.txt
python -m pip install playwright==1.56.0
python -m playwright install chromium
python -B src/Tests/IhmStreamlit/testes.py
python -B src/Tests/IhmStreamlit/navegador.py --saida dist/verificacao/aceite/streamlit
```

Para usar Chromium previamente instalado, passar `--chromium CAMINHO_ABSOLUTO_DO_EXECUTAVEL`. O script inicia e encerra o fornecedor na porta 19101 e o Streamlit em 19102. A suíte de biblioteca padrão usa 19103. Executar com as portas livres. Os processos de aplicativo são iniciados sem acesso ao banco e ao equipamento. Apenas o stub responde ao endereço `API_URL` desta bancada.

## Verificações em navegador

O navegador cruza valores, tags, pontos amostrados e tipo de gráfico com as medições 701–703. A primeira sessão pausa as coletas, navega pelas tendências, consulta histórico em falha/vazio e reconhece o alarme de 705. A condição ativa continua identificada como reconhecida. A segunda sessão confirma que o reconhecimento e a pausa têm escopo do operador. O roteiro introduz falha de aquisição, dado antigo, recuperação, resposta lenta e recusa por alteração concorrente do modo. No rearme, o stub recebe o pulso e fecha a conexão. O navegador consulta a mesma intenção sem novo POST. A matriz `ST-A1…ST-A9` e `ST-H1…ST-H9`, o horário de cada chamada e os resultados entram em `navegador.json`.

| Interação na versão testada | Localizador Playwright |
|---|---|
| Supervisão, Tendências, Pausar aquisição | `get_by_text(rotulo, exact=True)` |
| Período de aquisição e Equipamento ou ação | `get_by_test_id("stSelectbox").filter(has=pagina.get_by_text(rotulo, exact=True)).locator("[data-baseweb='select']")`, depois `get_by_role("option", name=valor, exact=True)` |
| Enviar pedido, Consultar andamento, Reconhecer alarmes | `get_by_role("button", name=rotulo)` |
| Sinótico | `get_by_role("img", name="Sinótico do TQ-100")` |
| Tag e valores dos indicadores e curvas | `[data-indicador]` e `[data-tendencia]`, com a chave REST no atributo |
| Ocorrências | `.tq-al`, com prioridade, tag, condição, valor, limite, horário e ação visíveis |

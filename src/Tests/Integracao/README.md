# Ensaios integrados do TQ-100

| Arquivo | Função |
|---|---|
| `arquitetura.py` | Audita componentes, dependências, loops, vínculos de interface e ciclo de vida das compositions. Valida também a projeção de qualidade e alarmes do ScadaBR com Node.js. Usa Python com as dependências do backend. |
| `cadencias.cjs` | Opera fontes reais de coleta em quatro configurações e compara acessos HTTP, leituras FC04 e linhas SQLite com as telas pausadas ou ativas. Requer Node.js, Playwright e Docker. |
| `operador.py` | Opera o Chromium nas duas IHMs nos modos `integrado`, `alarmes`, `restauro` e `substituto`. Exige Playwright para Python e Chromium. |
| `cenarios.py` | Coordena condições privadas de campo, interrupção e retorno dos serviços na bancada isolada. |
| `dados.py` | Modos `isolamento` e `dados` para redes, volumes, persistência em `.operacao/<projeto>/Data/`, recriação do backend e troca de equipamento. Usa Python padrão e Docker. |
| `substituto.yaml` | Substitui a pasta de dados por uma pasta exclusiva da bancada e define o equipamento de teste Modbus na rede de campo. Sua fonte está em `src/Tests/Backend/equipamento.py`. |

## Execução

Os scripts `start.ps1` e `start.sh` carregam `substituto.yaml` automaticamente para nomes de projeto iniciados por `tq100-ensaio-`, `tq100-aud` ou `tq100-w003`. Assim a bancada escreve em `.operacao/<projeto>/Data/database.db`. Se chamar o Compose diretamente para iniciar o ensaio, inclua os dois arquivos `-f` indicados abaixo. O Compose principal sozinho monta `src/Data/`.

Criar um projeto Compose de bancada com `COMPOSE_PROJECT_NAME=tq100-w003`, `TQ_HTTP_PORT=19300`, `TQ_STREAMLIT_PORT=19301`, `TQ_SCADA_PORT=19302`, `TQ_PERIODO_SCADA=5` e `TQ_EXPORT_DIR=../../.operacao/w003`. A partir da raiz rodar `./src/Scripts/start.ps1 build` e `./src/Scripts/start.ps1 up`. Preservar a ordem das fases e encerrar outros navegadores que estejam adquirindo dados nessa bancada.

1. Rodar `node src/Tests/Integracao/cadencias.cjs` e aguardar a liberação das fontes. Os contadores ficam em `dist/verificacao/aceite/integracao/cadencias/resultado.json`. Defina `CHROMIUM_PATH` para usar um executável local.
2. Rodar `python -B src/Tests/Integracao/operador.py --modo integrado`. Se necessário, informar o executável por `--chromium`. Os endereços acima são os padrões do roteiro. As ações deixam ambas as IHMs operacionais.
3. Executar `python -B src/Tests/Integracao/dados.py isolamento` e `python -B src/Tests/Integracao/dados.py dados`. A segunda fase para o backend, verifica a integridade e uma medição diretamente no banco externo, recria o contêiner e confere a mesma linha pela API. Depois exercita o serviço alternativo.
4. Para alarme e recuperação, abrir dois terminais com as mesmas variáveis. No primeiro executar `python -B src/Tests/Integracao/cenarios.py CAMINHO_NOVO`. No segundo executar `python -B src/Tests/Integracao/operador.py --modo alarmes --controle CAMINHO_NOVO`. Os arquivos de sinal coordenam os estímulos com as capturas e permitem restaurar o ambiente normal.
5. Em uma cópia limpa, use um novo projeto e portas livres. Use `operador.py --modo restauro` para a instalação nova e `--modo substituto` após trocar o host do campo. Ambos verificam os 36 gráficos e comandos. Defina `TQ_TEST_API`, `TQ_TEST_STREAMLIT`, `TQ_TEST_SCADA`, `TQ_TEST_CHROMIUM` e `TQ_TEST_OUT` conforme a bancada. Para o teste Node configure também `CAD_BACKEND`, `CAD_STREAMLIT`, `CAD_SCADA` e `CHROMIUM_PATH`.

Os controles aceitam os prefixos `tq100-ensaio-`, `tq100-aud` e `tq100-w003`. Reserve esses nomes para ensaios. Para verificar a substituição após os testes de persistência, mantenha as mesmas variáveis de bancada e execute na raiz em PowerShell

```powershell
$arquivos = @("-f", "src/Docker/compose.yaml", "-f", "src/Tests/Integracao/substituto.yaml")
docker compose @arquivos stop campo
$env:TQ_HOST_EQUIPAMENTO = "alternativo"
docker compose @arquivos up -d --build --wait alternativo backend
python -B src/Tests/Integracao/operador.py --modo substituto
Remove-Item Env:TQ_HOST_EQUIPAMENTO
docker compose @arquivos up -d --wait campo backend
docker compose @arquivos stop alternativo
```

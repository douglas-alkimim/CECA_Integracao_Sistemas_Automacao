# Ensaios integrados do TQ-100

| Arquivo | Função |
|---|---|
| `arquitetura.py` | Audita componentes, dependências, loops, vínculos de interface e ciclo de vida das compositions. Usa Python com as dependências do backend, Node.js e JDK. |
| `cadencias.cjs` | Opera fontes reais de coleta em quatro configurações e compara acessos HTTP, passos de campo e linhas SQLite com as telas pausadas ou ativas. Requer Node.js, Playwright e Docker. |
| `operador.py` | Opera o Chromium nas duas IHMs nos modos `integrado`, `alarmes` e `restauro`. Exige Playwright para Python e Chromium. |
| `cenarios.py` | Coordena condições privadas de campo, interrupção e retorno dos serviços exclusivamente na bancada `tq100-w003`. |
| `dados.py` | Modos `isolamento` e `dados` para redes, volumes, equivalência das medições legadas, reinício do backend e troca de equipamento. Usa Python padrão e Docker. |
| `substituto.yaml` | Serviço transitório de teste Modbus, isolado na rede de campo. Sua fonte está em `Tests/Backend/equipamento.py`. |

## Execução

Criar um projeto Compose de bancada com `COMPOSE_PROJECT_NAME=tq100-w003`, `TQ_HTTP_PORT=19300`, `TQ_STREAMLIT_PORT=19301`, `TQ_SCADA_PORT=19302`, `TQ_PERIODO_SCADA=2` e `TQ_EXPORT_DIR=../.operacao/w003`. A partir da raiz rodar `./Infrastructure/operar.ps1 iniciar`. Preservar a ordem das fases e encerrar outros navegadores que estejam adquirindo dados nessa bancada.

1. Rodar `node Tests/Integracao/cadencias.cjs` e aguardar a liberação das fontes. A [evidência de cadências](../../docs/aceite/integracao/cadencias/README.md) informa a localização do navegador e como rastrear os contadores.
2. Rodar `python -B Tests/Integracao/operador.py --modo integrado`. Se necessário, informar o executável por `--chromium`. Os endereços acima são os padrões do roteiro. As ações deixam ambas as IHMs operacionais.
3. Executar `python -B Tests/Integracao/dados.py isolamento` e `python -B Tests/Integracao/dados.py dados`. A segunda fase reinicia a API e usa o serviço alternativo durante o teste.
4. Para alarme e recuperação, abrir dois terminais com as mesmas variáveis. No primeiro executar `python -B Tests/Integracao/cenarios.py CAMINHO_NOVO`. No segundo executar `python -B Tests/Integracao/operador.py --modo alarmes --controle CAMINHO_NOVO`. Os arquivos de sinal coordenam os estímulos com as capturas e permitem restaurar o ambiente normal.
5. Para o ensaio da entrega, iniciar o ZIP extraído em outro projeto Compose e outras portas. Informar as URLs em `TQ_TEST_API`, `TQ_TEST_STREAMLIT` e `TQ_TEST_SCADA` (esta última inclui `/ScadaBR`). Executar `python -B Tests/Integracao/operador.py --modo restauro --saida CAMINHO`. O relatório inclui capturas, matriz verificada, eventos e duração.

Os [resultados de integração](../../docs/aceite/integracao/README.md) identificam o ambiente efetivamente utilizado em cada fase.

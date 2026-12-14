# Inicialização e manutenção

- `start.ps1` coordena Docker Compose a partir do PowerShell.
- `start.sh` oferece os mesmos comandos por `sh src/Scripts/start.sh`.
- `exportar.py` verifica a configuração nativa, inicializa o projeto ausente, atualiza os parâmetros das vistas ou exporta os XIDs desta aplicação.

Sem argumentos, com `up` ou com `iniciar`, tanto o `start.ps1` quanto o `start.sh` aguardam os serviços e a configuração do ScadaBR antes de abrir o Streamlit e o ScadaBR no navegador padrão. As portas seguem `TQ_STREAMLIT_PORT` e `TQ_SCADA_PORT`. Para iniciar sem abrir o navegador, defina `$env:TQ_ABRIR_IHMS = "0"` no PowerShell ou `export TQ_ABRIR_IHMS=0` no shell.

Em projetos de teste com prefixo `tq100-ensaio-`, `tq100-aud` ou `tq100-w003`, os scripts incluem a configuração de [isolamento do banco](../Tests/Integracao/README.md) e deixam a abertura das telas para o ensaio. O projeto padrão mantém o histórico em `src/Data/database.db`.

Use `build`, `up`, `status` e `down` na raiz. `parar` interrompe os serviços. `export` salva o projeto atual. Após preservá-lo, use `import` para atualizar a configuração.

Na partida de uma instalação existente, se apenas `api` ou `periodo` do painel estiverem desatualizados, o script salva as vistas afetadas em `.operacao/exportacoes/vistas-antes-*.json`, atualiza só essas vistas e confere o resultado no ScadaBR. O caminho acompanha `TQ_EXPORT_DIR`. Se o conteúdo das vistas ou a configuração verificada das fontes divergir, a partida para antes da abertura das telas. Exporte e compare com o [projeto](../Apps/IhmScadaBR/Config/projeto.json) antes de decidir se deve reimportar.

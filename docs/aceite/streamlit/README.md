# Aceite individual da IHM Streamlit · I004

Em 07/12/2026, a aplicação foi exercitada no Windows com Python 3.12.14, Streamlit 1.51.0, Playwright 1.56.0 e Chromium 153.0.8010.12, em janela de 1440 × 1000. A API substituta serviu exclusivamente em `127.0.0.1:19101`, a estação em `127.0.0.1:19102` e a suíte unitária em 19103. O relógio das fixtures foi deslocado para o horário do ensaio. As grandezas, os tags e os estados vieram dos vetores das telas.

| Evidência | O que conferir |
|---|---|
| `testes.txt` | Seis testes aprovados. Incluem as seis intenções de comando, falha de transporte, recusa, ACK, contenção em composição isolamento de imports e limite de uma única chamada em voo durante atraso e pausa. |
| `navegador.json` | Resultado automatizado por tarefa, horário real de início e fim, matriz `ST-A1…A9` e `ST-H1…H9`, registro cronológico das requisições com UUID e origem. |
| `normal.png` e `indicadores.png` | Vista da estação e nove indicadores comparados à medição 703, em MANUAL. |
| `tendencias.png` | As nove séries comparadas às três medições e seus 27 valores. As quatro grandezas contínuas usam linhas, a referência e os quatro estados usam degraus. A grade de três colunas mantém os rótulos dos eixos acima de 11 px efetivos no Chromium. |
| `alarme.png` | LT-101 a 95 %, bloqueio de nível e prioridade com símbolo e texto. |
| `falha.png` e `recuperacao.png` | A sessão mantém o último valor com idade visível, bloqueia comandos e recupera o estado após nova aquisição válida. |
| `historico-indisponivel.png` | Falha isolada das tendências. A mesma sessão distinguiu histórico vazio e recuperação. |
| `recusa.png` e `pulso-incerto.png` | Recusa operacional e rearme com resposta perdida. No registro HTTP há um POST de rearme e uma consulta passiva à mesma chave. |
| `streamlit.log` | Inicialização do servidor Streamlit usado na rodada de navegador. |

Durante a pausa, a primeira sessão consultou o histórico e navegou sem acrescentar aquisição. Após reconhecer o alarme, a segunda sessão ainda o viu como pendente e coletou na sua cadência. Foram testados o bloqueio em AUTO, o rearme inseguro, o vencimento de dado e a recuperação. O retorno **Pendente** também foi observado durante uma resposta deliberadamente lenta.

Na revalidação de W003, um atraso de 2,4 s na resposta da aquisição com período de 1 s manteve visíveis o motivo do bloqueio e o botão desabilitado em cinco verificações consecutivas. A tela continuou a distinguir histórico indisponível, consulta vazia e recuperação.

A primeira imagem Linux de W002 foi construída com `docker build --tag tq100-streamlit:i004 Apps/IhmStreamlit`. O `pip check` da imagem encontrou as dependências consistentes. Um contêiner com `--network none` importou o Streamlit e construiu o caso público OperarSupervisao com Python 3.12.16 e Streamlit 1.51.0. A imagem anterior ao reparo de concorrência, verificada em W002, tem configuração SHA-256 `af71160681e41cb6e244e6d2862320789a388a751cf2f69a71529695d4754ed7`. Para repetir o navegador e a suíte a partir da raiz de Douglas, siga o [roteiro e seus seletores](../../../Tests/IhmStreamlit/README.md).


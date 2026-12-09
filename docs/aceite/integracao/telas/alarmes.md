# Operação das IHMs · alarmes

Rodada de 2026-12-07T12:05:12.731-03:00 a 2026-12-07T12:06:42.813-03:00, com duração de 90.08 s. Resultado registrado como **aprovado**.

O Chromium 153.0.8010.12 operou as duas IHMs em 1440 × 1080. Os IDs, valores e instantes usados para conferir cada representação estão no [registro da rodada](alarmes.json).

| Tag | Streamlit · atual | Streamlit · histórico | ScadaBR · atual | ScadaBR · histórico |
|---|---|---|---|---|
| LT-101 | [51,24 % · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [51,46 % · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| FT-101 | [9,46 m³/h · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [9,17 m³/h · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| FT-102 | [9,99 m³/h · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [9,3 m³/h · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| PT-101 | [2,84 bar · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [2,9 bar · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| LIC-101.SP | [60 % · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [60 % · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| P-101 | [Ligada · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [1 · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| P-102 | [Desligada · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [0 · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| XV-102 | [Aberta · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [1 · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |
| HS-100 | [Automático · ID 558](alarmes-st-atuais.png) | [120 pontos · IDs 435–554](alarmes-st-tendencias.png) | [1 · ID 557](alarmes-sc-atuais.png) | [120 pontos · IDs 435–554](alarmes-sc-tendencias.png) |

| Origem | Alvo | Solicitado | Confirmado | Resultado | Evento |
|---|---|---:|---:|---|---:|
| streamlit | modo_automatico | 0.0 | 0.0 | confirmado | 35 |
| scadabr | bomba_1 | 0.0 | — | recusado | 37 |
| scadabr | rearme | 1.0 | 0.0 | confirmado | 38 |

## Tarefas observadas

- Sessões abertas com as duas supervisões exibindo qualidade Boa.
- Retorno confirmado na tela e na auditoria por UUID.
- Pedido nativo recusado após o outro operador selecionar AUTO. [Captura 1](alarmes-recusa-scada.png)
- Ocorrências ativas e reconhecimento. [Captura 1](alarmes-01-alto-st.png) [Captura 2](alarmes-01-alto-sc.png)
- Ocorrências ativas e reconhecimento. [Captura 1](alarmes-02-baixo-st.png) [Captura 2](alarmes-02-baixo-sc.png)
- Ocorrências ativas e reconhecimento. [Captura 1](alarmes-03-pressao-st.png) [Captura 2](alarmes-03-pressao-sc.png)
- Retorno confirmado na tela e na auditoria por UUID.
- Rearme de pressão em condição segura confirmado pelo campo. [Captura 1](alarmes-rearme-seguro.png)
- Perda da aquisição, última leitura identificada e bloqueio de comandos. [Captura 1](alarmes-falha-st.png) [Captura 2](alarmes-falha-sc.png)
- Nove tendências comparadas e retorno à supervisão.
- Nove tendências comparadas e retorno à supervisão.
- Com o campo interrompido, as séries históricas continuam disponíveis nas duas IHMs.
- Com a API interrompida, as duas IHMs distinguem histórico indisponível e mantêm a identificação da última leitura. [Captura 1](alarmes-api-indisponivel-st.png) [Captura 2](alarmes-api-indisponivel-sc.png)
- Duas leituras de qualidade boa recuperadas. [Captura 1](alarmes-retorno-st.png) [Captura 2](alarmes-retorno-sc.png)
- Comparação de nove indicadores atuais.
- Comparação de nove indicadores atuais.

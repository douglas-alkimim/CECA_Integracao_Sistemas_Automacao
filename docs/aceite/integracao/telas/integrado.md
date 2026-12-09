# Operação das IHMs · integrado

Rodada de 2026-12-07T12:04:26.947-03:00 a 2026-12-07T12:05:10.751-03:00, com duração de 43.80 s. Resultado registrado como **aprovado**.

O Chromium 153.0.8010.12 operou as duas IHMs em 1440 × 1080. Os IDs, valores e instantes usados para conferir cada representação estão no [registro da rodada](integrado.json).

| Tag | Streamlit · atual | Streamlit · histórico | ScadaBR · atual | ScadaBR · histórico |
|---|---|---|---|---|
| LT-101 | [52,75 % · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [57,66 % · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| FT-101 | [0 m³/h · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [9,12 m³/h · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| FT-102 | [4,3 m³/h · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [4,81 m³/h · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| PT-101 | [0,09 bar · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [3,01 bar · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| LIC-101.SP | [60 % · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [60 % · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| P-101 | [Desligada · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [1 · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| P-102 | [Desligada · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [0 · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| XV-102 | [Aberta · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [1 · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |
| HS-100 | [Automático · ID 482](integrado-st-atuais.png) | [120 pontos · IDs 363–482](integrado-st-tendencias.png) | [1 · ID 486](integrado-sc-atuais.png) | [120 pontos · IDs 367–486](integrado-sc-tendencias.png) |

| Origem | Alvo | Solicitado | Confirmado | Resultado | Evento |
|---|---|---:|---:|---|---:|
| streamlit | modo_automatico | 0.0 | 0.0 | confirmado | 27 |
| scadabr | setpoint_nivel | 62.5 | 62.5 | confirmado | 28 |
| streamlit | bomba_1 | 0.0 | 0.0 | confirmado | 29 |
| scadabr | valvula_saida | 1.0 | 1.0 | confirmado | 30 |
| scadabr | modo_automatico | 1.0 | 1.0 | confirmado | 31 |
| streamlit | bomba_1 | 0.0 | — | recusado | 32 |
| scadabr | setpoint_nivel | 60.0 | 60.0 | confirmado | 33 |
| streamlit | modo_automatico | 1.0 | 1.0 | confirmado | 34 |

## Tarefas observadas

- Sessões abertas com as duas supervisões exibindo qualidade Boa.
- Comparação de nove indicadores atuais.
- Nove tendências comparadas e retorno à supervisão.
- Comparação de nove indicadores atuais.
- Nove tendências comparadas e retorno à supervisão.
- Retorno confirmado na tela e na auditoria por UUID.
- Retorno confirmado na tela e na auditoria por UUID.
- Retorno confirmado na tela e na auditoria por UUID.
- Retorno confirmado na tela e na auditoria por UUID.
- Ambas as coletas pausadas, sem nova amostra em seis segundos.
- Retorno confirmado na tela e na auditoria por UUID.
- Atuação recusada após outra IHM selecionar AUTO. [Captura 1](integrado-recusa-auto.png)
- Retorno confirmado na tela e na auditoria por UUID.
- Retorno confirmado na tela e na auditoria por UUID.
- AUTO bloqueia atuação manual de bomba nas duas vistas.

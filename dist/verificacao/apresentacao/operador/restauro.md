# Operação das IHMs · restauro

Rodada de 2026-12-07T12:21:02.910-03:00 a 2026-12-07T12:29:15.863-03:00, com duração de 492.95 s. Resultado registrado como **aprovado**.

O Chromium 153.0.8010.12 operou as duas IHMs em 1440 × 1080. Os IDs, valores e instantes usados para conferir cada representação estão no [registro da rodada](restauro.json).

| Tag | Streamlit · atual | Streamlit · histórico | ScadaBR · atual | ScadaBR · histórico |
|---|---|---|---|---|
| LT-101 | [54,54 % · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [52,75 % · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| FT-101 | [0 m³/h · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [0 m³/h · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| FT-102 | [3,46 m³/h · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [4,3 m³/h · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| PT-101 | [0,22 bar · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [0,09 bar · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| LIC-101.SP | [60 % · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [60 % · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| P-101 | [Desligada · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [0 · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| P-102 | [Desligada · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [0 · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| XV-102 | [Aberta · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [1 · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |
| HS-100 | [Automático · ID 96](restauro-st-atuais.png) | [96 pontos · IDs 1–96](restauro-st-tendencias.png) | [1 · ID 97](restauro-sc-atuais.png) | [98 pontos · IDs 1–98](restauro-sc-tendencias.png) |

| Origem | Alvo | Solicitado | Confirmado | Resultado | Evento |
|---|---|---:|---:|---|---:|
| streamlit | modo_automatico | 0.0 | 0.0 | confirmado | 1 |
| scadabr | setpoint_nivel | 62.5 | 62.5 | confirmado | 2 |
| scadabr | setpoint_nivel | 60.0 | 60.0 | confirmado | 3 |
| streamlit | modo_automatico | 1.0 | 1.0 | confirmado | 4 |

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

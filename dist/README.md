# Distribuição para avaliação

| Caminho | Uso |
|---|---|
| `Integracao_Douglas.zip` | Pasta única a entregar. Extraia e abra o README interno. |
| `Integracao_Douglas.zip.sha256` | SHA-256 do arquivo completo. Compare com `Get-FileHash Integracao_Douglas.zip` no PowerShell. |
| `MANIFESTO.sha256` | Um SHA-256 por integrante do ZIP, com seu caminho relativo. |
| [verificacao](verificacao/README.md) | Recibo da extração, da operação pelas duas IHMs, da persistência e da apresentação cronometrada. |

A partir da raiz dos fontes, `python Infrastructure/empacotar.py` regenera o material e `python Infrastructure/empacotar.py --verificar` confere CRC, raiz, lista ordenada e hashes. A pasta de verificação guarda os resultados obtidos **depois** de gerar o ZIP avaliado.

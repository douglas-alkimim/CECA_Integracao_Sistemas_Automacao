# Vetores de referência do TQ-100

| Entrada | Uso |
|---|---|
| `campo.json` | Pedido e resposta Modbus TCP literais, registradores esperados, subleituras passivas e exceções delimitadas. |
| `rest.json` | Medição industrial correspondente à mesma fotografia, corpos de comando e classes de resultado do operador. |
| `formularios.json` | Operações do ponto virtual de comando, entradas inválidas e ensaio de repetição após perda de resposta. |
| `degrau.json` | Comparação numérica do balanço de volume em regime determinístico, com sinais e saturação. |
| `verificar.py` | Checagens independentes da codificação, dos exemplos e da coerência entre contratos. |
| `Legado/` | Banco v0, oráculos por linha, evento sintético e receita de migração e reversão. |
| `Telas/` | Amostras de processo, condições de alarme, 36 representações e 11 tarefas observáveis. |

Usar uma cópia dos vetores quando o teste exigir escrita. Um substituto de campo pode responder com a ADU de `campo.json`, ecoando o identificador de transação recebido. Um substituto HTTP pode servir a amostra, o catálogo e a sequência de `Telas/` sem carregar o código do equipamento. Os ensaios reais e o inventário da base original ficam em `docs/aceite/contratos/`.

# Aceite individual I003

A suíte `Tests/Backend/verificar.py` cria um diretório que contém apenas `Apps/Backend`, inicia o backend pela sua entrada normal e usa HTTP e Modbus TCP em portas efêmeras. O arquivo `resultado.json` registra as versões, o ambiente, as verificações e o resultado da execução. O ensaio de bloqueio do singleton cria 128 acessos concorrentes, e o teste de transação injeta uma falha durante a criação do esquema.

| Exercício | Evidência exigida pelo teste |
|---|---|
| Criação e verificação do esquema | Base vazia recebe o esquema v2; a segunda execução é idempotente; uma falha injetada desfaz as tabelas; uma base v0 é recusada sem conversão. |
| Quatro aquisições concorrentes | IDs 1–4, níveis 50,5, 51,0, 51,5 e 52,0 em ordem, quatro leituras FC04 completas. Histórico idêntico depois de reiniciar. |
| Verificação passiva | Prontidão, catálogo, eventos, última e histórico conservam o contador de aquisições. Reconciliação de UUID incerto faz apenas uma consulta FC04 curta. |
| Escrita e confirmação | Modo em manual, bomba ligada e SP 62,5 confirmados em campo. Modo AUTO recusa atuação. Mesmo UUID preserva status e origem da tentativa. UUID reutilizado com outro conteúdo recebe 409. |
| Perda do eco de rearme | Quatro pedidos com o mesmo UUID provocam um único pulso. O banco e o status 202 sobrevivem ao reinício. Ação voluntária posterior provoca o segundo pulso. |
| Publicador do ScadaBR | Apenas sentinela produz 204. Um lote malformado recebe 422 antes da primeira escrita. Dois resultados independentes voltam em ordem em 207. |
| Falhas | Medição de campo inválida e falha de persistência produzem 503 sem amostra parcial. Falha ao reservar a intenção impede escrita. Falha após escrita produz 202 e conserva a reserva durável. Falta de acesso ao equipamento e perda de confirmação têm resultados distintos. |

Executar na raiz com `python -B Tests/Backend/verificar.py`, usando o ambiente isolado do backend. A suíte cria todas as bases em diretórios temporários e não usa fixtures antigas. A prova de integração com os outros três aplicativos pertence à bancada conjunta da onda W003.

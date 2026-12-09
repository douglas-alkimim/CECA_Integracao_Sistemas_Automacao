# Aceite individual I003

A suíte `Tests/Backend/verificar.py` cria um diretório que contém apenas `Apps/Backend`, inicia o backend pela sua entrada normal e usa HTTP e Modbus TCP em portas efêmeras. O arquivo `resultado.json` registra as versões, o ambiente, as verificações e o resultado da execução. O ensaio de bloqueio do singleton cria 128 acessos concorrentes, e o teste de transação injeta uma exceção durante a inserção da 12ª linha do legado.

| Exercício | Evidência exigida pelo teste |
|---|---|
| Migração integral | Reversão para versão 0 após falha, 25 IDs e valores preservados, hora interna restrita às tabelas privadas, evento antigo convertido, sequência preservada e reinicialização idempotente. |
| Quatro aquisições concorrentes | IDs 26–29, níveis 50,5, 51,0, 51,5 e 52,0 em ordem, quatro leituras FC04 completas. Histórico idêntico depois de reiniciar. |
| Verificação passiva | Prontidão, catálogo, eventos, última e histórico conservam o contador de aquisições. Reconciliação de UUID incerto faz apenas uma consulta FC04 curta. |
| Escrita e confirmação | Modo em manual, bomba ligada e SP 62,5 confirmados em campo. Modo AUTO recusa atuação. Mesmo UUID preserva status e origem da tentativa. UUID reutilizado com outro conteúdo recebe 409. |
| Perda do eco de rearme | Quatro pedidos com o mesmo UUID provocam um único pulso. O banco e o status 202 sobrevivem ao reinício. Ação voluntária posterior provoca o segundo pulso. |
| Publicador do ScadaBR | Apenas sentinela produz 204. Um lote malformado recebe 422 antes da primeira escrita. Dois resultados independentes voltam em ordem em 207. |
| Falhas | Medição de campo inválida e falha de persistência produzem 503 sem amostra parcial. Falha ao reservar a intenção impede escrita. Falha após escrita produz 202 e conserva a reserva durável. Falta de acesso ao equipamento e perda de confirmação têm resultados distintos. |

Executar na raiz com `python -B Tests/Backend/verificar.py`, usando o ambiente isolado do backend. As expectativas do banco podem ser auditadas com o verificador em `Tests/Contratos/Legado/`. A prova de integração com os outros três aplicativos pertence à bancada conjunta da onda W003.

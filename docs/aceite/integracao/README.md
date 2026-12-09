# Bancada integrada do TQ-100 · I006

Em 7 de dezembro de 2026, o projeto Docker Compose `tq100-w003` reuniu os quatro aplicativos em redes de campo e de interfaces. A máquina Windows publicou a API em 19300, Streamlit em 19301 e ScadaBR em 19302, somente no loopback. As verificações usaram volumes de bancada e uma cópia do SQLite.

| Evidência | Medição |
|---|---|
| [Cadências](cadencias/README.md) · [registro por fase](cadencias/resultado.json) | Na imagem final da IHM, 20 pedidos HTTP reais chegaram ao campo e produziram 20 linhas correspondentes, IDs 441 a 460. Ao pausar ambas, oito rodadas passivas deixaram estáveis as contagens. |
| [Operação e 36 gráficos](telas/integrado.md) | Chromium percorreu as duas IHMs, com 9 indicadores e 9 tendências por tecnologia. Os valores e horários foram confrontados com o histórico REST. Há comandos confirmados nas duas origens e a mudança concorrente para AUTO foi recusada na tentativa manual do Streamlit. |
| [Ensaios de alarme e falha](telas/alarmes.md) | Tarefas de operador, reconhecimentos, rearme, comandos recusados, perda e retorno de comunicação. Relatório com estados, horários, capturas e resultado efetivo de cada rodada. |
| [Migração, substituição e reinício](dados-e-reinicio.json) | As 25 linhas antigas mantiveram os dados de engenharia, datas e horas. A amostra 195 continuou idêntica após reiniciar a API. Sem modificar código do backend, o dispositivo alternativo forneceu a amostra 201 e confirmou SP de 66,4%. A amostra 210 voltou a usar o equipamento do projeto. |
| [Redes e volumes](isolamento.json) | As duas IHMs ficaram somente na rede de interfaces. A tentativa TCP direta ao IP do campo não estabeleceu conexão a partir de nenhuma delas. A mesma tentativa no backend funcionou. O volume de histórico só aparece no backend e sua semente está montada para leitura. |
| [Revisão Vulcan](vulcan.md) | Checklist de 46 itens e oito testes estruturais e de ciclo de vida. Inclui as extensões Java e JavaScript, duas sessões com I/O assíncrono, contraprovas e limites da avaliação. |
| [Exportação nativa de referência](exportacao-referencia.json) | Após reconstruir pelas cinco entradas Windows, os quatro serviços ficaram saudáveis. O inicializador reconheceu as vistas preservadas. A consulta administrativa exportou duas vistas, duas fontes ativas, 13 pontos, cinco detectores nativos, um publicador e uma lista. SHA-256 `2946521771251aa7572ddf17ecad65db1655fa5c4bea5edc63119991a161c057`. |

O [roteiro de reprodução](../../../Tests/Integracao/README.md) descreve dependências e comandos. As evidências medem a aderência às tarefas ISA-101 adotadas pela estação acadêmica. O comportamento interno de um ScadaBR de terceiros e a operação industrial de uma planta física ficam fora da qualificação desta bancada.

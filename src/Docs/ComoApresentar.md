# Apresentação individual em 20 minutos

Antes da aula, execute `build` e `up` da [raiz](../../README.md), aguarde o importador e confira as duas telas e `/saude`. Abra também [a entidade](../Apps/ServidorModbus/Domains/LevelPlant/Entities/Entity_Tank.py), [a memória](../Apps/ServidorModbus/Domains/LevelPlant/Tools/Implementations/Tool_AtomicImage.py) e o [mapa](../Apps/ServidorModbus/Contracts/Modbus/map.v2.json). Use uma bancada de demonstração.

| Relógio | O que mostrar |
|---|---|
| 00–02 | Apresente o tanque, as duas bombas e o consumo. Mostre LT-101 e a referência. |
| 02–04 | Mostre os [quatro inicializadores](../Apps/README.md). Siga `main.py` do backend até `medicoes.py` e identifique quem usa REST, Modbus e SQL. |
| 04–06 | Mostre os nove tags e os dois bits de proteção. Explique que 600 representa 60,0% no equipamento. |
| 06–09 | Abra `calcular_proximo_nivel`. Faça a [conta do degrau](EntendaOProjeto.md#faça-a-conta). Mostre onde o acesso à memória recupera os períodos completos. |
| 09–11 | Use SP de 60% para explicar a banda 52–64%, a reserva, a válvula e as duas proteções. |
| 11–14 | No Streamlit, selecione Manual. Após a confirmação e atualização, ligue P-101. Confira a vazão, desligue a bomba e retorne a Automático. |
| 14–17 | No ScadaBR compare os estados. Se o nível estiver perto de 60%, aplique 30% para gerar desvio maior que 20 pontos. Reconheça, mostre a condição ativa e reponha 60%. Confira as tendências. |
| 17–18 | Mostre as linhas com data e hora. Explique a diferença entre o histórico comum e os eventos nativos. |
| 18–20 | Reserve para dúvidas ou recuperação. Encerre em Automático, referência de 60% e aquisição ativa. |

Para mostrar a proteção de nível, em uma bancada isolada coloque em Manual, feche a válvula e ligue a principal. Observe o alarme a 90% e o desligamento a 95%. Reabra a válvula, confira a liberação abaixo de 85% e retorne a Automático. Use essa demonstração no lugar da de desvio se houver tempo. Um reconhecimento nunca rearma o equipamento.

Mostre o arquivo `src/Data/database.db` na pasta do projeto. Para consultar as três últimas linhas pelo backend, use na raiz

```powershell
docker compose -f src/Docker/compose.yaml exec -T backend python -c "import sqlite3; db=sqlite3.connect('file:/Data/database.db?mode=ro',uri=True); print(db.execute('SELECT id,data,hora,nivel FROM medicoes ORDER BY id DESC LIMIT 3').fetchall())"
```

Se uma tela perder a comunicação, leia qualidade e idade, confira o estado dos serviços e espere a recuperação antes de operar. Se um pedido estiver incerto, consulte seu andamento. Para explicar a substituição por uma planta real, mostre que somente o destino e os parâmetros de conexão mudam para outro equipamento compatível.

# TQ-100 · Supervisão de uma planta de nível

Trabalho individual de Douglas para 09/12/2026. Duas estações de operação acompanham o nível de um tanque de 20 m³, as vazões, a pressão, a referência e os estados de duas bombas, da válvula e do seletor de modo. Ambas adquirem pelo FastAPI e permitem controlar o mesmo equipamento. O [enunciado](src/Docs/trabalho.pdf) apresenta o trabalho. Para a demonstração de até 20 minutos, siga o [roteiro da apresentação](src/Docs/Operacao.md).

## Iniciar a instalação extraída

Requisitos da instalação de referência: Docker Desktop com o motor de contêineres **Linux** em execução, Docker Compose v2 e PowerShell. A primeira construção requer acesso às imagens e dependências. A aplicação instalada usa apenas serviços locais. Extraia o ZIP por inteiro e abra o PowerShell na pasta que contém este README.

```powershell
docker info
docker compose version
.\src\Scripts\start.ps1 build
.\src\Scripts\start.ps1 up
.\src\Scripts\start.ps1 status
```

A primeira inicialização importa `src/Apps/IhmScadaBR/Config/projeto.json` no ScadaBR. Aguarde a conclusão do importador antes de abrir o supervisório.

| Aplicação | Acesso na própria máquina |
|---|---|
| Streamlit | [Estação web](http://127.0.0.1:8501) |
| ScadaBR 1.2 | [Supervisório](http://127.0.0.1:8080/ScadaBR/). Uma base nova da bancada usa usuário `admin` e senha `admin`. |
| Backend | [Prontidão passiva](http://127.0.0.1:8000/saude) e [contrato HTTP interativo](http://127.0.0.1:8000/docs) |

Para parar e manter os dados, execute `.\src\Scripts\start.ps1 down`. Para voltar, execute `up`. Em caso de conflito de portas, configure `TQ_HTTP_PORT`, `TQ_STREAMLIT_PORT` e `TQ_SCADA_PORT` antes da inicialização. O mapa de redes e volumes está no [guia de Docker](src/Docker/README.md).

## Operar o tanque

Em **Supervisão**, localize LT-101 e compare o nível com a referência LIC-101.SP. Confira o modo, a última amostra, a idade e a qualidade. Cada IHM define sua própria cadência. Cada aquisição gera uma fotografia inteira e uma linha de histórico. Em **Tendências**, os nove tags têm uma representação histórica correspondente aos nove indicadores atuais de cada estação.

Para comandar uma bomba, selecione **Manual**, aguarde a confirmação e então solicite a partida. Confira a indicação efetiva e o resultado exibido pela IHM. Em **Automático**, as seis regras governam o processo. Proteções têm prioridade nos dois modos. Quando houver perda de confirmação, consulte o andamento do pedido; a leitura passiva permite conferir a situação sem reenviar um pulso. O reconhecimento remove o alarme da lista e o mantém suprimido até normalizar; o rearme é um comando separado de campo. [Filosofia de operação](src/Docs/Operacao.md)

## Caminho dos dados

```text
Streamlit ─┐
           ├── HTTP REST ── FastAPI ── Modbus TCP ── TQ-100
ScadaBR ───┘                   └── sqlite3 ───── SQLite
```

As IHMs e o campo ocupam redes distintas. O backend é o único serviço ligado às duas. A imagem Modbus pertence ao equipamento e a dinâmica hidráulica de tempo discreto evolui em laço próprio, sem depender da leitura FC04(0,10). O ScadaBR usa fonte e publicador HTTP. SQLite guarda medições e intenções; o Derby privado do ScadaBR guarda a configuração e seus dados nativos. [Arquitetura, contratos e seis regras](src/Docs/Arquitetura.md)

## Preservar e restaurar

- O backend cria o SQLite no volume gravável na primeira execução. Bases antigas são recusadas: um arquivo incompatível deve ser apagado e recriado.
- Para guardar alterações manuais do supervisório, execute `.\src\Scripts\start.ps1 export`. A saída padrão é `.operacao/exportacoes/scadabr.json`. Antes de alterar um volume usado, preserve a exportação nativa e uma cópia consistente do Derby.
- Para restaurar em uma bancada separada, use outra pasta extraída, outro `COMPOSE_PROJECT_NAME` e portas disponíveis. `up` lê `src/Apps/IhmScadaBR/Config/projeto.json` quando presente. Para uma nova importação explícita no volume selecionado, use `.\src\Scripts\start.ps1 import`. O código do supervisor inclui o fundo e as extensões da mesma revisão. [Guia de Docker](src/Docker/README.md)

## Conferir o trabalho

A partir da raiz extraída, `python -B src/Tests/Entrega/editorial.py` verifica a documentação e o inventário. Os demais ensaios têm dependências e bancadas próprias, descritas no [índice de testes](src/Tests/README.md). Os resultados de aquisição, comandos, persistência, isolamento, comportamento visual e documentação estão em [Aceite](src/Docs/Aceite.md).

O ZIP é opcional. Para gerá-lo e conferir os hashes, execute `python src/Scripts/package.py`.

## Inventário da raiz

| Entrada | Finalidade |
|---|---|
| `src/` | Código, documentação, testes, scripts e Docker autorais. |
| `.gitignore` | Exclusões de estado local, saídas e caches. |
| `AGENTS.md` e `CLAUDE.md` | Orientações de manutenção e apontamento para o guia canônico. |

No ambiente de desenvolvimento, `.opencode/` e `.wop/` guardam ferramentas e planejamento local, `.venv/` os ambientes Python, `.operacao/` as saídas da bancada e `dist/` o ZIP, as somas e o recebimento da restauração. Esses diretórios ficam fora do ZIP distribuído.

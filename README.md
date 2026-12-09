# TQ-100 · Supervisão de uma planta de nível

Trabalho individual de Douglas para 09/12/2026. Duas estações de operação acompanham o nível de um tanque de 20 m³, as vazões, a pressão, a referência e os estados de duas bombas, da válvula e do seletor de modo. Ambas adquirem pelo FastAPI e permitem controlar o mesmo equipamento. O [guia ilustrado](Guia_Planta_de_Nivel.pdf) apresenta as telas e a operação. Para a demonstração de até 20 minutos, siga o [roteiro da apresentação](docs/apresentacao.md).

## Iniciar a instalação extraída

Requisitos da instalação de referência: Docker Desktop com o motor de contêineres **Linux** em execução, Docker Compose v2 e PowerShell. A primeira construção requer acesso às imagens e dependências. A aplicação instalada usa apenas serviços locais. Extraia o ZIP por inteiro e abra o PowerShell na pasta que contém este README.

```powershell
docker info
docker compose version
.\Infrastructure\operar.ps1 instalar
.\Infrastructure\operar.ps1 iniciar
.\Infrastructure\operar.ps1 estado
```

No Windows também é possível abrir os cinco arquivos `.bat` numerados na ordem indicada abaixo. A primeira inicialização carrega a exportação nativa de `Entrega/scadabr.json` no ScadaBR. Aguarde a conclusão do importador antes de abrir o supervisório.

| Aplicação | Acesso na própria máquina |
|---|---|
| Streamlit | [Estação web](http://127.0.0.1:8501) |
| ScadaBR 1.2 | [Supervisório](http://127.0.0.1:8080/ScadaBR/). Uma base nova da bancada usa usuário `admin` e senha `admin`. |
| Backend | [Prontidão passiva](http://127.0.0.1:8000/saude) e [contrato HTTP interativo](http://127.0.0.1:8000/docs) |

Para parar e manter os dados, execute `.\Infrastructure\operar.ps1 parar`. Para voltar, execute `iniciar`. Em caso de conflito de portas, configure `TQ_HTTP_PORT`, `TQ_STREAMLIT_PORT` e `TQ_SCADA_PORT` antes da inicialização. O mapa de redes e volumes está no [guia de infraestrutura](Infrastructure/README.md).

## Operar o tanque

Em **Supervisão**, localize LT-101 e compare o nível com a referência LIC-101.SP. Confira o modo, a última amostra, a idade e a qualidade. Cada IHM define sua própria cadência. Cada aquisição gera uma fotografia inteira e uma linha de histórico. Em **Tendências**, os nove tags têm uma representação histórica correspondente aos nove indicadores atuais de cada estação.

Para comandar uma bomba, selecione **Manual**, aguarde a confirmação e então solicite a partida. Confira a indicação efetiva e o resultado correspondente ao UUID da intenção. Em **Automático**, as seis regras governam o processo. Proteções têm prioridade nos dois modos. Quando houver perda de confirmação, consulte a intenção registrada; a leitura passiva permite conferir a situação sem reenviar um pulso. O reconhecimento de um alarme pertence à IHM, e o rearme é um comando separado de campo. [Filosofia de operação](docs/filosofia-ihm.md)

## Caminho dos dados

```text
Streamlit ─┐
           ├── HTTP REST ── FastAPI ── Modbus TCP ── TQ-100
ScadaBR ───┘                   └── SQLAlchemy ── SQLite
```

As IHMs e o campo ocupam redes distintas. O backend é o único serviço ligado às duas. A imagem Modbus pertence ao equipamento e a dinâmica hidráulica de tempo discreto evolui sob a leitura completa FC04(0,10). O ScadaBR usa fonte e publicador HTTP. SQLite guarda medições e intenções; o Derby privado do ScadaBR guarda a configuração e seus dados nativos. [Arquitetura, contratos e seis regras](docs/arquitetura.md)

## Preservar e restaurar

- O backend copia a origem v0 de `api/planta_nivel.db` para seu volume gravável na primeira execução. Conserva IDs, dados e valores das 25 medições. Para conferir migração, cópia de segurança e reversão, consulte os [ensaios do legado](Tests/Contratos/Legado/README.md).
- Para guardar alterações manuais do supervisório, execute `.\Infrastructure\operar.ps1 exportar`. A saída padrão é `.operacao/exportacoes/scadabr.json`. Antes de alterar um volume usado, preserve a exportação nativa e uma cópia consistente do Derby.
- Para restaurar em uma bancada separada, use outra pasta extraída, outro `COMPOSE_PROJECT_NAME` e portas disponíveis. `iniciar` lê `Entrega/scadabr.json` quando presente. Para uma nova importação explícita no volume selecionado, use `.\Infrastructure\operar.ps1 importar`. O código do supervisor inclui o fundo e as extensões da mesma revisão. [Exportação nativa e recursos](Entrega/README.md)

## Conferir o trabalho

A partir da raiz extraída, `python -B Tests/Entrega/editorial.py` verifica a documentação e o inventário. Os demais ensaios têm dependências e bancadas próprias, descritas no [índice de testes](Tests/README.md). Os resultados de aquisição, comandos, persistência, isolamento, comportamento visual e documentação estão no [índice de aceite](docs/aceite/README.md).

## Inventário da raiz

| Entrada | Finalidade |
|---|---|
| `Apps/` | Quatro aplicações com contratos e dependências próprias. |
| `Infrastructure/` | Construção, rede, volumes, inicialização, exportação e empacotamento. |
| `api/` | Base original de referência para a migração. |
| `Tests/` | Verificadores de contratos, aplicações, integração e entrega. |
| `docs/` | Arquitetura, filosofia das telas, apresentação e evidências. |
| `Entrega/` | Projeto exportado da instância real do ScadaBR. |
| `0_instalar_bibliotecas.bat` | Constrói as imagens e instala nelas as dependências. |
| `1_servidor_modbus.bat` | Inicia o equipamento de campo. |
| `2_api_fastapi.bat` | Inicia a supervisão e a persistência. |
| `3_ihm_streamlit.bat` | Inicia a estação Streamlit. |
| `4_scadabr.bat` | Inicia e configura a estação ScadaBR. |
| `trabalho.pdf` | Enunciado original do trabalho. |
| `Guia_Planta_de_Nivel.pdf` | Guia ilustrado vigente da instalação e operação. |
| `AGENTS.md` e `CLAUDE.md` | Orientações de manutenção e apontamento para o guia canônico. |

No ambiente de desenvolvimento, `.wop/` guarda o plano, `.venv/` os ambientes Python, `.operacao/` as saídas da bancada e `dist/` o ZIP, as somas e o recebimento da restauração. Esses diretórios ficam fora do ZIP distribuído.

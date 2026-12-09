# IHM ScadaBR do TQ-100

O ScadaBR 1.2 adquire uma fotografia do tanque por HTTP Retriever, no período escolhido na fonte **TQ-100 · Aquisição**. As duas vistas apresentam indicadores, tendências, alarmes e operações no mesmo supervisório. O ponto virtual `DP_INTENCAO_TQ100` envia ao HTTP Sender uma intenção com UUID novo por clique. O resultado consultado inclui o UUID e o valor confirmado no campo.

## Inicialização e atualização

O Dockerfile fornece os targets `supervisor` (Tomcat, porta 8080, banco Derby em `/root/db`) e `importador` (Python com biblioteca padrão). O contexto de build é esta pasta. A composição completa do repositório inicia os serviços. Para testar esta aplicação isoladamente, seguir o [ensaio individual](../../Tests/IhmScadaBR/README.md). A bancada de apresentação usa login administrativo local. Após autenticação, a página inicial abre a vista de supervisão.

| Parâmetro | Onde definir | Uso |
|---|---|---|
| `BACKEND_URL` | Supervisor e importador | Mesma URL interna da API, padrão `http://backend:8000`. |
| `SCADABR_URL` | Importador | Origem e contexto da instância, por exemplo `http://scadabr:8080/ScadaBR`. |
| `SCADABR_USER`, `SCADABR_PASSWORD` | Importador | Conta administrativa da bancada; a base nova usa as credenciais iniciais da imagem. |
| `SCADABR_PERIODO` | Importador | Período inteiro da coleta, de 1 a 3600 s. Padrão 5 s. |
| `PROJECT_FILE`, `EXPORT_FILE` | Importador | Entrada padrão `/app/projeto.json`. Montar o export nativo em caminho de saída gravável, padrão `/entrega/scadabr.json`. |
| `SCADABR_TIMEOUT` | Importador | Segundos para o Tomcat responder ao login; padrão 180. |

Antes de migrar uma instalação já usada, parar sua instância e tirar cópia do volume Derby; fazer a atualização com a cópia. O instalador conserva as identidades de leitura, desabilita a fonte obsoleta conhecida, renova o cache das vistas e publica uma exportação obtida do runtime. Ao encontrar pontos inesperados na fonte obsoleta, interrompe a atualização. A restauração usa `PROJECT_FILE` apontado ao JSON exportado, a imagem com os recursos da mesma revisão e um volume novo. O original permite retornar à versão anterior.

## Operação

- **Supervisão** mostra a hora da última amostra, o fuso, qualidade, idade, 9 indicadores, a planta, alarmes e controles. O estado lido continua visível durante uma recusa. O modo manual libera os atuadores sujeitos às proteções. O rearme verifica a pressão de até 5 bar. A advertência de pressão começa acima de 4,5 bar.
- **Tendências** consulta por REST até 120 aquisições persistidas no backend. Grandezas contínuas usam linha com marcadores. Estados e referência usam degrau. Uma distância maior que duas vezes o período local interrompe a linha. O horário é apresentado em America/Sao_Paulo. Uma falha do histórico aparece na própria vista.
- **Fontes e cadência** abre o cadastro nativo. Na linha **TQ-100 · Aquisição**, o ícone da coluna de estado pausa ou retoma o Retriever. O lápis edita a periodicidade. Renderização, ACK, troca de vista e confirmação de comandos consultam o estado passivamente.
- O ACK da lista da tela registra a ciência na sessão de operador; alarme reconhecido e ainda ativo permanece indicado. Os detectores persistentes do ScadaBR (nível, pressão e proteções) conservam sua própria auditoria em **Eventos nativos**. O desvio da referência e a qualidade da sessão também aparecem na lista de operação. Uma ocorrência de uma instalação anterior pode continuar no histórico nativo após migrar.
- O ScadaBR pode retransmitir ou agregar intenções no mesmo POST. O backend valida e deduplica por UUID em armazenamento durável. Após a perda de uma resposta, a tela consulta passivamente o evento correlato antes de apresentar confirmação. Um novo clique começa uma intenção nova.

## Arquivos

| Item | Responsabilidade |
|---|---|
| `Dockerfile` | Monta o importador e incorpora as extensões, recursos e configuração do banco ao WAR do ScadaBR. |
| `projeto.json` | Fontes, 13 pontos, detectores de alarme, vistas, publicador e lista de leitura nativos. |
| `instalar.py` | Migração da fonte antiga em cópia, importação, preferência de login e exportação verificada. |
| `cliente_nativo.py` | Sessão HTTP e chamadas ao importador/exportador da aplicação. |
| `tq100.jsp` | Boundary GET autenticada das consultas passivas da vista. |
| `java/` | Domínio de consulta do lado servidor, montado pela composição Java. |
| `recursos/` | Boundary visual, composição JavaScript, telas, recursos do sinótico e projeções de operador. |

O runtime e seus objetos nativos têm ciclo de vida próprio. As duas extensões autorais têm grafos acíclicos. A boundary JSP obtém a composição única inicializada pelo classloader e chama seu caso público. As consultas ao runtime e à API ficam na ferramenta da plataforma. No navegador, a composição constrói uma sessão de apresentação própria de cada iframe; a intenção e o último estado ficam no sessionStorage da aba. Os endpoints disponíveis na extensão são GET de estado nativo, histórico e resultado por UUID. A autorização está limitada à conta administrativa do perfil da bancada.

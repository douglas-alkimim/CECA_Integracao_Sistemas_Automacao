# Arquitetura da supervisão de nível TQ-100

Perfil do guia Vulcan 1.0 para este trabalho de Douglas. Este documento define o desenho para implementação. Os resultados de testes executados são registrados em `docs/aceite/`.

## Aplicações e autoridades

| Aplicação | Boundary e contrato fornecido | Domínio e operações | Recurso com dono |
|---|---|---|---|
| ServidorModbus | Servidor Modbus TCP, `Apps/ServidorModbus/Contracts/mapa-v2.json` | PlantaNivel mantém o tanque, aplica proteções e aceita leitura/escrita de campo | Estado do equipamento e cálculo de dinâmica |
| Backend | Rotas FastAPI, `Apps/Backend/Contracts/openapi.json` | Supervisao adquire, consulta e comanda | SQLite, migração, auditoria e ordem das aquisições |
| IhmStreamlit | Sessão Streamlit e eventos de tela | Operacao solicita aquisições, histórico, comandos e feedback por REST | Estado visual, última leitura/idade, temporizador e reconhecimento por sessão |
| IhmScadaBR | Telas e controles do runtime ScadaBR, configuração exportável | Fonte HTTP, pontos, publicador, vistas, detectores e reconhecimento nativos | Configuração, eventos e séries próprias dos pontos adquiridos por REST |

```text
IhmStreamlit ──REST──┐
                    ├── Backend ──Modbus TCP── ServidorModbus
IhmScadaBR ───REST──┘      └─────SQLAlchemy─── SQLite privado
       └── base privativa do supervisório
```

Há um domínio funcional por aplicação Python. O grafo de chamadas entre aplicações termina no dispositivo. Cada consumidor encapsula protocolo e tradução em ferramenta sua. Não há biblioteca Python de domínio compartilhada entre aplicações. A distribuição inclui os contratos declarativos do fornecedor. A rede das IHMs alcança a API. A rede do equipamento é acessível ao backend. Qualquer cenário controlado de pressão ou vazão é ativado exclusivamente na bancada do equipamento.

## Perfil Python

| Componente | Forma e verificação |
|---|---|
| Boundary | No protocolo da biblioteca, chama a composition concreta sem argumentos e acessa somente os casos públicos que ela expõe. Handlers traduzem erros e formatos de transporte. |
| Composition | Uma por grafo concreto (campo, supervisão ou operação). Carrega configuração, instancia implementações e injeta dependências nos construtores. Instância por classe concreta e processo, publicada dentro de lock apenas depois da montagem completa. Uma falha deve permitir nova tentativa. |
| Domínio | Casos públicos diretamente em `UseCases/`. Casos privados em subpastas quando necessários. Usam interfaces e valores/DTOs próprios. Delegam lote, iteração e callbacks a ferramentas. |
| Ferramentas | Interfaces explícitas na raiz de `Tools/`; implementações derivam nominalmente da interface em `Tools/Implementations/`. O codec de campo, o repositório SQLAlchemy e o cliente REST são capacidades distintas sob seus respectivos donos. |
| Dados | Tipos nativos e DTOs próprios e neutros. Entidade do tanque mantém suas invariantes. ORM, conexões, estados de sessão, entidades e VOs ficam com seus donos. Nenhum DTO público aninha DTO de outro domínio. |
| Ciclo de vida | Servidor possui o transporte e o lock de estado. Backend inicia migração antes de aceitar tráfego, encerra o pool ao desligar e cria uma sessão por operação; usa um worker. Streamlit guarda projeções e recursos de operador por sessão, jamais na composition compartilhada. |
| Erros | Traduzir falhas técnicas na ferramenta cliente e na boundary externa; respostas não carregam stack, erro bruto de driver ou detalhes físicos privados. |
| ScadaBR | Aplicação de terceiro declarativa. Fontes e publicador são adaptadores do runtime, pontos projetam dados, vistas organizam tarefas. Qualquer extensão funcional própria deve ter interface e composição compatíveis com o guia. Verificar tanto o arquivo importável quanto o que o runtime realmente retém. |

O perfil de execução define o endereço e a porta do próprio serviço e endpoint do seu único fornecedor, caminho SQLite exclusivo do backend, URL base da API para cada IHM. Recursos da bancada têm nomes próprios. Backend serializa aquisição, leitura da fotografia e commit em ordem. Campo serializa leitura completa, transição de estado e cópia da resposta; comando e confirmação usam o contrato passivo. As duas transações (SQLite e equipamento) são distintas. UUID durável, registro anterior à escrita e consulta passiva cobrem perda de resposta sem repetir atuação.

## Grafo interno e perfil de execução

| Composition concreta | Caso público e capacidade injetada | Início e fim |
|---|---|---|
| `ComposicaoPlanta` | `OperarCampo` recebe a interface de imagem do equipamento. A ferramenta concreta mantém estado do tanque e codifica a resposta. | Servidor inicia o listener somente com estado válido e, no encerramento, para a aceitação de pedidos e libera a porta. |
| `ComposicaoSupervisao` | `AdquirirMedicao`, `ConsultarSupervisao` e `ComandarEquipamento` recebem interfaces de acesso ao campo/armazenamento e de coordenação conforme a capacidade. O driver converte o mapa em DTO próprio; o repositório converte ORM em DTO próprio. | Processo de um worker conclui migração, atende os pedidos e fecha conexões/pool ao encerrar. |
| `ComposicaoOperacao` | `OperarSupervisao` obtém as interfaces de consulta e comando REST. O transporte converte JSON externo para DTOs locais. | Temporizador e estado do operador pertencem à sessão. Sessão expirada descarta a sua projeção e a cadência de coleta. |

O caminho de execução em cada processo é boundary → caso público → interface de ferramenta. A implementação da interface pode usar entidade, VO e DTO próprios. A composition conhece as concretas apenas para construção. A verificação deve considerar imports de anotações, classes-base, callbacks, assinaturas e tipos aninhados além de diretórios. Rodar os testes de inicialização com somente o pacote de uma aplicação disponível. Confrontar os exemplos REST v2 e Modbus v2 com a saída do driver.

O perfil adota Python 3.11 ou posterior, tipos explícitos nas assinaturas públicas, DTOs dataclass ou equivalentes e interfaces ABC/Protocol explicitamente herdadas. Validação técnica inclui compilação, testes de tipos e revisão do grafo. Fixar os patches de Python, dependências e imagem na bancada qualificada. Origens operacionais identificam as IHMs; a autoridade de proteção e seleção de modo continua no equipamento. A topologia local restringe quem alcança cada serviço. Logs de protocolo e IDs reais de amostra/intenção permitem correlacionar solicitação, aceitação, recusa e perda de confirmação sem expor detalhes internos nas telas.

## Planta e regras

TQ-100 tem volume útil de 20 m³. Seja `u=Qentrada−Qsaída` em m³/h e `L` o nível percentual. O balanço fornece `dL/dt=5u`, com tempo em horas. Para desvios em torno de uma condição inicial, `G(s)=5/s`. Com retenção de ordem zero e amostragem interna de cinco minutos, `L[k+1]=limitar(L[k]+5u[k]/12,0,100)`. No ensaio determinístico, nível inicial 50% e +6 m³/h produzem 52,5%, 55,0% e 57,5%. As vazões dependem de bombas, válvula e demanda; pressão, perturbações e ruído ficam fora do integrador ideal do ensaio.

| Regra | Decisão |
|---|---|
| R1 | AUTO liga P-101 se L < SP−8. |
| R2 | AUTO desliga P-101 se L > SP+4. Entre os limiares preserva o estado. |
| R3 | AUTO liga P-102 se L < SP−20 e a desliga quando L ≥ SP. |
| R4 | AUTO fecha XV-102 se L < 10% e reabre se L > 20%; conserva posição na banda. |
| R5 | L ≥ 95% desliga ambas as bombas em qualquer modo, mantendo bloqueio até L < 85%. |
| R6 | Pressão > 5 bar desliga e trava as duas bombas; rearme manual exige pressão ≤ 5 bar. |

## Evolução e comprovação

A origem de cada arquivo legado e seu destino estão no inventário de caracterização. O banco preservado guarda a hora local e os dados originais. A migração opera em cópia, confere os 25 registros, isola dados internos de compatibilidade e verifica uma base com eventos. A árvore de operação usa as entradas qualificadas pelos ensaios individuais e integrados.

A consistência das interfaces é verificada nos vetores em `Tests/Contratos/`. Os ensaios de integração verificaram isolamento, migração, tráfego REST/TCP, os 18 gráficos por IHM e a importação nativa do ScadaBR. A auditoria Vulcan verifica publicação sob contenção e falha e testa violações de dependências deliberadamente introduzidas em memória. [Evidências integradas](aceite/integracao/README.md)

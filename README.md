# TQ-100 · Supervisão de um tanque de 20 m³

Trabalho de Douglas sobre aquisição industrial, controle e supervisão. O [enunciado](src/Docs/trabalho.pdf) pede duas IHMs para o mesmo processo. O [guia introdutório](src/Docs/EntendaOProjeto.md) acompanha uma medição pelo código. O [roteiro de 20 minutos](src/Docs/ComoApresentar.md) organiza a demonstração.

```mermaid
flowchart LR
    Streamlit["IHM 1 · Streamlit"] -->|REST| Backend["Backend · FastAPI"]
    ScadaBR["IHM 2 · ScadaBR"] -->|REST| Backend
    Backend -->|Modbus TCP| Campo["Equipamento TQ-100"]
    Backend -->|sqlite3| Historico[("SQLite")]
    ScadaBR --> Derby[("Derby privado")]
```

## Iniciar o sistema

Abra o terminal **na raiz do projeto**, a pasta que contém este `README.md` e a pasta `src/`. Use Docker com contêineres Linux e Docker Compose v2. Confira se o Docker está em execução com `docker info`.

Na primeira execução, rode os dois comandos do seu ambiente. O primeiro constrói as imagens e o segundo inicia o sistema. Nas próximas vezes, basta executar a linha com `up`.

### PowerShell no Windows

```powershell
.\src\Scripts\start.ps1 build
.\src\Scripts\start.ps1 up
```

### Bash no Linux

```bash
bash ./src/Scripts/start.sh build
bash ./src/Scripts/start.sh up
```

### Acesso às IHMs

Após a verificação do importador, os dois scripts abrem as IHMs no navegador padrão. Para iniciar sem abrir o navegador, defina [`TQ_ABRIR_IHMS=0`](src/Scripts/README.md). A bancada usa apenas portas locais.

| Serviço | Acesso |
|---|---|
| IHM 1 | [Streamlit](http://127.0.0.1:8501) |
| IHM 2 | [ScadaBR 1.2](http://127.0.0.1:8080/ScadaBR/). Em uma base nova de demonstração use `admin` e `admin`. |
| FastAPI | [Prontidão](http://127.0.0.1:8000/saude) e [API interativa](http://127.0.0.1:8000/docs) |
| Campo | Modbus TCP, unidade 1, porta interna 1502, [mapa v2](src/Apps/ServidorModbus/Contracts/README.md) |

Substitua `up` por `status` para conferir os serviços ou por `down` para parar o sistema. Após editar [configurações](src/Config/README.md) ou código, repita `build` e `up`. Veja [redes, portas e equipamento externo](src/Docker/README.md). A API de demonstração não autentica os operadores. Mantenha a instalação em bancada local.

## Onde fica o histórico

A execução nativa e o Docker Compose padrão usam `src/Data/database.db` no computador. O histórico permanece após recriar os contêineres. Use apenas um backend por vez. O Git inclui [as instruções de recuperação](src/Data/README.md) e ignora o banco.

## Por onde começar no código

Abra o [main do backend](src/Apps/Backend/main.py) e siga o registro do [roteador de medições](src/Apps/Backend/Boundaries/Http/medicoes.py). O [servidor Modbus](src/Apps/ServidorModbus/main.py), o [Streamlit](src/Apps/IhmStreamlit/main.py) e o [painel ScadaBR](src/Apps/IhmScadaBR/main.js) também possuem um ponto de entrada na raiz da aplicação.

## O que observar

As **nove variáveis** são nível, vazão de entrada, vazão de saída, pressão de recalque, referência de nível, duas bombas, válvula de saída e modo. Cada estação oferece nove indicadores em Supervisão e nove gráficos em Tendências. Dois bits adicionais informam as proteções de nível e pressão. O [catálogo REST](src/Apps/Backend/Contracts/catalogo.json) fixa unidades e faixas.

Cada estação determina quando adquirir. Uma aquisição bem-sucedida lê dez registradores por FC04 e grava uma linha completa em `medicoes`, com data, hora e instante UTC. Histórico e última medição usam o backend sem solicitar aquisições. A página de tendências compartilha o histórico, enquanto a qualidade reflete a própria fonte.

O equipamento calcula os intervalos completos desde a última atualização quando sua memória é acessada. No perfil padrão, um segundo real representa cinco minutos da planta. Para a vazão líquida `u` em m³/h, `G(s) = 5/s` e `L[k+1] = limitar(L[k] + 5u[k]/12, 0, 100)`. Duas leituras no mesmo período preservam o estado na ausência de comandos.

As **seis regras** ligam e desligam P-101 por histerese, controlam a reserva P-102, controlam XV-102 e protegem contra nível e pressão excessivos. Veja [limiares e equação](src/Docs/Arquitetura.md#planta-e-regras).

## Operar e verificar

1. Confira qualidade, idade, LT-101 e LIC-101.SP. Selecione Manual e aguarde a confirmação e uma leitura atualizada.
2. Ligue P-101. Observe vazão, pressão e histórico na outra estação. Retorne ao Automático e verifique os bloqueios.
3. Reconheça uma ocorrência e observe que uma condição ainda ativa permanece indicada. O rearme de pressão exige uma operação própria. Consulte a [filosofia de operação](src/Docs/Operacao.md).
4. Ao iniciar, os [scripts](src/Scripts/README.md) corrigem endereços e períodos desatualizados nos painéis ScadaBR e salvam as vistas anteriores. Para preservar o projeto completo use `.\src\Scripts\start.ps1 export` antes de uma reimportação manual. O comando `import` aplica o JSON configurado à instância escolhida. Preserve também uma cópia consistente do Derby antes de alterar volumes utilizados.

Execute `python -B src/Tests/Entrega/editorial.py` e veja o [índice de testes](src/Tests/README.md) e a [matriz de aceite](src/Docs/Aceite.md). A entrega é feita pelo Git com a [exportação nativa do ScadaBR](src/Apps/IhmScadaBR/Config/projeto.json).

## Inventário da raiz

| Entrada | Finalidade |
|---|---|
| `src/` | Aplicações, configurações, histórico local, documentação, testes, scripts e Docker. |
| `AGENTS.md` e `CLAUDE.md` | Guia de manutenção e referência para o agente. |
| `.gitignore` e `.gitattributes` | Exclusões locais e finais de linha dos scripts shell. |

`.venv/`, `.wop/`, `.opencode/`, `.operacao/` e `dist/` guardam ambientes, planejamento, exportações e resultados locais excluídos do Git.

# Estação de operação do TQ-100 · Streamlit

Esta aplicação lê e comanda a estação pela API REST v2. Uma sessão tem seu próprio período, última fotografia, lista de ocorrências e intenção de comando. A tela **Supervisão** apresenta o sinótico original do TQ-100, os alarmes e nove indicadores de valor atual. Em **Tendências**, os mesmos nove tags são apresentados com horário real e unidades. As variáveis discretas e a referência mantida usam degraus.

## Executar

Com Python 3.12 e a API acessível, execute estes comandos a partir desta pasta no PowerShell. Defina `API_URL` com a origem HTTP da supervisão, sem o sufixo `/planta`.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:API_URL = 'http://127.0.0.1:8000'
.\.venv\Scripts\python -m streamlit run app.py --server.port=8501
```

Acesse [a estação local](http://127.0.0.1:8501). A mesma entrada funciona em Linux com o interpretador de `.venv/bin/python`. A imagem Docker usa esta pasta como contexto e escuta em 8501. Conecte-a à rede das interfaces e configure `API_URL` com o nome de serviço do backend. Exemplo de construção a partir desta pasta:

```powershell
docker build -t tq100-streamlit .
```

## Operar

Escolha o período no topo. A pausa vale para a sessão atual. Reconhecimento, navegação, consulta de histórico e comandos não antecipam a próxima aquisição. A barra informa a hora de origem, o fuso, a idade e o ID. Perda de comunicação mantém a última leitura identificada. Quando a idade excede dois períodos, os comandos que exigem leitura atual ficam bloqueados. O histórico tem diagnóstico próprio para falha e para intervalo sem dados.

Cada sessão mantém no máximo uma chamada REST em execução. Uma thread temporária aguarda o I/O enquanto o fragmento conserva os controles, a idade e o sinótico visíveis. Somente um render da sessão inicia o trabalho seguinte. Uma aba fechada deixa concluir a chamada já enviada e não agenda novas consultas. Pedidos deliberados do operador têm precedência sobre histórico e aquisição.

No painel **Comandar**, escolha alvo e estado, revise o modo e envie o pedido. O indicativo **Pendente** permanece até a resposta. O comprovante diferencia solicitado e confirmado. Para um pulso de rearme com resposta perdida, use **Consultar intenção** para consultar o mesmo UUID. A consulta é passiva. Entre duas ações deliberadas, o operador deve conferir modo e leitura efetiva. A lista de alarmes distingue prioridade, condição ativa ou normalizada e reconhecimento local.

## Organização

| Entrada | Responsabilidade |
|---|---|
| `app.py` | Entrada para `streamlit run`. |
| `Boundaries/` | Eventos, relógio por sessão, vistas e gráficos. |
| `Composition/` | Construção segura do grafo de operação. |
| `Domains/` | Casos públicos, tipos neutros e ferramentas. |
| `.streamlit/` | Tema, telemetria desativada e configuração de apresentação. |
| `requirements.in` e `requirements.txt` | Dependência direta e resolução fixada para Python 3.12. |
| `Dockerfile` e `.dockerignore` | Imagem da IHM e exclusões do contexto local. |

O [ensaio individual](../../Tests/IhmStreamlit/README.md) usa restituidores de dados de processo com dois clientes de navegador. Os requisitos visuais e as prioridades encontram-se na [filosofia de operação](../../docs/filosofia-ihm.md).


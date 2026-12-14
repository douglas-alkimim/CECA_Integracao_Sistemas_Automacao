# IHM Streamlit do TQ-100

A estação usa Streamlit e consome a API REST do backend por sessão. Os alarmes mostram prioridade, tag, condição, último valor válido, limite, horário e ação; o reconhecido continua visível enquanto ativo. A tela não exibe UUID nem nomes internos de campos.

| Entrada | Responsabilidade |
|---|---|
| `main.py` | Configura a página e chama a interface da sessão. |
| `Boundaries/Browser/painel.py` | Organiza a apresentação e agenda as coletas. |
| `Boundaries/Browser/coleta.py` | Trabalho REST fora da thread de render. |
| `Boundaries/Browser/estado.py` | Projeções e agenda de uma sessão. |
| `Composition/Composition_Operation.py` | Monta o caso público e as ferramentas. |
| `Domains/Operation/` | DTOs, casos de uso e ferramentas de operação. |
| `Exceptions/` | Falhas de comunicação e validação da medição. |
| `requirements.in` | Fontes das dependências da IHM. |
| `requirements.txt` | Dependências fixadas da IHM. |
| `.streamlit/` | Tema e configuração local do Streamlit. |

## Executar

Com a API acessível:

```powershell
python -m streamlit run main.py --server.port 8501
```

`API_URL` aponta para a origem HTTP da supervisão, sem `/planta`. A pausa, o reconhecimento, a navegação e a consulta de histórico usam dados já adquiridos e não antecipam a próxima leitura. Cada sessão mantém no máximo uma chamada REST pendente.

Os testes e o ensaio de navegador estão em `src/Tests/IhmStreamlit/README.md`.

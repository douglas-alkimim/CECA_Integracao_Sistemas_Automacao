# IHM Streamlit do TQ-100

A estação usa Streamlit e consome a API REST do backend por sessão. Os alarmes mostram prioridade, tag, condição, valor atual, limite, horário e ação; o reconhecido desaparece da lista e a condição fica suprimida até normalizar. A tela não exibe UUID, IDs de amostra nem nomes internos de campos.

| Entrada | Responsabilidade |
|---|---|
| `Boundaries/Browser/painel.py` | Entrada da aplicação e renderização da sessão. |
| `Boundaries/Browser/coleta.py` | Trabalho REST fora da thread de render. |
| `Boundaries/Browser/estado.py` | Projeções e agenda de uma sessão. |
| `Composition/Composition_Operation.py` | Monta o caso público e as ferramentas. |
| `Domains/Operation/` | DTOs, casos de uso e ferramentas de operação. |
| `requirements.in` | Fontes das dependências da IHM. |
| `requirements.txt` | Dependências fixadas da IHM. |
| `.streamlit/` | Tema e configuração local do Streamlit. |

## Executar

Com a API acessível:

```powershell
python -m streamlit run Boundaries/Browser/painel.py --server.port 8501
```

`API_URL` aponta para a origem HTTP da supervisão, sem `/planta`. A pausa, o reconhecimento, a navegação e a consulta de histórico usam dados já adquiridos e não antecipam a próxima leitura. Cada sessão mantém no máximo uma chamada REST pendente.

Os testes e o ensaio de navegador estão em `src/Tests/IhmStreamlit/README.md`.

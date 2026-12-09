# Apresentação por sessão

| Arquivo | Responsabilidade |
|---|---|
| `painel.py` | Páginas de supervisão e tendências, controles, temporizador e conversão dos gestos em chamadas à capacidade pública. |
| `estado.py` | Agenda monotônica, hora/qualidade da leitura e projeção visual guardada em `st.session_state`. |
| `coleta.py` | Inicia uma única operação REST por vez na sessão e entrega os resultados à própria sessão sem bloquear o desenho das telas. |
| `graficos.py` | Indicadores escalares ou binários e curvas temporais dos nove tags com eixos e unidades. |
| `sinotico.py` | Representação da tubulação, bombas, válvula, instrumentos, nível e referência do TQ-100. |

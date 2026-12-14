# Aplicações do TQ-100

| Pasta | Como participa da supervisão |
|---|---|
| [ServidorModbus](ServidorModbus/README.md) | Equipamento de campo e planta de nível. |
| [Backend](Backend/README.md) | Aquisição Modbus, API REST, histórico e auditoria. |
| [IhmStreamlit](IhmStreamlit/README.md) | Estação de operação web em Streamlit. |
| [IhmScadaBR](IhmScadaBR/README.md) | Supervisório ScadaBR com aquisição e comandos HTTP. |

Cada aplicação ativa suas próprias boundaries. Na raiz de cada aplicação Python use o comando indicado. O navegador carrega a entrada JavaScript quando o operador abre a vista do ScadaBR.

| Entrada | Inicialização |
|---|---|
| [Backend/main.py](Backend/main.py) | `python -m uvicorn main:app --port 8000` |
| [ServidorModbus/main.py](ServidorModbus/main.py) | `python main.py` |
| [IhmStreamlit/main.py](IhmStreamlit/main.py) | `python -m streamlit run main.py` |
| [IhmScadaBR/main.js](IhmScadaBR/main.js) | Módulo carregado por `painel.html` dentro da vista nativa. |

Cada pasta é um contexto lógico de aplicação. O Compose e os Dockerfiles ficam em `src/Docker/`, com contexto de build `src/`.

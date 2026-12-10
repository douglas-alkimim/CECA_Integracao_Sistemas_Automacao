# Aplicações do TQ-100

| Pasta | Como participa da supervisão |
|---|---|
| [ServidorModbus](ServidorModbus/README.md) | Equipamento de campo e planta de nível. |
| [Backend](Backend/README.md) | Aquisição Modbus, API REST, histórico e auditoria. |
| [IhmStreamlit](IhmStreamlit/README.md) | Estação de operação web em Streamlit. |
| [IhmScadaBR](IhmScadaBR/README.md) | Supervisório ScadaBR com aquisição e comandos HTTP. |

Cada pasta é um contexto lógico de aplicação. O Compose e os Dockerfiles ficam em `src/Docker/`, com contexto de build `src/`.

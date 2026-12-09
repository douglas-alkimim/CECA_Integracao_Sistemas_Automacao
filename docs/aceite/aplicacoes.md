# Aceite individual das aplicações · W002

| Item | Contrato exercitado | Evidência e resultado |
|---|---|---|
| I002 · Servidor Modbus | Mapa v2, leitura completa de dez registradores e confirmação passiva | Aceito. Seis testes automatizados, seis regras, casos de saturação, concorrência, falhas e retorno. Uma biblioteca Modbus independente confirmou as quatro áreas da imagem final. [Resultado](servidor/README.md). |
| I003 · Backend | REST v2, fotografia Modbus v2 e integração SQLAlchemy/SQLite | Aceito. A suíte de bancada cobre banco novo, criação e verificação do esquema v2, rollback, recusa de base incompatível, quatro aquisições simultâneas, comandos e reinício. [Resultado](backend/README.md). |
| I004 · Streamlit | REST v2 com cinco analógicas e quatro discretas do catálogo | Aceito. Duas sessões Chromium, dezoito representações, três pontos por tendência e seis operações de comando verificadas em bancada. Pausa, ACK, recusa e resultado incerto exercitados. [Resultado](streamlit/README.md). |
| I005 · ScadaBR | HTTP Retriever e Sender 1.2, ponto virtual com UUID e contrato REST v2 | Aceito. As vistas principal e restaurada renderizaram 9 atuais e 9 tendências cada, inclusive na repetição no build final. Capturas e log comprovam pausa, alarmes, rearme, recusa, recuperação e reimportação em base nova. [Resultado](scadabr/README.md). |

**W002 aceita em 07/12/2026.** A integração usa os contratos da W001 sem alteração funcional. As sessões e cargas individuais foram independentes. O relatório de cada aplicação identifica as versões, os cenários e os arquivos de reprodução.

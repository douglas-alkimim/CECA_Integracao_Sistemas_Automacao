# Configurações por aplicação

A composição carrega as opções ao iniciar. Cada imagem recebe somente o YAML correspondente. Edite e reconstrua a imagem. As variáveis de implantação prevalecem quando definidas. Credenciais ficam no ambiente.

| Arquivo | Opções e unidades |
|---|---|
| `planta.yaml` | `capacidade_m3` e `minutos_por_passo` positivos, `nivel` de 0 a 100%, `nivel_desejado` de 20 a 90%, estados booleanos `bomba_1`, `bomba_2`, `valvula` e `modo_automatico`. `liberar_nivel` abaixo de `limite_nivel`, em %. `limite_pressao` em bar, até 8. `segundos_por_passo` positivos e `semente` inteira para repetir a demanda. |
| `backend.yaml` | `host`, `porta` de 1 a 65535, `unidade` Modbus de 1 a 247, `timeout` positivo em segundos e `banco` absoluto ou relativo à pasta que contém `Config/`. No Compose o host é `campo` e `/Data` aponta para a [pasta do histórico](../Data/README.md). |
| `streamlit.yaml` | `api` é a URL HTTP principal. `periodo` inicial em segundos entre 1, 2, 5 e 10. No Compose `API_URL` aponta para o backend interno. |
| `scadabr.yaml` | `api_interna` para Retriever e Sender, `api_navegador` acessível pela máquina do operador e `periodo` de 1 a 3600 segundos. Reimporte para alterar objetos de uma base existente. |

Os limiares de proteção publicados nas telas representam o perfil nominal de 95%, 85% e 5 bar. Se alterar o perfil, revise as respectivas legendas e os testes de fronteira. Endereços e escalas pertencem ao [mapa público](../Apps/ServidorModbus/Contracts/Modbus/map.v2.json).

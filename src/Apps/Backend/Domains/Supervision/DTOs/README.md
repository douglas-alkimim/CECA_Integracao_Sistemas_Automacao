# Dados de supervisão

| Arquivo | Tipo |
|---|---|
| `DTO_Catalog.py` | Catálogo operacional de tags e limites. |
| `DTO_Intent.py` | Pedido normalizado de um operador com UUID estável. |
| `DTO_Event.py` | Resultado auditável de uma intenção. |
| `DTO_FieldImage.py` | Fotografia completa de uma aquisição de campo. |
| `DTO_Measurement.py` | Fotografia persistida com identidade e instante. |

Os tipos são imutáveis e não incluem objetos de driver, conexões ou detalhes de SQLite.

# Verificação editorial da entrega

Em 7 de dezembro de 2026, o auditor percorreu a árvore distribuída e encontrou README em **69 de 69 pastas**. Os README identificaram **266 de 266 filhos imediatos**. As **217 de 217 definições** dos 38 módulos Python de produção atenderam à lista abaixo. A saída teve zero divergências.

| Verificação | O que foi conferido |
|---|---|
| Inventário por pasta | Nome de cada diretório e arquivo local, inclusive configurações ocultas. O README da própria pasta é a referência do inventário. |
| Entrada de operação | O README da raiz permite instalar, operar e restaurar a bancada. Identifica as quatro aplicações, os volumes, os dois PDFs e o roteiro de apresentação. |
| Orientação a agentes | O AGENTS.md descreve contratos, dependências, alteração de código e verificação. O CLAUDE.md contém apenas o link para esse guia. |
| Docstrings de módulos e classes | Cada módulo e cada classe em Apps e Infrastructure apresenta sua responsabilidade. |
| Métodos e funções | Cada definição Python tem docstring, inclusive auxiliares privados, funções aninhadas e métodos de interfaces. A seção Args descreve cada parâmetro além de self e cls. |
| Saída e falhas | Funções que retornam um valor descrevem Returns. Geradores descrevem Yields. Erros lançados explicitamente e que podem sair da função constam de Raises. |
| Lógicas de maior impacto | Comentários e docstrings registram o avanço da planta, a atomicidade das escritas Modbus, a persistência das intenções e a coleta independente de cada sessão. |

Execute da raiz extraída:

```powershell
python -B Tests/Entrega/editorial.py
```

Para examinar outra cópia, acrescente `--raiz CAMINHO`. O JSON informa contagens e lista as divergências com o arquivo ou a definição afetada. A leitura inclui as pastas de contratos, documentação, evidências, testes e exportação. Ambientes, caches, metadados de desenvolvimento e saídas locais do empacotamento ficam fora do escopo. Os testes complementares das fronteiras das quatro aplicações estão na [revisão Vulcan](integracao/vulcan.md).

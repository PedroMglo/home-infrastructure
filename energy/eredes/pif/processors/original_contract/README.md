# casa.eredes.original_contract@0.2.0

Processor consumidor da casa, interface 1 e SDK **==0.3.11**. Aceita apenas os
contratos de originais já observados: diagrama XLSX, resposta EDM JSON e snapshot
JSON de metadados, leituras EDM JSON e Excel de leituras. São sete combinações
de tipo/fonte/versão comprovadas. Potência mensal e landing3 continuam excluídos
até haver um contrato real capturado. Um contrato desconhecido faz falhar o lote
antes da entrega, sem filtrar originais únicos para fazer passar o snapshot.

A PIF trata do transporte, integridade, parsing XLSX/JSON e persistência. Este
processor apenas restringe a fonte/tipo/versão e o período de referência à
aquisição, preservando todos os records e `semantic_validation=PENDING_PIF`.
Não atribui unidades, timezone, qualidade, cobertura observada ou consumo zero.
Um mês solicitado que ainda não terminou não representa medições futuras.

Sem dependências externas, rede, ficheiros, segredos, SQL ou efeitos laterais.
O worker fornece o SDK. Não há cache por SHA: o mesmo binário pode ter manifestos
de observação diferentes. A execução aceita qualquer partição sem juntar dados.

`test-case.json` contém exclusivamente JSON sintético. Foi executado com o
comando oficial `pif processor test` num PIF_HOME temporário e isolado; não foi
registado em produção nem enviado para OneDrive/PostgreSQL. O manifest de release
e wheel reais estão em `dist/`; o SHA está em `processor.json`. Build reproduzível:
`SOURCE_DATE_EPOCH=1797033600`, setuptools 84.2.1, sem instalação global.

Qualquer alteração ao processor publicado exige nova versão no manifest e no
pyproject. Publicação, aprovação e deploy só depois do handoff scoped do owner.

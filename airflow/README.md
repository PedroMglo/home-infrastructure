# Casa Inteligente — Airflow

A branch órfã `airflow` é a origem canónica de desenvolvimento desta migração.
Integra a referência sintética existente e a migração preparada na antiga branch
`airflow-migration`, preservada no histórico como segundo pai da integração.

Identidade única: `casa-inteligente`. O candidato pede o ambiente production;
os nove DAGs de migração são manuais/pausados/opt-in e exigem runtime production.
Não executam cargas reais com o runtime de conformidade. A promoção de ambiente,
Connections, runtime e deployment continua sujeita aos contratos do manager.

O contrato vigente do manager promove production a partir de `main`. A promoção
de fontes será proposta por PR, preservando os históricos; não altera a branch
por defeito nem ativa DAGs. A conformance já admitida permanece no SHA anterior.
Ver [candidato e pendências de produção](docs/production-candidate-2026-12-14.md).

O projeto dbt e a referência sintética permanecem funcionais; a referência em
`tests/conformance/` fica fora da descoberta de DAGs/contratos de produção. As tasks da
referência selecionam apenas os modelos/testes com tag conformance. Os modelos
de migração usam schemas isolados casa_migration_staging/intermediate/marts.
Não misturar dados sintéticos e reais. E-REDES migra apenas o que já existe,
sem novas funcionalidades. Ver docs/migration-boundary.md e docs/runbook.md.

Não há deployment, grants ou aprovação implícitos nesta integração de código.
A branch continua independente de main/dev e não altera PostgreSQL/VM/PIF.

O histórico IoT tem um candidato de arquivo dlt e 47 modelos dbt. A
[qualificação de uma cópia restaurada](docs/recovered-history-qualification-2026-12-14.json)
passou a paridade integral de 23 tabelas e 23 views, com 53 testes dbt.
Ver [migração histórica](docs/legacy-iot-migration.md).
São quinze contratos no candidato de produção; a Connection de leitura usa
o contrato PostgreSQL vigente. Suporte geral a outros providers é trabalho
aprovado no [manager #21](https://github.com/PedroMglo/Airflow-Management/issues/21).

O candidato atual inclui catálogo, composição histórica/atual, arquivo XLSX,
Tapo/Matter como bibliotecas limitadas e lineage oficial. Ver
[estado completo, testes e dependências externas](docs/migration-completion.md).
A recolha E-REDES mantém o GitHub Actions cloud; só o downstream usa Airflow.

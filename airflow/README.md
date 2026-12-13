# Casa Inteligente — Airflow

A branch órfã `airflow` é a origem canónica exigida pelo Deployment Contract v1.
Integra a referência sintética existente e a migração preparada na antiga branch
`airflow-migration`, preservada no histórico como segundo pai da integração.

Identidade única: `casa-inteligente`. O manifesto conserva o ambiente conformance;
os nove DAGs de migração são manuais/pausados/opt-in e exigem runtime production.
Não executam cargas reais com o runtime de conformidade. A promoção de ambiente,
Connections, runtime e deployment continua sujeita aos contratos do manager.

O projeto dbt e a referência sintética permanecem funcionais; as tasks da
referência selecionam apenas os modelos/testes com tag conformance. Os modelos
de migração usam schemas isolados casa_migration_staging/intermediate/marts.
Não misturar dados sintéticos e reais. E-REDES migra apenas o que já existe,
sem novas funcionalidades. Ver docs/migration-boundary.md e docs/runbook.md.

Não há deployment, grants ou aprovação implícitos nesta integração de código.
A branch continua independente de main/dev e não altera PostgreSQL/VM/PIF.

O histórico IoT tem um candidato de arquivo dlt e 47 modelos dbt, com paridade
sintética de 23 tabelas e 23 views. Ver [migração histórica](docs/legacy-iot-migration.md)
e a respetiva evidência. São dezasseis contratos no candidato atual; a nova Connection de leitura usa
o contrato PostgreSQL vigente. Suporte geral a outros providers é trabalho
aprovado no [manager #21](https://github.com/PedroMglo/Airflow-Management/issues/21).

O candidato atual inclui catálogo, composição histórica/atual, arquivo XLSX,
Tapo/Matter como bibliotecas limitadas e lineage oficial. Ver
[estado completo, testes e dependências externas](docs/migration-completion.md).
A recolha E-REDES mantém o GitHub Actions cloud; só o downstream usa Airflow.

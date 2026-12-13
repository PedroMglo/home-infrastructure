# Casa Inteligente — Airflow

A branch órfã `airflow` é a origem canónica exigida pelo Deployment Contract v1.
Integra a referência sintética existente e a migração preparada na antiga branch
`airflow-migration`, preservada no histórico como segundo pai da integração.

Identidade única: `casa-inteligente`. O manifesto conserva o ambiente conformance;
os três DAGs de migração são manuais/pausados/opt-in e exigem runtime production.
Não executam cargas reais com o runtime de conformidade. A promoção de ambiente,
Connections, runtime e deployment continua sujeita aos contratos do manager.

O projeto dbt e a referência sintética permanecem funcionais; as tasks da
referência selecionam apenas os modelos/testes com tag conformance. Os modelos
de migração usam schemas isolados casa_migration_staging/intermediate/marts.
Não misturar dados sintéticos e reais. E-REDES migra apenas o que já existe,
sem novas funcionalidades. Ver docs/migration-boundary.md e docs/runbook.md.

Não há deployment, grants ou aprovação implícitos nesta integração de código.
A branch continua independente de main/dev e não altera PostgreSQL/VM/PIF.

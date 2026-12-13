# Casa Inteligente — migração

Branch órfã **airflow-migration**; a branch airflow existente continua reservada
à referência sintética da plataforma. Esta branch prepara a migração de produção em schemas isolados, ainda sem
admissão no Airflow-Management ou schedules.

Primeiro incremento: contrato v1, estrutura isolada, admissão dos sete contratos
E-REDES já observados, carga dlt de binários/capturas e modelos dbt do inventário.
Nenhuma chamada ao portal/OneDrive/PIF ou base operacional foi implementada.
Não há parser de medições nem normalização energética E-REDES nova; ver
`docs/migration-boundary.md` para a fronteira funcional confirmada pelo owner.

O manifesto pede uma identidade própria casa-migration. As Connections, Pools,
runtime e schemas são pedidos, não autorizações. Não reutilizar as identidades
de conformidade, metadados Airflow, PIF ou outra aplicação.

Ver docs/architecture.md, docs/data_dictionary.md e docs/runbook.md.
Milestone: https://github.com/PedroMglo/home-infrastructure/milestone/1
Plano: https://github.com/PedroMglo/home-infrastructure/issues/8
Contrato owner: https://github.com/PedroMglo/Airflow-Management

Código de dados exclusivamente nesta branch. Não copiar dados privados, instalar
dependências no host, alterar catálogo do manager ou ativar fluxos em produção.
A implementação da plataforma está em curso; o contrato/schema local usado na
validação é provisório até à sua publicação pelo owner.


Incremento Recorder: fonte SQL oficial dlt, incremental e reconciliação dos
estados/agregados existentes, revisões imutáveis, três DAGs manuais/pausados,
seis modelos dbt e nove contratos de recursos para o manager. Ensaios são
sintéticos e isolados. O projeto ainda não está admitido nem ativado na
plataforma; as facts/marts IoT existentes não foram substituídas.

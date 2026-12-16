# Fontes operacionais e identidade — 16/12/2026

O cliente oficial OpenLineage 1.55.0 reproduziu offline a mesma identidade
postgres://postgres:5432 + home_telemetry.dp_iot_observations.iot_canonical_observations
para duas configurações com os mesmos host/port/BD/schema/tabela. Os dois clusters
DEV/PRD terão BDs canónicas iguais; aliases iguais sem uma identidade física
canónica adequada colidem no Marquez comum. Hosts sintéticos distintos produziram
identidades distintas. Isto não testa bindings reais nem emite eventos ao backend.

Os bindings fornecidos pelo PostgreSQL/manager devem resolver a identidade física
única de cada instância e convergir entre Airflow/dlt/dbt e aliases. Manter os
nomes de BD aprovados; não criar afixos nas BDs ou inventar endpoints reais.
Facets de ambiente não substituem a identidade de dataset. Testar também TLS,
roles/credenciais e acessos cruzados DEV/PRD negativos, com volumes/estado isolados.

## Retirada das pontes legacy

No código origin/dev iot/03_ingestion.sql, as views iot_raw.recorder_states e
recorder_statistics leem recorder_live.* e filtram entidades pelo catálogo
antigo iot.source_addresses. A nova source dlt ainda usa essas projeções. O DAG
ingest_catalog ainda usa o export iot_raw.migration_legacy_iot; não basta parar
serviços PIF para eliminar a dependência contínua destes metadados legados.

Após bootstrap/reconciliação de identidades e história, definir ownership nativo
do catálogo e a seleção autorizada do Recorder; substituir a ponte sem remover
filtragem, sem abrir toda a configuração HA e sem perder IDs/precisão/histórico.
Depois de backfill/cutover/recuperação, retirar as Connections/roles/views temporárias
pelo fluxo autorizado. Os datasets recorder_live.*, PostgreSQL e HA/VM operacionais
são preservados. casa_tapo pode conter dados operacionais além do modelo legado:
a retirada deve ser por objeto inventariado, não apagar essa base indiscriminadamente.

A análise é estática do código e sintética da identidade. Não confirma definição
live das views, novos acessos, paridade real ou autorização de DDL. O readback e
mapping físico continuam sob PostgreSQL Manager #26/#27/#29/#30.

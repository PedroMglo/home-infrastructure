# Arquitetura de conformidade

DAG/TaskGroups nativos Airflow3; dlt Python em ambiente imutável; PostgreSQL raw;
dbt source/ref e modelos em três camadas; testes/freshness; Asset final após
sucesso real. OpenLineage liga DAG → tasks → dlt/dbt e datasets físicos no Marquez.
Não há aplicação doméstica, PIF ou outro orquestrador.

Código por SHA imutável, bundle completo e root obtida na task. Runtimes e
recursos autorizados no manager; manifesto contém apenas pedidos/metadados.
Mudanças de runtime exigem drain. Rollback de código não recua estado/dados.

Segurança: base conformance e roles distintas dlt/dbt; SCRAM+mTLS; dlt escreve
raw/raw_staging, dbt lê raw e gere staging/intermediate/marts. HBA e grants bloqueiam
bases de metadados. CI de candidatos sem secrets/rede/socket Docker; autores de
DAGs são de confiança e policies não são sandbox.

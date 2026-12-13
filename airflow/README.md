# Casa Inteligente — Platform Contract v1

Este é um projeto de **conformidade sintética**, independente das branches
operacionais. Não lê dispositivos, credenciais domésticas ou dados reais. Não
possui dependência da PIF. Project ID/bundle: casa-inteligente.

DAG manual `casa-inteligente.energy.conformance`, pausado e opt-in por defeito:
prepare → ingestion(dlt) → transformation(dbt) → validation(dbt/freshness/docs)
→ publish(Asset). Para correr, passar execute_conformance=true. Não há schedule
nem consumidores reais do Asset de teste. Batch/scenario são parâmetros de testes,
não configurações de produção. Ver docs/runbook.md.

O manager aprova SHA, runtime e hash de requirements.lock. GitDagBundle entrega
a raiz airflow/ completa; os recursos são resolvidos a partir do __file__ da
versão executada. Runtimes, estado e artefactos são fornecidos pela Variable
administrativa casa_inteligente_runtime, sem paths específicos do anfitrião.
O manifesto pede recursos; não concede permissões. Credenciais são nativas e
privadas, fora de Git/XCom/logs. DAGs só orquestram; ingestão em dlt/, SQL em dbt/.

requirements.txt/requirements.lock são a única resolução do venv consumidor dlt.
O runtime dbt/adapter/OpenLineage-dbt é separado e fixado pelo manager. Não
instalar dependências em tasks. .airflowignore usa glob e exclui código não-DAG.

As tabelas ficam apenas em casa_inteligente_conformance: raw/raw_staging (dlt),
staging/intermediate/marts (dbt). O pool dlt tem um slot. Estado incremental é
oficial do dlt, por projeto/ambiente e identidade estável; backfill/retry não
apagam checkpoints. Artefactos dbt ficam por run/comando, fora do bundle.

O canal de alertas foi adiado pelo owner (ALERT-CHANNEL-001); não assumir entrega.
Lineage usa provider/cliente oficiais e dbt-ol; a adaptação dlt emite apenas os
datasets sintéticos conhecidos e a tabela física realmente carregada.

Connections: cada pedido completo em contracts/connections/<conn_id>.yml. Apenas /approve administrativo no issue, Secrets Backend e teste de ligação desbloqueiam a execução. A tag connections:pending é informativa; o bloqueio efetivo é o Pool nativo com zero slots.

Deployment: o manifesto permanente projects/casa-inteligente.json no manager fixa repository, branch, commit_sha, bundle_path, environment e enabled. Alterações por PR; GitDagBundle é gerado, nunca editado manualmente. Os cinco contratos de recursos usam um único lifecycle administrativo.

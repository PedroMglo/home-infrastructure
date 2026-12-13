# Desenvolvimento e integração

1. Rever AGENTS.md e o contrato vigente do Airflow-Management.
2. Resolver requirements.txt em requirements.lock com hashes; runtime dlt
   separado dos runtimes Airflow e dbt do manager. Não instalar globalmente.
3. Executar ruff check airflow e python3 -m unittest discover -s airflow/tests/unit.
4. Validar o manifesto/estrutura com validation/project.py do manager.
5. O teste tests/integration/check_archive.py exige PostgreSQL **descartável**:
   dbname começa por casa_migration_fixture_, socket local e dados sintéticos.
   Recusa bases de negócio; usar runtime dlt aprovado e cwd/dlt config explícitos.
6. dbt recebe profiles-dir privado, CASA_MIGRATION_RAW_SCHEMA e target/log-path
   por run. Nunca guardar profiles.yml/artefactos no Git.

A infraestrutura e a referência sintética em airflow estão em construção pelo
owner; não alterar esses worktrees, catálogo, identidades ou serviços daqui.
Sem autorização central não há DAG de negócio nem schedule a ativar.

Antes de qualquer carga real: aprovar identidade da branch, par SHA/runtime,
Connections/Pools e grants; fechar transporte/OAuth; schema contracts, paridade,
lineage/segurança e rollback segundo a milestone. Não usar dados de produção
para enriquecer testes nem promover porque o manifesto passa sintaticamente.

Rollback deste incremento: retirar apenas a proposta de bundle; não há serviços
ou bases existentes alterados. Em desenvolvimento preservar working_dir dlt
durante retries. Restaurar checkpoints por mecanismo oficial, sem reset de
dados. A eliminação local legacy pertence às issues finais, não a este início.

## Incremento Recorder

- Runtime local de desenvolvimento T1: `.state/runtime-dlt` (Python 3.12,
  requirements.lock com hashes); instalação só neste projeto, sem alterar o host.
- Validar contratos pelo manager atual: `PYTHONPATH=<manager> python3
  <manager>/validation/project.py <checkout>`; guardar relatório fora do Git.
- O ensaio `tests/integration/check_recorder.py` exige fixture-file privado,
  database `casa_migration_fixture_*`, container ID/owner exatos e network=none.
  Não aceita um destino operacional. Usa estado local temporário e recupera
  checkpoints por mecanismo dlt oficial, preservando o destino.
- `tests/dags/check_recorder.py` corre na imagem Airflow isolada sem secrets ou
  rede. Confirma a rejeição real do projeto não registado e verifica o grafo
  separadamente com mock de policy apenas no processo de teste. Não aprova um
  deployment nem altera as policies da plataforma.
- Os DAGs são manuais, pausados e opt-in (`execute_migration=false`). Não ativar
  scheduling antes do cutover aprovado. O Pool `casa_migration_dlt` tem um slot
  partilhado pelo incremental e pela reconciliação; max_active_runs isoladamente
  não serializa DAGs diferentes.

O manager fornece `casa_migration_runtime` com dlt_python, dbt_binary,
dbt_profiles, artifact_root, state_dir, source_generation e raw_schema.
O schema raw autorizado é `casa_migration_raw`. Perfis dbt usam profile
`casa_migration`, target.schema `casa_migration`, e os schemas gerados são
`casa_migration_staging`, `casa_migration_intermediate` e `casa_migration_marts`.
A password dbt usa `DBT_ENV_SECRET_CASA_PASSWORD`; Connections usam TLS
verify-full e referências de certificados do manager, sem credenciais no Git.

Após a primeira carga aprovada, o administrador concede ao dbt SELECT apenas
nas tabelas de dados necessárias. A gestão de grants, emissão de credentials e
o registo do projeto continuam no manager; os pedidos não se autoautorizam.
Preservar artefactos dbt por run. Falha de load/dbt propaga estado de erro e
impede publicação de Assets. Lineage, alertas reais, identidade HA, paridade e
promoção deste incremento ainda não foram demonstrados end-to-end.

O manifesto pede o ambiente production para os futuros acessos aos dados reais,
com schemas isolados e criticidade high. É intenção de onboarding, sem aprovação
nem ativação. Testes usam exclusivamente o fixture sintético separado; não se
reutilizam credenciais de conformidade nem se copiam dados reais para testes.

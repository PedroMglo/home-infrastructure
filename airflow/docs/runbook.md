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

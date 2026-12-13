# dlt OSS

Convenção oficial confirmada com dlt init: .dlt/config.toml relativo à raiz dlt/.
sources/ contém a fonte sintética; pipelines/ contém a ingestão e adaptação mínima
OpenLineage pelo cliente oficial. A raiz não tem __init__.py que oculte a lib dlt.

A task define DLT_PROJECT_DIR, DLT_CONFIG_FOLDER=.dlt e DLT_DATA_DIR antes do
primeiro import. O provider TOML oficial encontra config público no bundle e
secrets privados na pasta de dados administrativa; secrets.toml nunca é Git.

Identidade estável casa_inteligente_synthetic_energy, dataset raw. Cursor revision
é independente de observed_at e permite dados atrasados. primary_key reading_id,
merge e deduplicação são do dlt; não há tabela própria de checkpoints. Schema
contracts controlam evolução; load_info.raise_on_failed_jobs propaga falhas.

Pool single-writer + max_active_runs=1 protegem a identidade. Produção/test/backfill
não partilham working_dir ou credenciais. Não usar dev_mode/full_refresh/reset
como recuperação. Preservar pacotes pendentes e retomar com mesmo destino/nome;
sem working_dir, dlt recupera o checkpoint do destino. Apenas fixtures
descartáveis podem ter diretórios apagados nos testes explícitos do manager.

Não há serviço, scheduler, runner ou dlt deploy independente. Nenhuma fonte real.

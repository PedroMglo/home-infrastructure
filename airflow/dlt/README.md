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


## Migração do existente

# dlt — arquivo E-REDES

A fonte casa_migration_eredes recebe pares (manifesto, bytes) já entregues por
um transporte autorizado futuro. Não faz descoberta de ficheiros nem pedidos
de rede. A admissão preserva os manifestos históricos, incluindo a string
PENDING_PIF, como dado; não importa, executa ou depende da PIF.

Binários e capturas são recursos separados e usam merge insert-only oficial:
mesmos bytes não duplicam o original, nova captura conserva a sua proveniência,
bytes corrigidos criam outra revisão. Não se cria ledger ou checkpoint próprio.
O snapshot é bounded a 512 ficheiros, 128 MiB no lote e 16 MiB por original.

O runtime isolado deve receber scripts/ e dlt/sources no seu Python path, sempre
a partir do bundle da execução, sem instalar um pacote chamado dlt da pasta.
A task chama dlt/pipelines/eredes_originals.py e fornece credentials, dataset_name
e state_dir autorizados pelo manager. Pool single-writer é pré-condição de
admissão; o manifesto não concede esse recurso.

Definir DLT_PROJECT_DIR para o dlt/ do bundle e DLT_CONFIG_FOLDER=.dlt antes de
importar dlt. Estado e load packages ficam fora de Git. Pipeline name estável,
restore_from_destination=true, sem refresh/drop automático. Uma falha de load
propaga erro através de raise_on_failed_jobs; Airflow será dono dos retries.

Não há cursor temporal nesta primeira fonte de arquivo: a identidade imutável
garante repetição. Descoberta incremental OneDrive é entrega futura independente.

## Backend JSON obrigatório na migração

Antes de chamar qualquer uma das seis bibliotecas/CLIs de migração, definir
`DLT_USE_JSON=simplejson` num processo dedicado. Os DAGs já passam esta variável.
Chamadas diretas falham antes de importar dlt ou aceder às fontes quando a
configuração falta, é diferente, ou `orjson` já foi importado no processo.

```sh
DLT_USE_JSON=simplejson python airflow/tests/integration/check_json_backend.py
```

Usar o Python do runtime aprovado. O mesmo prefixo aplica-se aos ensaios de
integração Recorder, catálogo, Matter/Tapo e arquivo E-REDES. O teste acima só
faz roundtrip sintético de JSON; não acede a dados nem valida privilégios.

Esta proteção usa a configuração oficial do dlt. A distribuição `orjson` ainda
é uma dependência obrigatória de dlt 1.33.0; não foi removida do lock, substituída
por um shim ou ocultada do auditor. A mitigação não aprova a utilização em
produção nem transfere a exceção do runtime v1 para v2. Ver
[estado de ativação](../docs/activation-readiness.md).

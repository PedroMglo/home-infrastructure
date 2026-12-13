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

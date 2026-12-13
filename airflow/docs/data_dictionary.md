# Dicionário inicial

| Objeto | Grão | Chave / significado |
|---|---|---|
| raw.originals | Um binário original | SHA-256 dos bytes, file_format, byte count e bytea |
| raw.captures | Uma captura de fonte | manifest_id = hash do JSON canónico do manifesto completo |
| stg_eredes_originals | Um binário | Projeção sem interpretação de medições |
| stg_eredes_captures | Uma captura | Data absoluta, contrato, tipo, metadados históricos |
| int_eredes_archive | Uma captura com binário existente | Join por SHA, sem fan-out adicional |
| eredes_archive_inventory | Tipo, contrato e formato | Contagens de capturas/binários e datas extremas |

semantic_status=unvalidated é estado de domínio atual. metadata conserva
integralmente o manifesto recebido, incluindo o antigo semantic_validation.
extracted_at tem offset obrigatório; reference_period é apenas a janela
declarada, não prova medição, unidade, qualidade ou cobertura.
Nenhum CPE, NIF, morada ou dado de contador real consta dos fixtures.

Novas capturas do mesmo binário não o sobrescrevem. Revisões binárias mantêm
ambos os originais. A deduplicação lógica das futuras medições é outro contrato.
IDs, nomes de schemas e relações com tabelas legacy exigem mapa antes do cutover.

Recorder:

| Objeto | Granularidade |
| --- | --- |
| raw.recorder_states | geração + state_id + hash do payload, sem apagar revisões |
| raw.recorder_statistics | geração + tipo + id + hash; horários e curtos distintos |
| stg_recorder_events | evento atual por geração + state_id |
| stg_recorder_statistics | agregado atual por geração + tipo + id |
| int_recorder_events | evento atual com estado original e atributos JSON |
| recorder_archive_inventory | geração + entidade; contagens e extremos observados |

O inventário não demonstra cobertura temporal. Zero e false permanecem valores
originais, e unavailable/unknown não se convertem em zero. Dados SQLite negativos
já arquivados pertencem ao backfill histórico e não são lidos pela projeção live.

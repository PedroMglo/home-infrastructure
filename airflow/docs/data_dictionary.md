# Dicionário de dados sintéticos

raw.energy_readings: uma observação por reading_id; sensor_id é um identificador
sintético, observed_at é UTC e revision é o cursor monotónico de ingestão.
energy_kwh é um valor determinístico de teste, não uma medição real.

staging.stg_energy_readings: mesma granularidade, tipos SQL normalizados.
intermediate.int_energy_intervals: mesma chave, data UTC, incremental delete+insert;
leitura completa é intencional neste exemplo pequeno para suportar correções
históricas sem um cursor SQL prematuro.
marts.energy_daily: uma linha por sensor_id/data UTC, count e soma kWh.

Unique/not_null, não-negatividade e reconciliação total são testes dbt nativos.
Freshness usa o load_id oficial do dlt convertido em timestamp; não o event-time
sintético antigo. Sem dados pessoais; tabelas e Assets são de conformidade.


## Migração do existente

# Dicionário inicial

| Objeto | Grão | Chave / significado |
|---|---|---|
| raw.originals | Um binário original | SHA-256 dos bytes, file_format, byte count e bytea |
| raw.captures | Uma versão de manifesto de fonte | manifest_id = hash do JSON canónico do manifesto completo; source_manifest_path observado |
| stg_eredes_originals | Um binário | Projeção sem interpretação de medições |
| stg_eredes_captures | Uma captura | Data absoluta, contrato, tipo, metadados históricos |
| int_eredes_archive | Uma captura com binário existente | Join por SHA, sem fan-out adicional |
| eredes_archive_inventory | Tipo, contrato e formato | Contagens de capturas/binários e datas extremas |

semantic_status=unvalidated é estado de domínio atual. metadata conserva
integralmente o manifesto recebido, incluindo o antigo semantic_validation.
`source_manifest_path` conserva o caminho físico no arquivo, sem ser acrescentado
ao JSON original; fica nulo em fixtures/importações sem OneDrive. Duas versões
de envelope podem referir os mesmos bytes e conservar manifest_id distintos.
O formato histórico de novembro e o canónico estão documentados em
[reconciliação de manifestos](eredes-manifest-reconciliation.md).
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
| raw.recorder_state_current | geração + state_id → hash mais recentemente observado; merge dlt |
| raw.recorder_statistics_current | geração + tipo + id → hash mais recentemente observado; merge dlt |
| stg_recorder_events | evento atual por geração + state_id |
| stg_recorder_statistics | agregado atual por geração + tipo + id |
| int_recorder_events | evento atual com estado original e atributos JSON |
| recorder_archive_inventory | geração + entidade; contagens e extremos observados |

O inventário não demonstra cobertura temporal. Zero e false permanecem valores
originais, e unavailable/unknown não se convertem em zero. Dados SQLite negativos
já arquivados pertencem ao backfill histórico e não são lidos pela projeção live.


## Consolidação na branch airflow

A identidade administrativa passa a casa-inteligente; os dados de migração
continuam isolados em schemas casa_migration_*. O profile único é casa_inteligente.
Conformidade e migração são selecionadas por tags e nunca partilham a base/dados
reais. As descrições anteriores de hashes, granularidade e revisões são mantidas.

## Histórico IoT congelado

raw.legacy_iot_archive tem grão geração/coleção/tipo/chave/hash. `payload_text`
conserva o JSON PostgreSQL sem conversão numérica em Python; `record_kind=census`
declara a contagem de cada coleção, incluindo as vazias. Revisões nunca substituem
bytes anteriores. `stg_legacy_iot_archive` seleciona uma geração explícita e a
qualidade rejeita alterações sob o mesmo freeze ou coleções incompletas.

As 23 relações tipadas preservam o catálogo, IDs, identidades, localização e
configuração temporais, bindings/capacidades, observações e médias, raw/revisões,
receções Tapo e sessões/revisões de interrupções. Metadados de runs são evidência
histórica, nunca o estado operacional da nova plataforma. Contratos enforced,
tipos e colunas estão em models/legacy_iot.yml; o mapa fonte→modelo está em
tests/integration/legacy_iot_map.json.

As vinte views legacy_iot_* e três modelos int_legacy_* preservam as consultas
existentes do snapshot, sem afirmar continuidade live, cobertura adicional ou
novas funcionalidades. A view de saúde baseada em checkpoints não é portada.
Ver legacy-iot-migration.md para granularidade, limitações, qualidade e operação.

As observações Recorder candidatas (geração/state_id/binding) e os diagnósticos
(evento/binding/motivo) estão desativados por defeito. As referências atuais
preservam o retorno a um hash anterior. Ver [recorder-projection.md](recorder-projection.md).

## Composição nativa e arquivo lexical

Ver [migração](migration-completion.md) e YAML de modelos para o catálogo completo.
`original_rows`: SHA/sheet_name/row_number, raw_values array de strings/null; zero
interpretação de datas, fórmulas ou números. Os três objetos E-REDES vivem em
`acounting.casa_migration_eredes_raw`, separados de `casa_tapo.casa_migration_raw`.
Catálogo: geração/capture_id/collection/kind/key/hash nas revisões; current replace
representa exclusões, census distingue vazio de captura incompleta.
Matter: documento/captured_at/hash e geração/fabric/node/time/hash, com verificação
externa dos serials. Tapo: geração/id/revision, current referencia a revisão atual.
`iot_records`: record_key de domínio, id histórico preservado; `iot_observations`:
record_key/binding, revisão atual, id estável. Sequences são só IDs de dados.
Histórias de propriedades/capacidades: chave do objeto e intervalo [from,to),
sem sobreposição; gaps e valores ausentes não são medições zero.

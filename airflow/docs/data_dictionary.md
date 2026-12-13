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

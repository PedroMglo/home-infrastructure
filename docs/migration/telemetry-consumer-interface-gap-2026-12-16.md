# Interfaces Telemetry → consumidores — 16/12/2026

Inventário das referências declaradas em source() e sources.yml nas versões Git
identificadas no JSON adjacente. Não é um resolvedor SQL, autorização ou prova
de acesso/execução. Preserva variantes históricas e não altera código dos consumidores.

São 32 bindings declarados nos quatro consumidores, para 22 relações únicas upstream.
Telemetry tem 15 interfaces candidatas em dois DPs, default deny e publicação
desativada. Uma correspondência de modelo permite rever a futura projeção local
sem mudar valores/grão; não entrega a projeção nem concede acesso.

| Consumidor | Input físico da baseline | Interface candidata | Estado |
| --- | --- | --- | --- |
| home-electricity | int_iot_recorder_restart_windows | dp_iot_observations.iot_recorder_restart_windows | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | int_legacy_recorder_restart_windows | Pendente no DP iot_observations | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | iot_canonical_observations | dp_iot_observations.iot_canonical_observations | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | legacy_iot_canonical_observations | Pendente no DP iot_observations | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | stg_catalog_iot_channel_sources | dp_iot_device_registry.iot_channel_sources | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | stg_catalog_iot_channels | dp_iot_device_registry.iot_channels | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | stg_catalog_iot_device_models | dp_iot_device_registry.iot_device_models | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | stg_catalog_iot_devices | dp_iot_device_registry.iot_devices | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | stg_iot_observations | dp_iot_observations.iot_observations | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-electricity | stg_iot_tapo_history_receipts | Pendente no DP iot_observations | MISSING_RESTRICTED_RECEIPT_INTERFACE |
| home-electricity | stg_legacy_iot_channel_sources | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | stg_legacy_iot_channels | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | stg_legacy_iot_device_models | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | stg_legacy_iot_devices | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | stg_legacy_iot_observations | Pendente no DP iot_observations | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-electricity | stg_legacy_iot_raw_tapo_history_receipts | Pendente no DP iot_observations | MISSING_RESTRICTED_RECEIPT_INTERFACE |
| home-water | iot_canonical_observations | dp_iot_observations.iot_canonical_observations | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-water | legacy_iot_canonical_observations | Pendente no DP iot_observations | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-climate | iot_canonical_observations | dp_iot_observations.iot_canonical_observations | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-climate | legacy_iot_canonical_observations | Pendente no DP iot_observations | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-climate | stg_catalog_iot_channel_sources | dp_iot_device_registry.iot_channel_sources | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-climate | stg_catalog_iot_device_location_history | dp_iot_device_registry.iot_device_locations | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-climate | stg_catalog_iot_devices | dp_iot_device_registry.iot_devices | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-climate | stg_catalog_iot_locations | dp_iot_device_registry.iot_locations | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-climate | stg_legacy_iot_channel_sources | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-climate | stg_legacy_iot_device_location_history | Pendente no DP iot_observations | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-climate | stg_legacy_iot_devices | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-climate | stg_legacy_iot_locations | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-device-health | iot_device_current_state | dp_iot_device_registry.iot_device_current_state | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-device-health | legacy_iot_device_current_state | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |
| home-device-health | stg_catalog_iot_devices | dp_iot_device_registry.iot_devices | CANDIDATE_INTERFACE_EXISTS_NOT_AUTHORIZED |
| home-device-health | stg_legacy_iot_devices | Pendente no DP iot_device_registry | MISSING_HISTORICAL_PARITY_INTERFACE |

## Decisões e critérios antes da implementação

1. Manter raw/staging/intermediate privados. Os quatro consumidores precisam de
   projeções seletivas em refs dentro da sua própria BD, a partir de dp_* autorizados.
2. Manter as variantes congeladas de paridade. Falta uma interface histórica
   governada; apontar legacy_* a valores atuais destruiria a validade da reconciliação.
3. Eletricidade lê recibos Tapo para a validação já existente de intervalos P410M.
   Rever apenas os campos necessários (modelo, tipo, unidade, resolução, janela,
   métrica, valor, dispositivo e proveniência nativa). Não publicar blobs do arquivo
   ou conceder acesso a schemas privados por conveniência. Isto não habilita nova
   autenticação/recolha P410M ou desenvolvimento E-REDES.
4. Fechar no PoC PostgreSQL #29 a versão da publicação, consistência do snapshot,
   incrementalidade, replay, remoções/tombstones, revogação/ACL e recuperação.
   Preservar SQL/grãos/modelos existentes e validar paridade com valores povoados.
5. Provar publicação estável e validada: uma view candidata sobre intermediates
   mutáveis não garante, por si só, que leitores vejam apenas a última versão
   aprovada quando dbt/raw se alteram ou um teste falha. Os Assets pós-sucesso não
   substituem essa garantia SQL. Qualificar promoção atómica/versionada e acesso
   à última publicação validada antes de abrir o DP a consumidores.
6. Confirmar bindings e isolamento: uma Connection DEV que menciona casa_tapo não
   autoriza ligação à instância PRD. Identificar snapshot/origem DEV autorizada
   preservando IDs/histórico, ou resolver explicitamente a fronteira no processo
   nativo. Não restaurar/copiar dados ou abrir rede com base neste inventário.
7. Só depois de commit/qualidade/alteração relevante emitir Assets físicos coerentes;
   segunda execução sem alteração não deve copiar dados nem executar dbt pesado.
   Os três DPs condicionados não ativam sem cobertura real comprovada.

Rastreio: [Casa #37](https://github.com/PedroMglo/home-infrastructure/issues/37),
[PostgreSQL #29](https://github.com/PedroMglo/PostgresSQL-Manager/issues/29).
Nenhum recurso, dado, grant, serviço, runtime ou deployment alterado por esta análise.

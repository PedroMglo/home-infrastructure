{{ config(enabled=var('enable_iot_composition', false),materialized='view',schema='casa_migration_intermediate',tags=['iot_composition']) }}
WITH monitored AS (
        SELECT ch.device_id,source.id AS channel_source_id
        FROM {{ ref('stg_catalog_iot_channels') }} ch
        JOIN {{ ref('stg_catalog_iot_devices') }} device ON device.id=ch.device_id
        JOIN {{ ref('stg_catalog_iot_device_models') }} model ON model.id=device.model_id AND model.manufacturer='TP-Link'
        JOIN {{ ref('stg_catalog_iot_channel_sources') }} source ON source.channel_id=ch.id
        WHERE source.source_code='ha-home' AND source.canonical
          AND ch.metric_code=CASE
                WHEN model.model IN ('T310','T315') THEN 'humidity'
                WHEN model.model='T300' THEN 'water_leak'
                WHEN model.model='P110' THEN 'active_power'
              END
    ), candidates AS (
        select id from {{ ref('stg_iot_observations') }} where quality='valid'
    )
    SELECT stream.device_id,session.run_id as recorder_run_id,opening.id as unavailable_observation_id,resumed.id as resumed_observation_id,
           opening.observed_at as period_start,resumed.observed_at as period_end
    FROM candidates
    JOIN {{ ref('stg_iot_observations') }} resumed USING (id)
    JOIN monitored stream ON stream.channel_source_id=resumed.channel_source_id
    CROSS JOIN LATERAL (
        SELECT run_id,start,"end"
        FROM {{ ref('stg_iot_recorder_runs') }}
        WHERE start<=resumed.observed_at
        ORDER BY start DESC,run_id DESC LIMIT 1
    ) session
    CROSS JOIN LATERAL (
        SELECT o.id,o.observed_at,o.quality
        FROM {{ ref('stg_iot_observations') }} o
        WHERE o.channel_source_id=resumed.channel_source_id AND o.observed_at>=session.start
          AND (o.observed_at,o.id)<(resumed.observed_at,resumed.id)
        ORDER BY o.observed_at DESC,o.id DESC LIMIT 1
    ) previous
    CROSS JOIN LATERAL (
        SELECT o.observed_at,o.id,o.quality
        FROM {{ ref('stg_iot_observations') }} o
        WHERE o.channel_source_id=resumed.channel_source_id AND o.observed_at>=session.start
          AND (o.observed_at,o.id)<(previous.observed_at,previous.id) AND o.quality<>'unavailable'
        ORDER BY o.observed_at DESC,o.id DESC LIMIT 1
    ) healthy
    CROSS JOIN LATERAL (
        SELECT o.id,o.observed_at
        FROM {{ ref('stg_iot_observations') }} o
        WHERE o.channel_source_id=resumed.channel_source_id AND o.quality='unavailable'
          AND (o.observed_at,o.id)>(healthy.observed_at,healthy.id) AND o.observed_at<resumed.observed_at
        ORDER BY o.observed_at,o.id LIMIT 1
    ) opening
    WHERE previous.quality='unavailable' AND healthy.quality='valid'
      AND (session."end" IS NULL OR resumed.observed_at<session."end")

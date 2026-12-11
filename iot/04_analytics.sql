CREATE VIEW iot_analytics.v_canonical_observations AS
SELECT o.*, d.id AS device_id, d.name AS device_name, m.unit, loc.location_id
FROM iot.observations o JOIN iot.channel_sources src ON src.id=o.channel_source_id
JOIN iot.channels c ON c.id=o.channel_id JOIN iot.devices d ON d.id=c.device_id
JOIN iot.metric_types m ON m.code=o.metric_code
LEFT JOIN iot.device_location_history loc ON loc.device_id=d.id AND loc.valid_during @> o.observed_at
WHERE src.canonical AND src.valid_during @> o.observed_at;

CREATE VIEW iot_analytics.v_device_current_state AS
SELECT d.id AS device_id,d.name AS device_name,c.id AS channel_id,m.code AS metric_code,m.unit,
       latest.observed_at,latest.quality,latest.value_numeric,latest.value_boolean,latest.value_text,
       good.observed_at AS last_valid_at,good.value_numeric AS last_valid_numeric,
       good.value_boolean AS last_valid_boolean,good.value_text AS last_valid_text
FROM iot.channels c JOIN iot.devices d ON d.id=c.device_id JOIN iot.metric_types m ON m.code=c.metric_code
LEFT JOIN LATERAL (
    SELECT o.* FROM iot.observations o JOIN iot.channel_sources s ON s.id=o.channel_source_id
    WHERE o.channel_id=c.id AND s.canonical AND s.valid_during @> o.observed_at
    ORDER BY observed_at DESC,o.id DESC LIMIT 1
) latest ON true
LEFT JOIN LATERAL (
    SELECT o.* FROM iot.observations o JOIN iot.channel_sources s ON s.id=o.channel_source_id
    WHERE o.channel_id=c.id AND o.quality='valid' AND s.canonical AND s.valid_during @> o.observed_at
    ORDER BY observed_at DESC,o.id DESC LIMIT 1
) good ON true;

CREATE VIEW iot_analytics.v_room_environment AS
SELECT s.location_id,l.name AS room,s.device_id,s.device_name,s.channel_id,
       s.metric_code,s.unit,s.observed_at,s.value_numeric,s.quality,s.source_record_id
FROM iot_analytics.v_canonical_observations s
JOIN iot.locations l ON l.id=s.location_id
WHERE s.metric_code IN ('temperature','humidity');

CREATE VIEW iot_analytics.v_environment_segments AS
WITH ordered AS (
    SELECT s.*, lead(s.observed_at) OVER (PARTITION BY s.channel_id ORDER BY s.observed_at,s.id) AS next_at,
           upper(src.valid_during) AS source_until
    FROM iot_analytics.v_canonical_observations s JOIN iot.channel_sources src ON src.id=s.channel_source_id
    WHERE s.metric_code IN ('temperature','humidity')
), bounded AS (
    SELECT s.device_id,s.metric_code,s.unit,s.value_numeric,l.location_id,
           greatest(s.observed_at,lower(l.valid_during)) AS start_at,
           least(s.next_at,s.observed_at+interval '2 hours',upper(l.valid_during),s.source_until) AS end_at
    FROM ordered s JOIN iot.device_location_history l ON l.device_id=s.device_id
       AND l.valid_during && tstzrange(s.observed_at,least(s.next_at,s.observed_at+interval '2 hours'),'[)')
    WHERE s.quality='valid' AND s.next_at IS NOT NULL AND s.next_at>s.observed_at
)
SELECT * FROM bounded WHERE end_at>start_at;

CREATE VIEW iot_analytics.v_environment_hour_segments AS
SELECT s.location_id,s.device_id,s.metric_code,s.unit,g.bucket_start,s.value_numeric,
       extract(epoch FROM least(s.end_at,g.bucket_start+interval '1 hour')-greatest(s.start_at,g.bucket_start)) AS seconds
FROM iot_analytics.v_environment_segments s
CROSS JOIN LATERAL generate_series(date_trunc('hour',s.start_at,'UTC'),date_trunc('hour',s.end_at,'UTC'),
    interval '1 hour','UTC') g(bucket_start)
WHERE s.end_at>g.bucket_start;

CREATE VIEW iot_analytics.v_room_hourly_environment AS
SELECT s.location_id,l.name AS room,s.metric_code,s.unit,s.bucket_start,
       s.bucket_start AT TIME ZONE 'Europe/Lisbon' AS local_hour,
       sum(s.value_numeric*s.seconds)/nullif(sum(s.seconds),0) AS time_weighted_mean,
       sum(s.seconds) AS sensor_seconds,min(s.value_numeric) AS minimum,max(s.value_numeric) AS maximum
FROM iot_analytics.v_environment_hour_segments s JOIN iot.locations l ON l.id=s.location_id
GROUP BY s.location_id,l.name,s.metric_code,s.unit,s.bucket_start;

CREATE VIEW iot_analytics.v_room_daily_environment AS
SELECT s.location_id,l.name AS room,s.metric_code,s.unit,(s.bucket_start AT TIME ZONE 'Europe/Lisbon')::date AS local_day,
       sum(s.value_numeric*s.seconds)/nullif(sum(s.seconds),0) AS time_weighted_mean,
       sum(s.seconds) AS sensor_seconds,min(s.value_numeric) AS minimum,max(s.value_numeric) AS maximum
FROM iot_analytics.v_environment_hour_segments s JOIN iot.locations l ON l.id=s.location_id
GROUP BY s.location_id,l.name,s.metric_code,s.unit,(s.bucket_start AT TIME ZONE 'Europe/Lisbon')::date;

CREATE VIEW iot_analytics.v_energy_counter_deltas AS
WITH reading AS (
    SELECT s.*,count(*) OVER (PARTITION BY channel_id,observed_at) AS time_count
    FROM iot_analytics.v_canonical_observations s
    WHERE s.metric_code IN ('energy_imported_total','energy_exported_total')
), series AS (
    SELECT reading.*,lag(observed_at) OVER w AS start_at,lag(value_numeric) OVER w AS previous_value,
           lag(channel_source_id) OVER w AS previous_source,lag(quality) OVER w AS previous_quality,
           lag(time_count) OVER w AS previous_time_count
    FROM reading
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,id)
), quality AS (
    SELECT series.*,
           CASE WHEN start_at IS NULL THEN 'initial'
                WHEN quality<>'valid' OR previous_quality<>'valid' THEN 'unavailable'
                WHEN previous_source<>channel_source_id THEN 'source_change'
                WHEN observed_at<=start_at OR time_count>1 OR previous_time_count>1 THEN 'same_timestamp'
                WHEN value_numeric<previous_value THEN 'counter_reset'
                WHEN observed_at-start_at>interval '1 hour' THEN 'gap'
                ELSE 'valid' END AS delta_quality
    FROM series
)
SELECT id,channel_id,device_id,metric_code,start_at,observed_at AS end_at,delta_quality,
       CASE WHEN delta_quality='valid' THEN value_numeric-previous_value END AS delta_kwh
FROM quality;

CREATE VIEW iot_analytics.v_energy_consumption_hourly AS
SELECT device_id,metric_code,date_trunc('hour',start_at,'UTC') AS bucket_start,
       date_trunc('hour',start_at,'UTC') AT TIME ZONE 'Europe/Lisbon' AS local_hour,
       sum(delta_kwh) FILTER(WHERE end_at<=date_trunc('hour',start_at,'UTC')+interval '1 hour') AS energy_kwh,
       sum(delta_kwh) FILTER(WHERE end_at>date_trunc('hour',start_at,'UTC')+interval '1 hour') AS unallocated_kwh,
       count(*) FILTER(WHERE delta_quality<>'valid') AS discontinuities
FROM iot_analytics.v_energy_counter_deltas WHERE start_at IS NOT NULL
GROUP BY device_id,metric_code,date_trunc('hour',start_at,'UTC');

CREATE VIEW iot_analytics.v_energy_consumption_daily AS
SELECT device_id,metric_code,(start_at AT TIME ZONE 'Europe/Lisbon')::date AS local_day,
       sum(delta_kwh) FILTER(WHERE end_at<=((start_at AT TIME ZONE 'Europe/Lisbon')::date+1)::timestamp
                               AT TIME ZONE 'Europe/Lisbon') AS energy_kwh,
       sum(delta_kwh) FILTER(WHERE end_at>((start_at AT TIME ZONE 'Europe/Lisbon')::date+1)::timestamp
                               AT TIME ZONE 'Europe/Lisbon') AS unallocated_kwh,
       count(*) FILTER(WHERE delta_quality<>'valid') AS discontinuities
FROM iot_analytics.v_energy_counter_deltas WHERE start_at IS NOT NULL
GROUP BY device_id,metric_code,(start_at AT TIME ZONE 'Europe/Lisbon')::date;

CREATE VIEW iot_analytics.v_device_availability AS
SELECT d.id AS device_id,d.name,s.observed_at,s.quality,s.value_boolean AS reachable,
       s.last_valid_boolean AS last_known_reachable,s.last_valid_at
FROM iot.devices d LEFT JOIN iot_analytics.v_device_current_state s
  ON s.device_id=d.id AND s.metric_code='reachable';

CREATE VIEW iot_analytics.v_water_leak_events AS
WITH series AS (
    SELECT o.*,lag(value_boolean) OVER w AS previous_state,lag(quality) OVER w AS previous_quality
    FROM iot_analytics.v_canonical_observations o WHERE metric_code='water_leak'
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,id)
)
SELECT device_id,device_name,location_id,observed_at,previous_state,previous_quality,source_record_id
FROM series WHERE quality='valid' AND value_boolean AND previous_state IS DISTINCT FROM true;

CREATE VIEW iot_analytics.v_dehumidifier_sessions AS
WITH series AS (
    SELECT o.*,lag(value_boolean) OVER w AS previous_state,lag(quality) OVER w AS previous_quality
    FROM iot_analytics.v_canonical_observations o JOIN iot.devices d ON d.id=o.device_id
    WHERE d.usage_role='dehumidifier_control' AND o.metric_code='switch_state'
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,o.id)
), transitions AS (
    SELECT series.*,lead(observed_at) OVER w AS end_at,lead(quality) OVER w AS end_quality
    FROM series WHERE (quality,value_boolean) IS DISTINCT FROM (previous_quality,previous_state)
    WINDOW w AS (PARTITION BY channel_id ORDER BY observed_at,id)
)
SELECT t.device_id,t.observed_at AS relay_on_at,t.end_at,t.end_quality,
       p.power_samples,p.samples_above_2_w,p.maximum_w
FROM transitions t
LEFT JOIN LATERAL (
    SELECT count(*) AS power_samples,count(*) FILTER (WHERE value_numeric>2) AS samples_above_2_w,
           max(value_numeric) AS maximum_w
    FROM iot_analytics.v_canonical_observations m WHERE m.device_id=t.device_id AND m.metric_code='active_power'
       AND m.quality='valid' AND m.observed_at>=t.observed_at AND (t.end_at IS NULL OR m.observed_at<t.end_at)
) p ON true
WHERE t.quality='valid' AND t.value_boolean;

CREATE VIEW iot_analytics.v_environment_pairs AS
SELECT t.device_id,t.location_id,t.observed_at,t.value_numeric AS temperature_celsius,
       r.value_numeric AS humidity_pct,r.observed_at AS humidity_at,
       ln(r.value_numeric/100)+17.625*t.value_numeric/(243.04+t.value_numeric) AS gamma
FROM iot_analytics.v_canonical_observations t
CROSS JOIN LATERAL (
    SELECT h.quality,h.value_numeric,h.observed_at
    FROM iot_analytics.v_canonical_observations h
    WHERE h.device_id=t.device_id AND h.location_id=t.location_id AND h.metric_code='humidity'
      AND h.observed_at BETWEEN t.observed_at-interval '10 minutes' AND t.observed_at
    ORDER BY h.observed_at DESC,h.id DESC LIMIT 1
) r
WHERE t.metric_code='temperature' AND t.quality='valid' AND t.value_numeric BETWEEN -40 AND 50
  AND r.quality='valid' AND r.value_numeric>0;

CREATE VIEW iot_analytics.v_room_dew_point AS
SELECT device_id,location_id,observed_at,temperature_celsius,humidity_pct,humidity_at,
       243.04*gamma/(17.625-gamma) AS dew_point_celsius
FROM iot_analytics.v_environment_pairs;

CREATE VIEW iot_analytics.v_room_absolute_humidity AS
SELECT device_id,location_id,observed_at,temperature_celsius,humidity_pct,humidity_at,
       216.7*6.1094*exp(gamma)/(273.15+temperature_celsius) AS grams_per_cubic_metre
FROM iot_analytics.v_environment_pairs;

CREATE VIEW iot_analytics.v_ingestion_health AS
SELECT c.name,c.high_watermark,c.processed_at,c.gap_possible,
       clock_timestamp()-c.processed_at AS since_checkpoint,r.status,r.inserted,r.detail,
       latest.started_at AS last_attempt_at,latest.status AS last_attempt_status,latest.detail AS last_attempt_detail
FROM iot_raw.checkpoints c LEFT JOIN iot_raw.ingestion_runs r ON r.id=c.run_id
LEFT JOIN LATERAL (
    SELECT j.started_at,j.status,j.detail FROM iot_raw.ingestion_runs j
    WHERE j.source_code=r.source_code AND j.operation IN ('poll','snapshot','scheduled')
    ORDER BY j.id DESC LIMIT 1
) latest ON true;

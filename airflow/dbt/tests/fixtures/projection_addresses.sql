select id::bigint,source_code::text,technical_key::text,technical_key::text as ha_entity_id,
null::text as ha_unique_id,null::text as matter_fabric,null::bigint as matter_node,
null::integer as matter_endpoint,null::bigint as matter_cluster,null::bigint as matter_attribute
from (values
('1','ha-home','sensor.power'),
('2','ha-home','sensor.humidity'),
('3','ha-home','binary_sensor.leak'),
('4','ha-home','sensor.startup'),
('5','ha-home','sensor.text'),
('6','ha-home','sensor.energy'),
('7','ha-home','sensor.scaled'),
('8','ha-home','sensor.boundary'),
('9','ha-home','sensor.orphan'),
('10','ha-home','sensor.ambiguous'),
('11','ha-home','sensor.missing_metric'),
('12','matter-home','sensor.power')
) as t(id,source_code,technical_key)

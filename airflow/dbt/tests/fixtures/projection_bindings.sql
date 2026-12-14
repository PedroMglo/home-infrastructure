select id::bigint,channel_id::bigint,address_id::bigint,source_code::text,valid_during::tstzrange,
raw_unit::text,factor::numeric,conversion::text,canonical::boolean
from (values
('101','1','1','ha-home','[2026-01-01 00:00:00+00,)','W','1','identity',true),
('201','2','2','ha-home','[2026-01-01 00:00:00+00,)','%','1','identity',true),
('301','3','3','ha-home','[2026-01-01 00:00:00+00,)',null,'1','identity',true),
('401','4','4','ha-home','[2026-01-01 00:00:00+00,)',null,'1','enum',true),
('501','5','5','ha-home','[2026-01-01 00:00:00+00,)',null,'1','identity',false),
('601','6','6','ha-home','[2026-01-01 00:00:00+00,)',null,'0.000001','energy',true),
('701','7','7','ha-home','[2026-01-01 00:00:00+00,)','centi_C','0.01','scaled',true),
('801','8','8','ha-home','[2026-01-01 00:00:00+00,2026-01-03 00:00:00+00)','W','1','identity',true),
('802','9','8','ha-home','[2026-01-03 00:00:00+00,)','W','1','identity',true),
('1001','10','10','ha-home','(,)','W','1','identity',true),
('1002','11','10','ha-home','(,)','W','1','identity',true),
('1101','999','11','ha-home','(,)','W','1','identity',true)
) as t(id,channel_id,address_id,source_code,valid_during,raw_unit,factor,conversion,canonical)

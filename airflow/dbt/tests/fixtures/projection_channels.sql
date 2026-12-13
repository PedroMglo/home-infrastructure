select id::bigint,device_id::bigint,metric_code::text,label::text from (values
('1','1','active_power','primary'),
('2','1','humidity','primary'),
('3','1','water_leak','primary'),
('4','1','startup_behavior','primary'),
('5','1','firmware_version','primary'),
('6','1','energy_imported_period','primary'),
('7','1','temperature','primary'),
('8','1','active_power','primary'),
('9','2','active_power','primary'),
('10','2','active_power','primary'),
('11','2','active_power','primary')
) as t(id,device_id,metric_code,label)

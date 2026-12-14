select code::text,code::text as description,value_kind::text,unit::text,aggregation::text,minimum::numeric,maximum::numeric from (values
('active_power','numeric','W','gauge',null,null),
('humidity','numeric','%','gauge','0','100'),
('water_leak','boolean',null,'state',null,null),
('startup_behavior','text',null,'state',null,null),
('firmware_version','text',null,'state',null,null),
('energy_imported_period','numeric','kWh','interval','0',null),
('temperature','numeric','°C','gauge','-273.15',null)
) as t(code,value_kind,unit,aggregation,minimum,maximum)

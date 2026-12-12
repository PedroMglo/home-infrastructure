INSERT INTO iot.metric_types (code, description, value_kind, unit, aggregation, minimum, maximum) VALUES
('energy_imported_today','Energia importada acumulada desde o início do dia na fonte','numeric','kWh','counter',0,NULL),
('energy_imported_month_to_date','Energia importada acumulada desde o início do mês na fonte','numeric','kWh','counter',0,NULL),
('signal_level','Nível ordinal de sinal comunicado pela fonte','numeric',NULL,'gauge',0,NULL),
('vendor_cloud_connected','Ligação do dispositivo ao serviço do fabricante','boolean',NULL,'state',NULL,NULL),
('overload_detected','Sobrecarga detetada pelo dispositivo','boolean',NULL,'state',NULL,NULL)
ON CONFLICT (code) DO NOTHING;

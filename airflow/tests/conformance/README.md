# Referência sintética preservada

Este DAG e os seus dois contratos PostgreSQL são exclusivos da referência
sintética. Permanecem fora da descoberta de DAGs/contratos de produção: não
pedir acesso à base conformance num worker PRD. O teste `check_recorder.py` faz
o parsing explícito da referência e confirma o opt-in e os gates nativos.

A versão conformance já admitida continua fixada em `9fd4c10` no manager até ao
cutover revisto. Mover estas fontes não altera esse bundle, dados, credenciais
ou histórico. O projeto de produção contém nove DAGs e quinze contratos;
não inclui as Connections `casa_inteligente_test_raw`/`test_dbt`.

Não copiar estes contratos para produção para satisfazer um gate. Uma futura
execução de conformidade precisa de projeto/recursos e autorização próprios,
sem secrets reais ou disparar consumidores. O pipeline continua desativado por
defeito e exige environment conformance no seu corpo de task.

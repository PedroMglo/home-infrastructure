# Histórico IoT: migração e paridade

Este incremento preserva o catálogo, identidades, períodos, observações, revisões
e histórico Tapo já desenvolvidos. Os testes usam apenas dados sintéticos; não
houve leitura de dados reais, grants ou deployment.

## Fonte e recuperação

`scripts/sql/002_legacy_iot_export.proposed.sql` é uma proposta administrativa,
não uma task de instalação. O administrador revê a origem, freeze e backups antes
de criar `iot_raw.migration_legacy_iot`. A Connection pedida é
`casa_inteligente_legacy_iot_read`; o role só lê essa view, sem tabelas-base,
controlo da VM ou dispositivos. LOGIN e credenciais dependem do manager.

A view enumera as colunas de 23 relações. Novas colunas não são exportadas
automaticamente. Um SELECT observa o mesmo snapshot MVCC para dados e contagens;
uma linha census por relação distingue vazio de extração incompleta. Sessão UTC.
JSON textual PostgreSQL preserva numéricos e ranges sem round-trip por floats.

dlt usa a fonte SQL oficial, contratos de schema e merge insert-only por
geração/coleção/tipo/chave/hash. Não existe tabela própria de checkpoints. A
identidade de pipeline é estável por freeze e o estado recupera-se do destino.
Não eliminar working directories com packages pendentes em produção.

É uma carga integral de uma baseline congelada, sem inventar cursores para
catálogos sem update cursor fiável. Alterar a mesma geração conserva as revisões
raw e falha o teste de imutabilidade. Eliminações na origem também não se tornam
remoções silenciosas: census/freeze detetam divergências. Uma nova baseline
revista usa outra geração; as anteriores permanecem. Rollback de código não
recua dados, schemas ou estado. Não apagar raw para corrigir um freeze inválido.

## Modelação e qualidade

47 modelos com `source()`/`ref()`: um arquivo preparado, 23 relações tipadas,
três projeções de reconciliação e vinte views analíticas. Mapa fonte→modelo em
`tests/integration/legacy_iot_map.json`, com o SHA do oráculo histórico.
IDs, precisão, associações temporais e intervalos semiabertos são preservados.

As 23 relações tipadas têm contratos dbt enforced, quoting e tipos PostgreSQL
explícitos, chaves não nulas e índices nativos dbt-postgres. Materializar staging
evita reanalisar JSON em cada join. Os marts preservam precedência live sobre
médias Tapo, zero/false, qualidades, resets, timestamps ambíguos, limites de
cobertura e energia não atribuível. Não se arredondam escalas.

São 53 data tests: census, SHA, freeze imutável, chaves, relações (30 foreign
keys) e sobreposição temporal. A antiga view de saúde baseada em checkpoints
não é portada: a nova operação usa Airflow/dlt nativos. Schemas isolados:
`casa_migration_staging`, `casa_migration_intermediate`, `casa_migration_marts`.

## Operação e evidência

`casa-inteligente.iot.archive_legacy` carrega raw; `build_legacy_models` executa
`dbt build --select tag:legacy_iot`, com a var `legacy_freeze_id` explícita.
`casa_inteligente_runtime.legacy_freeze_id` é configuração central, não permissão.
Ambos são manuais, pausados e opt-in; exigem production autorizado, enquanto o
manifesto continua conformance. Artefactos dbt são isolados por run/task/tentativa.
Falha de dbt propaga-se para a task e impede o Asset final. O Asset raw identifica
carga concluída; não afirma aceite semântico da baseline.

Ver `legacy-iot-validation-2026-12-13.json`. Em PostgreSQL sintético:

- 23 tabelas e 23 views comparadas por EXCEPT ALL em ambas as direções: zero diferenças.
- 47 modelos e 53 testes passam; os 23 contratos tipados são efetivamente enforced.
- Replay e restauro dlt sem duplicações, com loader sem CREATE global.
- Geração alterada e coleção ausente produzem falha dbt e skips adequados.
- Chegada tardia ganha precedência sem apagar a média histórica; 30 casas
  decimais são preservadas de SQL até aos marts.
- Novos campos não escapam pela exportação; escritas cruzadas são negadas.
- Seis DAGs passam parsing com policies reais e ficam pending sem aprovações.
  Quatro testes de corpo de task usam mocks; não são DAG runs reais.

## Gates restantes

Onze contratos aguardam o fluxo de aprovação/provisionamento. Restam freeze e
backup independente da origem real, paridade e desempenho com dados reais,
identidade e continuidade live, geração contínua de observações/janelas, lineage,
alertas, DR e cutover. `legacy_iot_*` representa a baseline histórica, sem afirmar
continuidade live. A referência sintética permanece isolada; E-REDES mantém o
âmbito funcional existente.

O manager #21, aprovado pelo proprietário, prepara suporte geral aos providers
oficiais. Não autoriza recursos nem exige conector próprio por tecnologia.
A limpeza legacy exige inventário e autorização concretos. O DAG de arquivo é
temporário de migração: não deve tornar-se um poller do legacy após a retirada.

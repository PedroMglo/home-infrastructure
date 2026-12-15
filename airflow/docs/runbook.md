# Operação e desenvolvimento

A branch de deployment é `airflow`; projeto `casa-inteligente`. main/dev e a VM
operacional não são alterados por esta integração. O manager gere contratos,
autorizações, runtimes, Connections, Pools e promoção por SHA imutável.

O arquivo histórico tem um procedimento próprio em
[legacy-iot-migration.md](legacy-iot-migration.md): export SQL revisto, geração
congelada explícita, carga dlt e build dbt com census/imutabilidade. São onze
contratos de recursos; não aplicar as propostas SQL por um DAG ou para contornar
a aprovação. O suporte geral de outros providers é acompanhado no manager #21.

## Validações

- Hooks existentes: Gitleaks, compilação, Ruff, testes unitários e proteção contra
  inclusão de dados privados. Manter assinatura SSH/YubiKey.
- Validar pelo Project Contract atual do manager e descobrir os contratos em
  airflow/contracts/. O consumidor não escreve estado VERIFIED nem aprova pedidos.
- Parsing em container isolado sem rede ou secrets de produção. O ensaio
  tests/dags/check_recorder.py carrega as policies públicas atuais do manager com
  índice de requisitos local; todos os recursos ficam pending por ausência de
  aprovações. É um ensaio, não autorização nem deployment.
- Fixtures PostgreSQL exclusivamente sintéticas, container ID/owner/network=none
  verificados. Não copiar dados reais para testes. Artefactos ficam fora do Git.

## Referência sintética

`execute_conformance=false` por defeito, ambiente central conformance obrigatório.
As tasks dbt run/test/freshness selecionam tag:conformance, preservando a referência
sem tentar construir os modelos de migração. Pipeline/dados/credenciais/Assets
sintéticos permanecem exclusivos de teste. Datas e resultados são determinísticos.

## Migração

Estado e procedimentos atuais: [candidato completo](migration-completion.md).
O teste do gate agora cobre dez DAGs. A plataforma fornece também gerações
revistas catalog_generation/matter_generation/tapo_generation, legacy_freeze_id e
legacy_recorder_generation/legacy_matter_generation/legacy_tapo_generation.
Não inferir gerações de nomes. A ingestão E-REDES requer `eredes_raw_schema`,
onedrive_config, onedrive_client_id e rclone_binary, todos autorizados centralmente.
Esses metadados não contêm os tokens nem aprovam permissões.
Aplicação dedicada de leitura e consentimento inicial:
[OneDrive OAuth](onedrive-ingestion-oauth.md). O coletor cloud conserva a sua
aplicação de escrita AppFolder; não reutilizar o seu perfil na ingestão.

Os DAGs reais exigem `execute_migration=true` e configuração central production.
O manifesto ainda é conformance; a mudança de ambiente/deployment exige revisão
separada e todos os gates aplicáveis. Nenhum schedule real foi ativado.

A Variable existente `casa_inteligente_runtime` fornece dlt_python, dbt_binary,
artifact_root, state_dir e environment. A referência de conformidade mantém
dbt_profiles. Os builds de migração usam agora o profile nativo da tentativa,
ligado à Connection: ver [destinos físicos e profiles](production-target-binding.md).
A migração precisa também
de source_generation e raw_schema=casa_migration_raw. Não resolver Variables ou
Connections durante parsing. Credenciais só por SDK/Secrets Backend; stdin para
o processo dlt e DBT_ENV_SECRET_CASA_PASSWORD para o dbt, sem argv/XCom/Git/logs.

Profile dbt `casa_inteligente`: a configuração central escolhe a base e target
adequados ao ambiente. Os modelos da migração pedem schemas explícitos
casa_migration_staging/intermediate/marts; a macro de schema original é preservada.
CASA_MIGRATION_RAW_SCHEMA define a fonte raw na execução, com default apenas para
permitir parsing; esse default não aprova nem cria a fonte.

Proposta administrativa PostgreSQL em scripts/sql/001_recorder_roles.proposed.sql:
roles/grants/schemas não foram aplicados. Depois de carga aprovada, o administrador
concede ao dbt SELECT apenas nas tabelas necessárias. Nunca usar superuser normal.
A antiga namespace SQL casa_migration_* permanece isolada e é declarada nos pedidos;
as Connections pertencem ao namespace administrativo casa_inteligente_*.

## Runtime e recuperação

requirements.lock é a única resolução do dlt do projeto, incluindo OpenLineage.
Airflow e dbt têm os ambientes do manager. A receita scripts/Containerfile.runtime
herda o runtime existente verificado por hash e instala apenas wheels com hashes.
A imagem candidata e os layers-base são verificados antes de pedir aprovação.
Não instalar dependências durante parsing/tasks nem substituir workers ativos.

dlt mantém identidade estável, recuperação oficial do destino e um único writer
pelo Pool. Não eliminar working_dir com packages pendentes. Replay/reconciliação
preservam revisões; regressão de IDs exige revisão da geração. Rollback de código
não recua dados, schemas ou checkpoints. A branch airflow-migration e os dois
históricos anteriores ficam preservados para revisão/rollback, sem force-push.

Lineage efetivo, alertas reais, identidade HA, histórico/marts de negócio, cargas
reais, reconciliação e cutover não são declarados concluídos por esta integração.
E-REDES migra apenas o existente: ver docs/migration-boundary.md.

## Governação dos pedidos

Dependências da plataforma usam os contratos obrigatórios e o fluxo nativo do
manager. Só o manager gera issues canónicos a partir do commit publicado.
Qualquer issue de outro tipo no manager passa primeiro pelo proprietário.
Não substituir o fluxo por issues narrativos nem por aprovações do agente.

## Gate antes da execução

Todos os DAGs usam o callback pre_execute já fornecido pelo manager, além da
Pool pending e das policies. O TaskRunner nativo chama o callback do construtor
antes de executar o corpo da task. O teste de configuração pública e do handler
rejeita aprovações ausentes nos seis DAGs; não substitui o ensaio real de queued
tasks, expiração/revogação e worker autorizado. Ver execution-gate-validation-2026-12-13.json.

## Revisões e projeção Recorder

Ver [recorder-projection.md](recorder-projection.md): bootstrap das referências
atuais por reconciliação, recuperação e rollback. A projeção de observações
permanece desativada por defeito e fora dos selectors dos DAGs existentes.

## Qualificação DEV em preparação

Ver [plano DEV](development-qualification-plan.md) para registo, isolamento,
produtores e sequência nativa. O incremento de artefactos preserva o LoadInfo
oficial por DAG/run/task/tentativa e usa o diretório de pipeline nativo na raiz
de estado do ambiente. [Evidência isolada](native-load-artifacts-validation-2026-12-15.json)
cobre PostgreSQL real descartável, jobs/pacotes, replay/recuperação e testes de
isolamento de ficheiros; não substitui runs DEV observados pelo manager.

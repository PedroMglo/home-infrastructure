# Arquitetura e identidade do projeto

Origem canónica: branch órfã `airflow`, independente de main/dev. A integração
preserva no histórico os dois pais: referência sintética 4b5c273 e migração
e95f06d. Projeto único `casa-inteligente`, segundo os contratos do manager.

Responsabilidades: Airflow 3 orquestra; dlt usa fontes/estado/cargas oficiais;
dbt gere SQL, qualidade e dependências entre modelos; PostgreSQL armazena;
OpenLineage/Marquez e Airflow-Management pertencem à plataforma central.
Sem dependências executáveis PIF. Metadados históricos PIF são preservados.

## Candidato atual

Ver [migração completa](migration-completion.md) para os dez DAGs, runtime v2,
16 contratos e evidência atual. As secções abaixo registam a baseline histórica
anterior, sem conceder autorização de produção. E-REDES preserva o coletor cloud
GitHub e migra apenas o downstream, por exceção expressa do proprietário.

## Conformidade e migração

O manifesto conserva o ambiente conformance e a criticidade low até promoção
explícita. O DAG `casa-inteligente.energy.conformance` continua sintético,
manual e opt-in. Seleciona apenas os modelos/testes com tag conformance.

Os cinco DAGs `casa-inteligente.iot.{ingest_recorder,reconcile_recorder,
build_models,archive_legacy,build_legacy_models}` permanecem manuais, pausados e opt-in. Exigem environment
production na configuração central do runtime. Esta verificação protege
contra erro operacional; autorização de acesso/deployment pertence ao manager.
A promoção futura deve atualizar ambiente/criticidade/configuração por revisão.

A fonte SQL oficial dlt lê as duas vistas Recorder existentes. O cursor nativo
por state_id é complementado por reconciliação do intervalo retido, recuperando
commits abaixo do maior ID e revisões posteriores. Os agregados reconciliam
revisões porque não têm cursor de atualização fiável. Raw conserva geração,
evento/hash e payload; regressão do maior ID falha sem reset automático.
A identidade HA, recuperação e paridade real continuam gates antes da ativação.

O Pool dlt existente tem um slot e é partilhado pelos fluxos que usam a mesma
pipeline. Working directories, artefactos e credenciais são isolados por âmbito;
a referência sintética não partilha dados com a migração de produção.

O projeto dbt/profile existente `casa_inteligente` é preservado. Os modelos de
conformidade mantêm schemas raw/staging/intermediate/marts na sua base de teste.
Os dez modelos de migração pedem schemas casa_migration_staging/intermediate/
marts explicitamente, pela configuração nativa dos modelos e macro já existente.
`available` no Recorder é disponibilidade da origem, não validade da medição.
As facts/marts IoT de negócio ainda não foram substituídas por este incremento.

## Recursos e limites

Onze contratos: seis Connections (duas de teste e quatro propostas de migração),
um runtime, dois recursos/pools e dois acessos a volumes existentes. A rede dos
endpoints PostgreSQL é derivada das Connections pelo manager, sem pedido de rede
duplicado. Nenhum contrato aprova recursos ou guarda valores de secrets.

O runtime candidato reutiliza os layers da imagem existente e acrescenta as
dependências SQL dlt mantendo OpenLineage e os pins da referência. Só a imagem
foi construída/testada; não foi instalada num serviço em execução. Auditoria,
autorização, runtime binding e deployment permanecem no fluxo do manager.

Os artefactos de validação anteriores à integração permanecem como evidência
histórica; os seus IDs de projeto/branch descrevem as revisões em que correram.
A validação desta consolidação é registada separadamente. Storage: fontes e
worktree internos T1; fixtures/outputs T2 da tarefa, retidos para revisão.

## Candidato de observações Recorder

As referências raw atuais usam transformers/merge oficiais dlt, preservando o
histórico insert-only mesmo quando um valor regressa a uma revisão anterior.
Três views dbt candidatas fazem associação temporal, conversão e diagnósticos,
desativadas por defeito. O arquivo histórico continua separado. Ver
[recorder-projection.md](recorder-projection.md) para evidência e limites antes da ativação.

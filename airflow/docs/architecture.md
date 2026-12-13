# Arquitetura e fronteiras

Owner do deployment/contrato/runtimes: Airflow-Management, em construção.
Owner de lógica e dados Casa: este repositório, branch órfã airflow-migration.
Owner do host e configuração global: sysworkspace com fontes e commit.

Destino: um Airflow, dlt para ingestão/estado, dbt para SQL/qualidade,
PostgreSQL privado e OpenLineage/Marquez centrais. Integração lineage ainda
pendente; não foi criada outra stack nem um segundo orquestrador.

Incremento atual:
manifesto + bytes revistos → admissão → dlt originals/captures
→ dbt staging → archive join → inventário.
Os modelos são views e não alteram a raw. O nome físico das camadas será
aprovado pelo manager; nesta fase não se sobrepõe um schema operacional.

Zero dependências executáveis PIF. Metadados históricos podem mencionar a
plataforma antiga; mantê-los intactos é necessário à auditabilidade.
Não somar inventário de ficheiros como consumo nem interpretar mês pedido
como cobertura. monthly_power/landing3 permanecem excluídos.

Branch nova autorizada pelo proprietário em 13-12-2026; substitui a indicação
de desenvolver migração na airflow existente. Não alterar essa branch ou
as branches operacionais. Estrutura e contratos seguem o manager, sem copiar
a referência sintética em construção.

Storage: fontes/lock/worktree internos T1, locked até revisão de rollback.
Fixtures sintéticos, estado de ensaio e artefactos dbt são T2 ignorados.
Dados reais, backups e originais são preservados; nenhuma limpeza é aplicada.

Recorder implementado para ensaio: as vistas autorizadas existentes
`iot_raw.recorder_states` e `iot_raw.recorder_statistics` alimentam a fonte SQL
oficial dlt. A primeira usa cursor nativo por state_id e reconciliação do
intervalo retido; os agregados reconciliam revisões porque não têm cursor de
atualização fiável. Raw conserva geração/evento/hash e payload JSON inteiro.

Uma regressão do maior ID falha a carga incremental e exige revisão da geração;
não há reset automático. A geração aprovada faz parte da identidade estável da
pipeline. As duas variantes partilham o Pool dlt com um slot. A identidade das
entidades e o mapeamento canónico existente ainda têm gates próprios.

Seis modelos dbt preservam revisões, selecionam a versão atual e expõem um
inventário Recorder. Não substituem ainda as facts/marts IoT existentes.
`available` descreve o estado recebido, sem certificar valor/unidade de negócio.

A pasta `contracts/` contém os nove pedidos segundo os schemas atuais do
manager; não contém autorizações, passwords ou estado VERIFIED. O SQL proposto
em scripts/sql é revisão administrativa; não é executado por tasks.

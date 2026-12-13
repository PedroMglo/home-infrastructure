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

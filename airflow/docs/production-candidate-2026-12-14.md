# Candidato de produção — 14/12/2026

A inscrição production foi publicada pelo PR manager #214, autorizado pelo
proprietário. A política do manager #217 vincula a aceitação de risco ao contrato
exato `a54a88b6…`; não é necessário corrigir as vulnerabilidades nesta migração.
O PR #219 propõe os bindings administrativos dos recursos: worker dedicado,
volumes PRD distintos, referências públicas das seis Connections e perfil dbt
de negócio. Não contém secrets, grants de recursos ou manifesto PRD habilitado.

## Código e permissões

`airflow/project.yml` passa a pedir production, para a promoção via main prevista
no Deployment Contract v1. Código novo continua na branch airflow; não houve
merge em main/default-branch, deployment ou execução de DAGs de negócio.

São nove DAGs, todos manuais, pausados e opt-in, e quinze contratos. A referência
sintética e as duas Connections de teste estão em `tests/conformance/`, fora
da descoberta de produção. A versão conformance já admitida permanece no SHA
antigo e não é alterada por estas fontes. Preservam-se os seus dados/artefactos.

O worker pedido tem 2 CPU, 2048 MiB e uma task em execução, para impedir builds
dbt concorrentes sobre os mesmos schemas. O dlt mantém o seu Pool single-writer.
Não há locks de negócio, runners ou schedulers adicionais.

O manager fornece só a configuração administrativa de runtime. Schemas físicos
são constantes do consumidor, coerentes com Assets/Connections; gerações e
freeze IDs entram por Params oficiais dos DAGs. Com execução opt-in, um ID
ausente/inválido falha antes de resolver credenciais. A compatibilidade com
valores antigos de runtime é apenas transitória; não pedir ao manager lógica
de pipeline. O rclone é localizado relativamente ao venv autorizado, sem um
path do anfitrião. Perfil OAuth e client ID seguem o contrato dedicado existente.

## Qualificação real concluída

O [recibo](recovered-history-qualification-2026-12-14.json) qualifica uma cópia
restaurada do backup histórico, em rede none e com roles normais:

- 102 164 linhas, incluindo census, carregadas e reexecutadas duas vezes sem
  duplicação; recuperação de estado dlt a partir do destino com diretórios
  de trabalho descartáveis.
- 47 modelos e 53 testes dbt PASS; 23 tabelas e 23 vistas comparadas por
  EXCEPT ALL em ambas as direções, sem diferenças ou remoção de campos.
- `recorder_runs.created`, omitido no candidato anterior, preservado. Duas
  provas SQL sintéticas da variante antiga sem a coluna: null explícito.
  A admissão recusa o export antigo que omitia a chave por completo.
- Post-hooks dbt nativos executam ANALYZE nas 24 tabelas materializadas. A
  consulta que antes excedia 120 s passa após reconstrução, sem ANALYZE manual
  adicional. As CTEs materializadas evitam recalcular os dois lados da prova.

O primeiro cluster descartável encheu o tmpfs de 1 GiB; o teste foi repetido
num volume interno novo com isolamento igual. Não houve falha, restauro ou
alteração de dados nas bases ativas. Não é uma medição de RTO do serviço.

## Export preparado e ativação ainda necessária

A definição revista está em `scripts/sql/002_legacy_iot_export.proposed.sql`.
Para uma origem já preparada, reaplicar apenas o bloco CREATE VIEW como
CREATE OR REPLACE VIEW numa transação com timeouts e baseline privado da
definição/ACL. Não recriar roles ou dados. O resultado externo continua a ter
quatro colunas text; `created` é acrescentado ao JSON de recorder_runs e será
null quando a coluna física não existir. Uma geração congelada anterior não
deve ser reutilizada para esse export revisto.

A atualização foi aplicada à vista ativa em 14/12/2026 às 19:44 UTC, depois da
qualificação. A definição anterior coincidiu com o SQL versionado; owner, ACL,
security barrier e as quatro colunas text foram preservados. Verificação da
chave `created` aprovada, sem escrita em tabelas, alterações de roles/grants ou
ingestão de produção. Definição anterior e SQL de rollback guardados privadamente.
Ver [recibo sanitizado](source-export-upgrade-2026-12-14.json). O recibo anterior
do histórico descreve o momento da qualificação, antes desta atualização.

Após publicar/aprovar a main, executar Request Deployment production no manager:
gera os oito campos e o issue/PR nativos. Recursos/decisões conformance não se
transferem. Provisionar as quinze capacidades e a exceção pelo fluxo nativo,
verificando credenciais, rede, volumes, worker e hashes efetivos.

As seis identidades de migração foram preparadas em conformance para verificação;
a entrega em PRD não pode deixar dois consumidores ativos com os mesmos secrets.
O cutover deve drenar/desativar o bundle conformance e retirar esses acessos do
seu backend, rodar/entregar as credenciais no âmbito PRD e comprovar a rejeição
dos acessos antigos antes da primeira carga real. Preservar a referência
sintética e dados/backups; não eliminar ou revogar recursos alheios à lista
concreta revista. Não copiar silenciosamente o backend DEV para PRD.

Permanecem por provar interfaces live HA/Matter/Tapo, cargas e reconciliação
atuais, recebimento de lineage/alertas, continuidade, desempenho de produção,
recuperação integral, rollback e aceite dos consumidores. O coletor E-REDES
cloud e a VM mantêm a operação existente. A fonte main deve ser promovida por
PR revisto, preservando ambos os históricos e os workflows cloud. Só após o
cutover aceite se retira o legacy e se executam eliminações concretamente
autorizadas; este candidato não certifica a conclusão da migração.

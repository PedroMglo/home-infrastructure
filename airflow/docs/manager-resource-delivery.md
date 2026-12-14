# Estado dos recursos da Casa no fluxo nativo

Este documento regista o estado observado do consumidor. Os pedidos de recursos
usam os contratos existentes em `airflow/contracts/`, os respetivos issues/PRs
nativos e código protegido do manager.
Repositório `PedroMglo/home-infrastructure`, branch autorizada `airflow`.
Código candidato: `9fd4c10f0ba22c9ae174a634e1177b8b3f438d4e`.
Proposta de deployment no formato nativo: `deployment-contract-v1.proposed.json`,
sem aplicação nem autorização de produção.

Este documento é apenas um relatório de estado. Não requer encaminhamento manual
nem cria uma etapa operacional para o proprietário: pedidos, decisões,
provisionamento e provas acompanham-se nos issues/PRs nativos.

## Deployment efetivo — 14/12

Run nativa `49341089227` SUCCESS, manager `9ab4222`: Casa `9fd4c10`, runtime v2,
conformance, dez DAGs pausados, zero runs ativos e nenhum projeto diferido.
Revalidados os 17 contratos do consumidor e a exceção v2 contra os hashes e a
identidade do worker efetivo; todos com status nativo VERIFIED.

Perfil OAuth dedicado entregue em 0700/0600, mas refresh **não comprovado**:
timeouts persistem após reconciliação nativa. Um teste sem credenciais confirmou
indisponibilidade do endpoint público Microsoft; o worker resolveu oito IPs e
nenhum estava na ACL. O pedido já aprovado
[#46](https://github.com/PedroMglo/Airflow-Management/issues/46#issuecomment-7708228720)
foi reaberto para entrega funcional, sem alterar o contrato nem repetir aprovação.
Não tratar o status dos controlos como prova de conectividade OAuth permanente.

[Recibo atual](conformance-delivery-2026-12-14.json). Sem dados reais, execução de
DAGs de negócio, produção ou alteração do coletor E-REDES cloud. A janela sem
merges deixou de ser o bloqueio desta entrega; o deployment foi concluído pela
sessão da plataforma. As observações seguintes são históricas.

## Estado após a correção integrada — 14/12

O PR manager #201 resolveu o modo privado; #202 foi fechado como substituído.
Na run `49336068811`, os 18 envelopes passaram no staging e o volume ficou 0700.
A main mudou durante a verificação final (#203), causando rollback seguro para
a referência anterior pausada. Não equivale a admissão dos recursos do candidato.
O perfil OAuth continua privado e ainda não foi entregue ao worker.

O rollout aguarda uma janela estável de cerca de 15 minutos sem merges no manager
e revisão/reverificação da recuperação pelo código publicado. O workflow foi
temporariamente suspenso para evitar novas tentativas enquanto a main muda.
Ver [recibo atual](deployment-after-private-mode-fix-2026-12-14.json).

## Tentativa após o PR #196 — 14/12

O manifesto administrativo seleciona o candidato corrigido `9fd4c10`. O workflow
foi reativado com autorização expressa. O gate dbt passou, mas o staging encontrou
0770 no volume OAuth em vez do 0700 pedido e aprovado. A publicação foi recusada
e o rollback deixou a referência anterior pausada. O perfil privado não foi
entregue. Os 17 envelopes que passaram no staging não são prova dos recursos
efetivos após rollback.

O [PR manager #202](https://github.com/PedroMglo/Airflow-Management/pull/202)
preserva o modo privado ao agregar inicializadores; testes/CI passaram e falta
integração. A retomada exige revisão real da recuperação, novo deployment nativo
e verificação OAuth no worker. Ver [tentativa e evidências](deployment-attempt-2026-12-14.json).
Sem carga real, produção ou alteração do coletor cloud. As secções abaixo são
observações históricas, incluindo bloqueios e hashes entretanto substituídos.

## Revalidação após o PR #169

O preview nativo do candidato `498a567` com manager `79872a0` passa **57 checks,
zero FAIL**, incluindo a associação v2/lock/Connections. O standard passa e os
17 fingerprints mantêm aprovação conformance. As rejeições anteriores do gate
de referências e do binding de preview foram resolvidas. Isto não modifica a
referência efetiva nem prova a entrega de recursos, em curso na outra sessão.

A avaliação nativa da política de runtime permanece bloqueada por finding sem
exceção v2 aplicável, mesmo em conformance: ver manager #163. A flag de produção
continua falsa. A [evidência atual](candidate-revalidation-after-pr169-2026-12-14.json)
separa estes resultados da observação dos 2/17 hashes VERIFIED no índice.
Nenhum recurso foi provisionado ou testado nesta revalidação.

## Estado após o PR #114 — 14/12, 06:01 UTC

**17/17 hashes atuais aprovados, todos em conformance; 2/17 hashes VERIFIED no
índice observado.** Os merges OAuth #112 e download #114 estão concluídos.
Não faltam novas aprovações destes contratos. O candidato ainda não foi admitido:
o binding efetivo mantém runtime/lock e Connections da referência `23d4475` e
o gate novo rejeita cinco referências usadas na defesa/testes de path traversal.
O workflow oficial e os imports explícitos foram alinhados no consumidor, com
143 testes e o standard do repositório aprovados localmente. Não houve deployment
ou carga real. Ver [recibo](resource-delivery-after-pr114-2026-12-14.json) e
[admissão](manager-contract-compatibility-2026-12-14.json).

As secções seguintes são o registo histórico anterior, com 16 contratos.

## Entregas acompanhadas nos issues existentes

> Reconciliar a Casa Inteligente a partir do SHA publicado da branch airflow.
> Descobrir os 16 contratos nativos e comparar os seus hashes com as decisões
> administrativas e o índice efetivo. As oito Connections (seis de negócio)
> já têm approve para o hash atual em main. Provisionar/testar o que já estiver
> aprovado; não voltar a pedir aprovação do mesmo hash. Para conteúdo novo,
> seguir descoberta → issue canónico → PR administrativo → merge pelo owner →
> provisionamento → verificação pelo worker. O PR #108 já foi integrado.
>
> O contrato casa_inteligente_onedrive_auth foi atualizado para a aplicação
> dedicada Airflow-OneDrive-Ingestion, cliente público sem secret, consumers,
> Files.Read e offline_access. O novo hash é
> 2370225518b83be1fa83bfb1e6fa422c26857fa483c4fe385745987417bf2491.
> Não herdar a aprovação do pedido antigo #47 nem alterar manualmente o seu
> corpo. Preservar integralmente o coletor cloud e a sua credencial de escrita.
>
> Devolver os recibos nativos com contrato/hash, decisão, imagem/lock/SHA/ambiente,
> testes positivos/negativos e disponibilidade efetiva no worker. Manter a
> referência de conformidade até existir um percurso isolado e aprovado para
> os ensaios da migração. Não ativar DAGs nem trocar environment para production
> para resolver artificialmente os gates.

## Recursos concretos

Observação de 14/12/2026: **15/16 registos approve para o hash atual em main**, todos
no âmbito administrativo conformance. Incluem as seis Connections de negócio
dos issues #19, #49, #50, #51, #52 e #53, além das duas de teste.
Só o novo hash OAuth não tem registo. O índice efetivo tem **2/16 correspondências
de hash VERIFIED**, não uma nova prova de disponibilidade/segurança. Ver
[recibo sanitizado](resource-delivery-status-2026-12-14.json) com hashes completos.

A descoberta explícita do candidato pelo CLI oficial protegido criou o pedido
[OAuth #111](https://github.com/PedroMglo/Airflow-Management/issues/111) no formato
nativo e reutilizou os oito issues de Connections. Ver
[recibo de pedidos](native-resource-requests-2026-12-14.json). Não houve aprovação,
merge, alteração do catálogo de deployment ou provisionamento nesta publicação.
O workflow resource-prs sem issue usa o commit atualmente registado no manager;
não descobre automaticamente os contratos de um candidato futuro. Não alterar
o deployment só para publicar um pedido: usar o publisher nativo com SHA explícito.

| Pedidos nativos | Observação | Entrega/teste necessário |
| --- | --- | --- |
| `casa_inteligente_test_raw`, `casa_inteligente_test_dbt` | 2 hashes correspondentes | Preservar referência, sem a tratar como autorização de negócio |
| `casa_inteligente_recorder_read`, `casa_inteligente_legacy_iot_read` | Ausentes do índice | Secrets Backend, roles de leitura/export, TLS verify-full, origem atual/gerações e teste de leitura; escrita indevida recusada |
| `casa_inteligente_postgres_raw`, `casa_inteligente_postgres_dbt` | Ausentes do índice | Identidades separadas, certificados/passwords no backend, grants raw/dbt e testes de isolamento reais |
| `casa_inteligente_eredes_raw`, `casa_inteligente_eredes_dbt` | Ausentes do índice | Mesmo procedimento na base prevista pelos contratos, sem misturar teste/produção |
| `casa-inteligente-py312-v2` | Ausente do índice | Auditoria e binding imutável do runtime/lock/ambiente; resolver #56. Exceção v1/conformance não serve para v2/produção |
| `casa_inteligente_dlt`, `casa_inteligente_worker` | IDs VERIFIED com hashes antigos | Aplicar decisões atuais para Pools dlt/tasks e concorrência/capacidade; validar no grupo de execução, sem fingir reserva individual de CPU/RAM partilhada |
| `casa_inteligente_state`, `casa_inteligente_artifacts` | IDs VERIFIED com hashes antigos | Volumes e UID/mounts atuais, persistência/isolamento e retenção. Evitar colisões por run/tentativa e preservar checkpoints |
| `casa_inteligente_onedrive_auth` | Ausente; contrato atualizado | Volume privado separado, 0700/0600, OAuth dedicado renovável, persistência/backup cifrado e entrega segura após consentimento |
| `casa_inteligente_graph`, `casa_inteligente_microsoft_login` | Ausentes do índice | Egress HTTPS real de Graph/login, TLS e rejeição de destinos não autorizados; validar separadamente redirects/CDN necessários ao download |

Para Connections, o administrador precisa de preencher as referências de secrets
já pedidas no backend autorizado e aplicar/rever roles/grants/certificados.
Criar um registo visual na UI não prova provisionamento. Passwords/certificados
privados nunca entram nos contratos, mensagens, issues ou artefactos públicos.

O volume OAuth é montado sob a árvore do state, mas tem identidade própria:
verificar o mount filho real e a sua ausência; não aceitar uma pasta criada no
volume pai como substituto, nem incluir tokens em backups/artefactos gerais.

## O que cabe ao proprietário

1. Rever somente PRs nativos novos/alterados que precisem de decisão; não
   reaprová-los só porque falta provisionar. Recursos antigos com outro hash
   continuam históricos, não são automaticamente a autorização atual.
2. Quando um issue nativo identificar uma entrega de credenciais em falta,
   usar exclusivamente o backend/canal privado autorizado. O consentimento
   Microsoft já foi concluído; não é necessário repeti-lo nesta etapa.
3. Após as provas, aceitar a janela de transição e o rollback. Aprovar recursos
   não autoriza por si só publicação, remoção de dados ou cutover.

O PR #112 já foi integrado com autorização do proprietário; o novo hash OAuth
segue agora provisionamento/verificação no issue #111. As observações anteriores
de 15/16 aprovações mantêm valor histórico; não significam uma aprovação pendente
do mesmo PR. A correção de proveniência E-REDES posterior não altera os 16 hashes.
Existe apenas um pedido adicional: o egress de downloads OneDrive em
[#113](https://github.com/PedroMglo/Airflow-Management/issues/113), com PR nativo
[#114](https://github.com/PedroMglo/Airflow-Management/pull/114) ainda por decidir.

O consentimento Microsoft já foi concluído e a renovação dedicada foi demonstrada
localmente. O perfil está exclusivamente no estado privado da Casa; combinar a
entrega pelo mecanismo de secrets aprovado, sem o publicar em PRs/artefactos.
Esse teste local não concede egress ou acesso ao volume no worker.

## Aceitação da entrega

Cada recurso termina com recibo nativo VERIFIED para o hash atual e testes
aplicáveis. A plataforma deve declarar o SHA e ambiente realmente entregues e
os recursos ainda pendentes; não basta fechar issues ou mostrar containers ativos.
Só depois a Casa executa integração/shadow, reconciliação, recuperação, lineage,
alertas e desempenho reais. O código do manager permanece responsabilidade da
outra sessão; este handoff não cria uma dependência sobre todo o roadmap v2.

Referências: contrato de pedidos do manager e
[OAuth dedicado](onedrive-ingestion-oauth.md). O recibo anterior de 2/16 mantém
valor histórico; o contrato OAuth agora tem o novo hash indicado acima.

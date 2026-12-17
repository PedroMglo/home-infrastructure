> Atualização de prioridade em17/12: infraestrutura PRD online; preparar promoção
> pelos contratos em production-admission-2026-12-17/README.md. Este ficheiro
> conserva a cronologia técnica; registo e runtime dos consumidores ainda têm gates próprios.

# Caminho crítico para produção — 16/12/2026

Prioridade expressa do proprietário: concluir produção e depois retirar legacy.
Os cinco consumidores ainda não estão qualificados; um rollout do manager PASS
não certifica execução/paridade dos consumidores. Não ativar condicionados sem
cobertura real nem expandir o coletor cloud E-REDES.

## Prioridade técnica acordada com Airflow-Management

A pedido do proprietário, este acordo consolida a prioridade de produção com o
pedido já apresentado por outra sessão; o manager foi solicitado a manter uma
fila comum no acompanhamento existente. Nenhum novo issue/PR de priorização,
workflow, alteração de routing ou cancelamento foi criado por esta coordenação.

1. **P0 — manager:** concluir implementação/testes do #481 e entregar PR assinado;
   depois qualificar/atestar o candidato e disponibilizar os metadados para os
   contratos exatos. O #481 está em trabalho ativo, sem alteração da main.
2. **P0 em paralelo:** PostgreSQL #30 (bindings/roles/TLS/leases), readback/entrega
   dos volumes aprovados #480 e disponibilidade do runner VPS PRD. O job PRD pede
   `airflow-production-vps` e permanece pending com runner offline na observação
   conjunta. Não substituir o destino por fallback local sem decisão própria.
3. **Qualificação:** primeira cadeia DEV existente e autorizada, Telemetry e
   depois Electricity quando as dependências permitirem; interfaces/publicação
   estável/refs, paridade e segurança, lineage/alertas, recuperação e rollback.
4. **Entrega:** admissão PRD e recursos próprios, validação/cutover, depois retirada
   legacy por inventário e autorização. Melhorias gerais e condicionados só entram
   nesta fila se forem pré-requisitos demonstrados de produção.

O manager confirmou o acordo técnico e o trabalho no #481. A execução pelos
operadores PostgreSQL e VPS/Actions ainda não foi confirmada e não existe owner
nominal desses dois blocos comunicado a esta sessão. O acordo não concede acessos
nem comprova entrega. O GitOps DEV do #480 devolveu SUCCESS/UNCHANGED: os volumes
continuam ausentes e retidos no PRE-03. Casa PR #4 mantém-se independente, verde,
sem nova seleção de deployment nesta coordenação.

## Atualização — sucessor e nova candidata Telemetry

Atestação sucessora #487 integrada em d4f0a8. O candidato 49f foi retirado pelo
#485 após a divergência de distribuição; não será usado em contratos. O sucessor
079967d importa dlt oficial 1.33.0 no venv dedicado e o hash do wheel pertence ao
lock 2a1fcdda inalterado. Dez casos de loader, dois builds dbt de 99 modelos/161
data tests/um unit test, parsing dos cinco DAGs com políticas d4f0a8 e CLI local
1.1.2 passaram em fixtures isoladas. Os quatro findings continuam registados.

Casa PR #4 integrado em air-dev/cf34a4d; source CI 49911233425 PASS. O manifesto
pede home-telemetry-py312-v2 do tipo Docker, digest 079967d completo no contrato.
O pedido Python v1 sai da nova source, mas os seus históricos/aprovações não são
apagados manualmente. Pipelines, gerações, checkpoints e lock não mudam.

O único forward DEV 49911997736 falhou por quota API: HTTP403 ao criar issue,
remaining=0, reset 22:04:15 UTC; nenhuma issue/PR foi criada manualmente. Fazer
uma retoma controlada após reset e recuperação DEV PASS confirmada pelo manager,
verificando SHA/main/concorrência e pedidos existentes. Saturação recorrente registada no #78 do manager.

No workflow existente, os novos manifesto, runtime, exceção manager-only e recursos têm
as próprias decisões. A atestação não concede a exceção ou produção. Estado
mais recente dos pedidos e do forward será registado pelo fluxo nativo.

## Estado por dependência

| Passo | Estado/evidência | Próxima ação/owner |
| --- | --- | --- |
| Manifestos DEV | #416/#436/#438/#439/#440 integrados | Preservar os SHAs admitidos até nova candidata nativa |
| Metadados/perfil/volumes Telemetry | #441/#449/#463 integrados | Manager acompanha os runs existentes, sem dispatch duplicado |
| Volumes físicos | Decisões dos pedidos #477/#478 integradas no PR #480 / 6967695 | Aprovação concluída; manager verifica entrega/readback, sem a inferir do merge |
| PostgreSQL/mTLS | #422–#425 sem identidade registada/entrega comprovada | Operador PG comprova instâncias/bindings/leases e emite pela CA custodiada. Coordenação em PG #30 |
| Fontes SQL | Contratos pedem origem legada casa_tapo, export/views restritas; nenhum snapshot DEV comprovado | Casa/PG qualificam endpoint, seleção e grants live pelo binding, sem presumir réplica ou novos acessos |
| Runtime Telemetry | #428 PENDING_CONTROL; imagem local/lock conhecidos, quatro alertas, sem atestação central. Owner informa que a política não oferece admissão DEV deste resultado | Tarefa separada de compatibilidade #481 aprovada e comunicada ao manager; implementação/validação ainda por comprovar. Depois submeter contratos exatos. Findings visíveis e remediação adiada pelo proprietário. Não fabricar exceção, mudar política ou herdar #163 |
| Recursos dos quatro derivados | PRs nativos #448 Water, #476 Electricity, #469 Climate, #475 Device Health | Revisão/CI/decisão nativos; perfis/bindings e entrega separados |
| Correções do consumidor | PR Telemetry #4 / 3ea2294, CI verde, testes dlt/dbt reais em fixtures | Rever; coordenar nova candidata depois de existir runtime/binding elegíveis. Lock preservado |
| Interfaces/publicação/refs | Inventário de gaps já registado; projeções locais e testes sintéticos, sem transporte real | Completar interfaces históricas/recibos e publicação validada estável. Transporte sujeito ao PG #29; não inventar DDL/acessos |
| DEV real | Ainda não executado/qualificado nos cinco IDs | Paridade povoada/histórica, segurança, no-op/revisões/ACL, alertas, Assets pós-commit, Marquez, desempenho, recuperação e rollback |
| PRD | Requer admissão e recursos separados; nenhum consumidor qualificado | Promover SHA/runtime aprovados após DEV, executar validação PRD/cutover e rollback verificável |
| Retirada | Inventário concreto em airflow-consumer-retirement.json, dependências de catálogo/Recorder identificadas | Após paridade/cutover autorizado, retirar bindings antigos e Airflow do monorepo; retirar PIF/legacy Git/local por objeto. Preservar dados, HA/Recorder/VM, secrets/histórico e E-REDES cloud |

O PR #4 implementa no-op do catálogo e recuperação usando o estado/trace nativos
dlt; não constitui no-op de todas as fontes nem publicação SQL atómica. O filtro
`_dlt_loads` impede consumir catálogo incompleto, mas não retém por si só a versão
anterior de um DP. Estes limites continuam obrigatórios antes do cutover.

Links: [runtime #428](https://github.com/PedroMglo/Airflow-Management/issues/428),
[volumes #477](https://github.com/PedroMglo/Airflow-Management/issues/477) e
[#478](https://github.com/PedroMglo/Airflow-Management/issues/478),
[bloqueio mTLS no PG #30](https://github.com/PedroMglo/PostgresSQL-Manager/issues/30#issuecomment-7784100036),
[correções e evidências do consumidor](https://github.com/PedroMglo-Labs/home-telemetry/pull/4).

Mains/worktrees de outras sessões, serviços e dados reais não foram alterados.
Code commits sem assinatura usam só a dispensa por comando já autorizada; hooks,
configuração global e gates de assinatura administrativa continuam ativos.

## Atualização — decisões separadas e recuperação da plataforma

O proprietário integrou #488 (proposta manager-only, decisão nativa ainda pendente)
e #489 (ETag em dois GETs autenticados). O #489 mantém falha em 403; a redução de
quota real ainda não foi medida. A main passou a 36343fa. O manager confirmou DEV
ROLLED_BACK_PAUSED, revisão retida d4f0a85, e assumiu recuperação nativa exclusiva.
Não retomar o forward apenas por ter passado o reset: aguardar DEV PASS e janela
livre confirmada. Nenhum dispatch/merge concorrente será feito pela Casa.

Interfaces históricas independentes passaram em dois builds de 109 modelos,
179 data tests e um unit test, mais parsing com zero publicações por defeito.
A branch feat/historical-product-interfaces, commit 2a4a66a, acrescenta dez views
históricas aos mesmos dois DPs (25 relações candidatas). Não foi integrada em
air-dev; cf34a4d permanece estável para a admissão. Não concede acesso nem prova
paridade povoada, transporte refs ou publicação SQL estável.

## Retoma após recuperação e integração histórica pelo proprietário

O manager confirmou DEV PASS em 36343fa, publicação concluída e dois DAGs
sintéticos pausados, sem DagRuns ativos. Na verificação anterior ao dispatch,
air-dev já continha o merge do PR #5 pelo proprietário: a65469b, source CI
49917969749 SUCCESS. O conteúdo é idêntico à branch histórica qualificada 2a4a66a;
lock, imagem, contratos e cinco DAG IDs não mudaram. CLI local 1.1.2 PASS.

Foi lançada uma única retoma forward normal em 49918229905, sem commit_sha ou
reactivate, após verificar ausência de pedidos/execuções concorrentes. A identidade
nativa resultante será registada abaixo. O PR #5 acrescentou dez relações candidatas
históricas aos mesmos dois DPs: agora 30 dos 32 bindings consumidores têm uma
interface candidata correspondente. Permanecem duas interfaces de receipts
restritas por definir. Não há transportes, grants ou refs provisionadas por este
mapeamento. Os testes vazios não comprovam paridade povoada.


Retoma 49918229905 SUCCESS: bot criou pedido #490 e PR #491 (head abee037).
O diff altera apenas projects/dev/home-telemetry.json, selecionando a65469b em
vez de ffa0f2c. Checks e revisão humana nativos ainda pendentes nesta observação.
A seleção do manifesto não concede runtime, exceção, Connections, volumes ou
produção; esses gates e a entrega física continuam independentes.


## Manifesto integrado e pedidos específicos v2

O proprietário integrou #491 em 819882f, às 22:16:20 UTC, com deployment e
platform-required verdes. Manager confirmou DEV PASS nessa revisão. Descoberta
nativa criou #492 (runtime v2, fingerprint 07053a4245ef...) e #493 (DEPS,
40a95cc125e5...), vinculados a a65469b, imagem/lock/relatório, cinco DAGs e expiração
15/01/2027 23:59 UTC. A sessão do manager assume o pedido da decisão administrativa
exata ao proprietário; a Casa não duplica aprovações, perguntas ou dispatches.

Telemetry #490 continua retida em PRE-03, sem recursos entregues; publicação do
recibo ainda em curso no último readback. DEV PASS da plataforma não significa
Telemetry instalada ou validada. Manter a source estável durante reconciliação.


## Decisões v2 aprovadas e causa concreta do PRE-03

O proprietário publicou os dois /approve nativos. O bot agrupou só #492/#493
no PR #494, head 4fee29b, com authorization/platform-required verdes. A revisão
do diff confirmou dois JSON administrativos, hashes e ambientes exatos. O owner
integrou #494 em 285131a, às 22:30:15 UTC. Isto aprova runtime e exceção DEV;
não comprova entrega, aplicação efetiva ou autorização PRD. A sessão do manager
acompanha os workflows/recibos, sem novo dispatch da Casa.

O PRE-03 foi reproduzido em manager 819882f/source a65469b: índice e contratos
PASS, render do workload FAIL em Unregistered certificate identity. Faltam no
credential_refs DEV as quatro identidades #422–#425. Evidência em #490,
comentário 7787779853; não requer alterar a source.

A evidência operacional PG #12 de 21:00 já confirma CA existente e TLS servidor
Mesh DEV PASS, mantendo todos os logins TCP bloqueados. CLIENT-PKI continua
BLOCKED: ledger OpenSSL/seriais/revogação e autoridade/canal do job privado antes
dos CSR. #47 prepara o binding da CA existente, mas o ensaio sintético não emite
os certificados Casa. Não confundir TLS servidor com entrega das identidades
cliente ou prova CONNECT. Nenhuma chave, DDL, dado ou configuração real foi
acedida/modificada pela Casa nesta verificação.


Readback do #494: GitOps 49921493596 DEV SUCCESS, resultado nativo UNCHANGED,
services_changed=false. Autorizações em main 285131a; recibo efetivo DEV PASS em
819882f, sem publicação pendente. Telemetry #490 continua PRE-03 pelas quatro
identidades PostgreSQL; nada foi instalado/executado por inferência das aprovações.
PRD permanece pendente no runner VPS offline. Sem novo dispatch da Casa.

# Casa — passagem dos cinco consumidores a PRD

## Estado atual após correção de bindings

O proprietário integrou Telemetry760 em98535e1, selecionando b0119d1 em DEV.
O workflow50393998272 terminou SUCCESS; o manager confirmou recibo DEV985
PASS/publicado, com Telemetry retido no PRE-03. A
reprodução offline do primeiro PRE-03 identifica metadata PostgreSQL dbt ausente;
as cinco referências DEV continuam sem registo comprovado. A seleção não entrega
Connections, certificados ou grants. Os quatro manifestos seguintes permanecem
retidos para integração sequencial.

O proprietário instruiu priorizar entrega/verificação de recursos e autorizou
preparar o pacote de admissão Electricity com os relatórios existentes, sem
remediar163, conceder risco, integrar ou fazer deployment. O operador PG criou e verificou
as duas identidades raw/dbt na custódia final. Dois pedidos PKI locais passaram
schema/request/plan e revisão independente; aguardam alias e publicação
coordenada, sem emissão. Emissão e fontes
legacy/Recorder/feed mantêm gates separados. Corrigida a transcrição do SHA256
pip-audit no JSON para o valor de64 caracteres confirmado pelo owner.

As cinco correções PostgreSQL foram revistas independentemente e integradas em
`air-dev`; os cinco CIs dos merges passaram. O [relatório de portabilidade](postgres-binding-portability-2026-12-18.json)
fixa os SHAs, PRs e limites da prova. Onze Connections passam a resolver host/porta
pelo binding autorizado; cinco declarações Access redundantes para o literal
legado foram retiradas. Os 24 contratos mantêm bases, roles e TLS. Requests PG,
runtimes, locks, dados e serviços não foram alterados.

A revisão do manager em4f10b32 validou48 resoluções/overlays DEV/PRD e a rota
com Docker/ACL simulados; não foi um teste live de TLS, ACL ou lineage. Os cinco
forwards DEV foram submetidos uma vez, sem SHA pinned/reactivate. Os cinco runs terminaram SUCCESS e geraram os manifestos760/762/766/767/768,
todos com deployment/platform-required SUCCESS e assinaturas verificadas.
Somente Telemetry760 foi encaminhado para revisão humana nesta janela; os
restantes aguardam o respetivo readback e revalidação da base antes de integrar. O operador PG confirmou que Água
mantém os42 pedidos e85 dependências de #117 byte-idênticos; o commit histórico
dos issues não foi alterado nem foi repetida a descoberta PostgreSQL.

As decisões de runtime DEV #716 e #727 foram integradas pelo proprietário.
Isso não entrega bases, certificados, schemas ou recursos PRD. Continuam **zero
consumidores com operação PRD integral comprovada**. Os registos históricos abaixo
são snapshots anteriores; a tabela JSON e o relatório acima identificam as
sources correntes, ainda não selecionadas nem qualificadas por estas integrações.

A prioridade é promover os cinco consumidores existentes sem desenvolver novos
casos de uso, sem reativar PIF e sem deslocar o coletor E-REDES cloud.

## Situação confirmada

Estado atual: Airflow-Managementa833748, após Disponibilidade #698 e transporte de prova #719.
As secções cronológicas abaixo preservam os snapshots anteriores. Nenhum dos cinco tem qualificação operacional PRD confirmada. Registo
administrativo, contratos, CI de fonte, recursos entregues e dados publicados
são etapas diferentes. Os nomes de Connections e bases no JSON são pedidos,
não bindings físicos verificados de produção.

| Consumidor | Release do código preparada | Falta específica |
|---|---|---|
| Telemetry | [#8](https://github.com/PedroMglo-Labs/home-telemetry/pull/8), 07358c0 | CA DEV: custódia da recuperação, policy/alias, trust/HBA, CSR e emissão; origens legacy/Recorder e energy_feed autorizados; runtime 079 qualificado para PRD |
| Eletricidade | [#10](https://github.com/PedroMglo-Labs/home-electricity/pull/10), aedc468 | Revisão aedc468 selecionada (#628), ainda sem execução; runtime imutável19ff e perfil #695 draft; OneDrive/rclone e recursos; Core/inventário/faturação e Telemetry para os fluxos correspondentes; qualificação de custos #9 |
| Água | [#8](https://github.com/PedroMglo-Labs/home-water/pull/8), 8c3f209 | Revisão77e31f8 selecionada (#701), retida PRE-03; qualificação DEV e recursos PostgreSQL/Core/faturação; avaliar drafts #2/#6/#7 e cobertura/isolamento de leakage |
| Clima | [#4](https://github.com/PedroMglo-Labs/home-climate/pull/4), aa0926c | Perfil e catálogo DEV integrados; selecionar Docker v2 (#700), base/grants/refs; pares ambientais e cobertura reais, qualificação #3 |
| Disponibilidade | [#4](https://github.com/PedroMglo-Labs/home-device-health/pull/4), ddc853e | Perfil e catálogo DEV integrados; selecionar Docker v2 (#698), base/grants/refs; cobertura e interpretação de disponibilidade, qualificação #3 |

Todos os PRs de release estão em rascunho. Os quatro criados nesta fase congelam
commits já existentes: não modificam air-dev/main, não integram os drafts de
qualificação excluídos e não ativam DAGs. A candidata pode ter de mudar após
essas revisões; nesse caso, qualificar a revisão final em DEV. Não integrar
código incompleto apenas para alterar o nome da branch.

Telemetry tem seis recursos PostgreSQL DEV provisionados (run 50038207759).
Os recibos CONNECT foram conferidos na hora própria e exigem nova verificação
de validade no consumo. Não comprovam TLS pelo worker nem grants de schema.
Os outros quatro ainda não têm provisão PG verificada pela Casa.

## Frentes que avançam em paralelo

1. **Airflow-Management:** registo PRD dos quatro restantes no [#663](https://github.com/PedroMglo/Airflow-Management/pull/663), ligado ao #512 já autorizado; preparar perfis, metadados, runtimes e bindings pelos contratos de cada consumidor. O #663 está draft/CI PASS, não autoriza recursos nem seleciona releases. Os três consumidores dbt já têm contratos Docker v2 e catálogo central; Eletricidade ainda precisa de runtime imutável; não substituir isso por instalação em parsing/tasks. Para Telemetry, revisar a elegibilidade da imagem exata e a proposta de exceção PRD já entregue, sem herdar DEV/Casa.
2. **PostgreSQL Manager:** fechar a custódia e revisão CA/policy/trust DEV; reconciliar bases, roles, schemas, SQL releases e grants propostos dos cinco para PRD. Inventário JSON enviado para reconciliar com #27/#31 antes de criar PRs. A autoridade PRD observada em d9272604 ainda não tem registos específicos destes consumidores. Não repetir o lote Telemetry DEV.
3. **Casa:** revisão do código e das qualificações pendentes, referências/coverage dos produtos, source generation/freeze e contratos por ambiente. Revalidar os pedidos nativos #628/#565 depois da janela corrente; não substituir PRs ou disparar em duplicado. O #630 Home Core tem owner PG e é reservado à sua sessão.
4. **Plataforma e Casa:** tornar verificável a prova DEV do mesmo SHA no host PRD pelo mecanismo protegido que o manager prepara. A implementação atual ainda depende de Docker/API/recibo locais no host DEV. Não copiar credenciais nem fabricar recibos para ultrapassar o gate.

A preparação administrativa e as revisões de todos os consumidores não têm de
esperar que Telemetry finalize. A ativação segue as dependências reais de cada
fluxo: ingestão dos originais OneDrive pode ser qualificada separadamente das
publicações dependentes de Core/Telemetry. A faturação Água e a análise de
leakage só podem ser consideradas independentes depois da avaliação do draft
que propõe essa separação e dos testes correspondentes.

Home Core é um pré-requisito partilhado já em revisão no manager (#630), não
um sexto repo criado por esta tarefa nem uma autorização de acesso. Não usar
schemas ou foreign tables transversais como substituto de publicações/refs
autorizadas. DEV e PRD mantêm instâncias e bindings próprios, com nomes de bases
canónicos; não copiar certificados ou grants entre ambientes.

## Sequência para declarar produção completa

- Preparar e rever registos, perfis, runtimes e escopos PG em paralelo.
- Concluir contratos/recursos e qualificação DEV efetiva na revisão final de cada
  consumidor; reconciliar os dados e os produtos condicionados.
- Publicar main preservando a identidade exigida pelo fluxo. Se um merge gerar
  outro SHA, qualificar esse SHA em DEV antes da promoção PRD.
- Selecionar a release e entregar recursos PRD pelos pedidos nativos, depois
  provar PRE/POST, runtime/código efetivos e disponibilidade no worker.
- Executar ativação faseada com reconciliação, incremental/reexecução, qualidade,
  permissões negativas, Assets após commit, lineage real, alertas, recuperação,
  desempenho e rollback. Fechar por evidência, não por containers ou CI ativos.
- Retirar o consumidor Casa antigo e as dependências PIF no Git/local apenas
  após paridade, recuperação e cutover autorizado. Preservar dados, histórico,
  HA/Recorder/VM e coletor E-REDES cloud; não ampliar a recolha E-REDES.

## Evidências e owners

O JSON adjacente fixa SHAs, Connections declaradas, PRs e lacunas de binding.
Owner do código: PedroMglo-Labs, coordenação Casa. Plataforma/deployments:
sessão Airflow-Management. PostgreSQL/PKI/catálogo: sessão PostgreSQL Manager.
Decisões administrativas protegidas: identidade humana e revisão nativas,
conforme AGENTS.md do manager.

Relatórios DEV consultados: #509, #627, #563, #434 e #435. Somente Telemetry
está registado para PRD no snapshot; #556/#560 referem o scaffold f299 e não uma
release funcional. Nenhum merge, task ou mutação de dados foi executado pela Casa.

## Retomas nativas concluídas após a janela DEV

DEV e7d625f terminou PASS, sem publicação pendente; o manager confirmou o lock
DEV livre e o job PRD terminal. A Casa confirmou os jobs de descoberta próprios
Electricity/Water concluídos, ausência de Request Deployment concorrente, main
estável e pontas air-dev correspondentes antes de atuar.

Uma única retoma forward normal por consumidor, sem commit_sha ou reactivate:

- Electricity run [50351850186](https://github.com/PedroMglo/Airflow-Management/actions/runs/50351850186) SUCCESS; reutilizou #627/#628 e renovou a prova candidata no comentário [7848496814](https://github.com/PedroMglo/Airflow-Management/issues/627#issuecomment-7848496814).
- Water run [50351888113](https://github.com/PedroMglo/Airflow-Management/actions/runs/50351888113) SUCCESS; reutilizou #563/#565 e renovou a prova candidata no comentário [7848506563](https://github.com/PedroMglo/Airflow-Management/issues/563#issuecomment-7848506563).

Ambas as provas estão ligadas ao manager e7d625f e às sources congeladas. O
marcador de candidata aceite está presente; as matrizes operacionais continuam
BLOCKED/pre_ready=false. Parsing, runtimes, recursos efetivos e POST ainda não
estão comprovados. Não declarar DEV operacional a partir do sucesso do workflow.

Os PRs #628/#565 continuam OPEN/BEHIND, heads785c311/c74836b, com checks antigos
verdes. Foi solicitada ao manager a sincronização administrativa pelos mecanismos
App/assinatura nativos e CI do novo HEAD antes da revisão humana. A Casa não
alterou manualmente essas branches, não integrou PRs ou executou DAGs.

## Revisão administrativa pronta na base 407e3a

A integração de Home Core alterou a política e tornou as provas e7d anteriores
inadequadas para a nova revisão. O manager assumiu duas novas retomas normais,
sem concorrência da Casa: Electricity50353250245 e Water50353257808, ambas
SUCCESS, com marcadores de candidata aceite e matrizes operacionais ainda
BLOCKED. O único ci_only50353618317 sincronizou os PRs pelo mecanismo nativo.

A Casa conferiu os resultados finais:

| PR | HEAD verificado | Diff | Estado/checks |
|---|---|---|---|
| #628 Electricity DEV | 49c4f49a385165d4f5ad3500789edf584638683d | Só06ed→aedc468 em projects/dev/home-electricity.json | Assinatura verificada, CLEAN, deployment e platform-required SUCCESS |
| #565 Water DEV | 214ac5b381d780f95c6414a71f7090949b3f179e | Só774→8c3f209 em projects/dev/home-water.json | Assinatura verificada, CLEAN, deployment e platform-required SUCCESS |

Main407e3a foi novamente confirmada no pedido de revisão. O proprietário recebeu
os dois links para rever/integrar no GitHub, conforme AGENTS.md. Nenhum merge foi
executado pela Casa. A decisão seleciona apenas as versões DEV; não concede
recursos nem qualificação operacional/produção. Não repetir refresh enquanto
aguardamos esta decisão; revalidar o estado se houver nova alteração da base.

## Eletricidade DEV integrada pelo proprietário

O proprietário confirmou merge; a API verificou #628 MERGED às18:02:54 UTC,
merge5e8746c4c797dd78ff4c8600bef7e0dd850cf89d. O HEAD final foi e2d12101,
após nova sincronização nativa anterior à integração, com deployment e
platform-required SUCCESS. A revisão do diff final e do manifesto integrado
confirmou apenas06ed→aedc468, com os oito campos e source air-dev preservados.

O manifesto desejado DEV de Eletricidade seleciona agora a versão atual.
Isso não comprova recursos, runtime, rollout ou dados operacionais. Os workflows
nativos da revisão nova estavam em fila no primeiro readback. A Casa não
lançou dispatch duplicado, não fez merge ou executou DAGs.

Água #565 permaneceu OPEN e não foi integrado por esta decisão. Aguardar os
resultados/recibos da primeira integração e revalidar a proposta na nova base
antes do segundo merge. O manager foi notificado e acompanha o rollout e os
bloqueios de perfis/metadados/runtimes dos consumidores.

## Três runtimes dbt v2 preparados e validados

A imagem oficial existente b5b70669... já contém Airflow/dbt/adapter e pode ser
reutilizada sem build triplo. O manager validou em smoke isolado os locks e
preparou o vínculo do lock vazio dos três consumidores no PR #686, em draft.
A Casa confirmou o hash1a1096b2 dos locks, que permanecem inalterados.

| Consumidor | PR de source, base air-dev | HEAD | CI fonte |
|---|---|---|---|
| Água | [#9](https://github.com/PedroMglo-Labs/home-water/pull/9) | 6d02cc64af52fced94ed3b81e9c01639c97837ac | SUCCESS |
| Clima | [#5](https://github.com/PedroMglo-Labs/home-climate/pull/5) | be7cd26700d29e87ff45cb3b7658ff4f3175324d | SUCCESS |
| Disponibilidade | [#5](https://github.com/PedroMglo-Labs/home-device-health/pull/5) | 00113b85d800715df04ccbff747c401e5b320406 | SUCCESS |

Cada alteração atualiza project.yml, renomeia o contrato para o ID
*-py312-v2/type docker e documenta a dependência686. Não altera DAGs, SQL,
fontes, dados, credenciais, dependências ou schedules. A Casa validou os três
contratos com o RuntimeSchema oficial5e, project/runtime IDs, um único contrato
selecionável, digest imutável e hash do lock; os três CIs de fonte passaram.
Não foram repetidos testes de dados ou builds de imagem para esta mudança de
contrato. A validação local e CI não comprovam entrega ou PRE/POST operacional.

Todos ficam em rascunho até revisão do vínculo central686 e coordenação da
seleção da candidata final. Source air-dev/main não mudou. Os commits usam a
dispensa de assinatura por comando autorizada em AGENTS; não são apresentados
como assinados. Worktrees internos T1, owner de cada projeto, retidos para
revisão/integração/rollback, sem eliminar worktrees anteriores.

A main administrativa avançou para a128f5 (Home Core DEV #668); Água #565 deve
esperar o recibo terminal e a revisão do estado. Foi proposta ao manager uma
sequência que evite selecionar8c/Python e pedir logo outra seleção para v2,
sem fechar pedidos históricos ou ignorar uma dependência de descoberta PG.
Eletricidade continua num trilho de runtime próprio: não tem lock coincidente
com a imagem dbt e não foi alterada por estas três propostas.

## Dependências centrais integradas e source v2 em air-dev

O proprietário integrou #694 em53e11457 e #686 em95d95567, com checks
obrigatórios aprovados. A Casa confirmou os três PRs de source CLEAN, heads
esperados e source CI SUCCESS, e integrou-os em air-dev pelo GitHub nativo,
sem alterar main, manifestos administrativos ou ambientes:

| Consumidor | Merge SHA a qualificar | CI push do merge |
|---|---|---|
| Água #9 | 77e31f8e64e1876491444ad326c377f67eb63137 | 50362729436 SUCCESS |
| Clima #5 | fab50ff19d56fa298e9d54406b3010708357caee | 50362762389 SUCCESS |
| Disponibilidade #5 | 39a79f3765ef30682eaec9e6d27bffabd0f8965d | 50362791519 SUCCESS |

Estas integrações são de código consumidor autorizado, não decisões humanas de
administração da plataforma. São os merge SHAs novos que precisam de qualificação,
não os heads anteriores6d02/be7c/0011. Os locks e pedidos PG são idênticos.
As releases PRD congeladas anteriores estão desatualizadas em relação ao runtime;
manter draft e preparar a revisão final após DEV, sem force-push ou provas de
outro SHA. O manager acompanha o GitOps95d955; DEV ainda estava em curso na
consulta inicial. Não inferir entrega dos perfis ou recursos pela integração.

A Casa mantém todos os forwards/manifests/rollouts em espera até o recibo central
terminal e a verificação de descoberta já existente. Água #565 permanece retido;
qualquer sucessor segue o lifecycle nativo sem fecho manual prematuro.

## Novos pedidos DEV e correção do escopo de Eletricidade

Após o readback DEV95d955 PASS, publicação concluída e verificações de agenda,
main e heads, a Casa submeteu uma única descoberta forward por novo SHA. Não
havia proposta/run concorrente; nenhum commit_sha/reactivate foi passado.

| Consumidor | Run SUCCESS | Issue | PR/HEAD assinado, CLEAN e checks verdes |
|---|---|---|---|
| Água77e31f8 | 50364717491 | #699 | [#701](https://github.com/PedroMglo/Airflow-Management/pull/701), ef623f0b6fa0186d0479b7650fc7cddb998df6d8 |
| Climafab50ff | 50364722459 | #697 | [#700](https://github.com/PedroMglo/Airflow-Management/pull/700), ea8c1b26ba842c5b4f90a191ad7b144e57f9d654 |
| Health39a79f3 | 50364727293 | #696 | [#698](https://github.com/PedroMglo/Airflow-Management/pull/698), 9077596e39516f68cbf7f879ab57dc994d5ceee0 |

A indexação de pesquisa atrasou: os logs nativos confirmaram OPENED_PR e os IDs;
a Casa não repetiu os workflows por ausência em search. Diffs finais revistos:
um manifesto DEV de oito campos por PR, apenas source commit_sha alterado.
Assinaturas verificadas pela API, deployment e platform-required SUCCESS.
Revisão humana necessária; integração prevista um de cada vez com readback e
janela coordenada. Isso não concede recursos ou qualificação operacional/PRD.

Eletricidade recebeu um draft de correção de contratos:
[consumer #11](https://github.com/PedroMglo-Labs/home-electricity/pull/11),
a66a138e185492a496bcfbbec2d56a2c0c4f900b, source CI SUCCESS. A análise AST
identificou sete DAGs; runtime/worker/artefactos/rede Postgres declaravam4/6/4/3.
Passam a pedir os sete IDs existentes. Dlt state fica apenas na ingestão, único
DAG que usa state_dir. Pool dlt e egress Microsoft permanecem específicos da
ingestão. Apenas cinco listas required_by mudaram; schemas95 e comparação de
todas as restantes propriedades PASS. Nenhum host, role, capacidade, lock,
SQL ou coletor cloud mudou. Novos hashes pedem novas decisões; o runtime Python
sem imagem continua inelegível até a futura candidata imutável. Não selecionar
este draft isoladamente nem alterar perfis para fingir aprovação dos novos DAGs.

## Água #701 integrada e próxima revisão

O proprietário integrou [#701](https://github.com/PedroMglo/Airflow-Management/pull/701)
às19:17:51 UTC, merge d522777aac2ae29455e46bb28ee0b83aaf0c6d7c.
A Casa confirmou o manifesto de oito campos: branch air-dev, source
77e31f8e64e1876491444ad326c377f67eb63137, ambiente development e enabled=true
como intenção administrativa. O HEAD ef623f0 tem os checks obrigatórios verdes.

O GitOps nativo50369979991 terminou SUCCESS. O manager confirmou recibo DEV
d522777 PASS, sem publicação pendente. O consumidor Água efetivo continua
**enabled=false / PRE-03 NOT_VERIFIED**; a causa detalhada ainda não foi
reproduzida. O sucesso do manager não prova entrega, execução ou paridade de Água.
A reconciliação de recursos50369979983 ainda tem DEV em curso e PRD FAILURE.
Não há novo dispatch ou merge da Casa durante essa janela.

Clima #700 foi atualizado pela automação; a revisão humana só será encaminhada
após a reconciliação DEV terminal e confirmação do HEAD/base/diff/checks atuais.
Disponibilidade #698 vem depois do respetivo readback. Água #565 permanece no
lifecycle nativo do sucessor; não será integrado ou fechado manualmente.

O operador PG verificou offline os42 pedidos e85 dependências de Água77e,
byte-idênticos a8c: uma base, sete roles, oito schemas, uma extensão,24 access
e uma FK. Não encontrou lote antigo de8c ancorado. O binding candidato é privado
e offline; revisão/CI da autoridade aguardam o lote Home Core #66, antes de
qualquer descoberta. Isto não é aprovação nem provisão PostgreSQL.

## Capacidade e escopos PostgreSQL dos derivados

O [readback PG #27](https://github.com/PedroMglo/PostgresSQL-Manager/issues/27#issuecomment-7848411880)
indica orçamento DEV de97 ligações regulares,68 atribuídas e incremento12 de
Core. Os máximos pedidos de Água12 e Eletricidade20 levariam o total a112,
**15 acima do orçamento antes de Clima/Disponibilidade**. São reservas contratuais,
não concorrência medida. O operador revê o orçamento e os limites; não foram
alargados max_connections, permissões ou capacidades pelo consumidor.

A [proposta de escopo](derived-postgres-scope-2026-12-18.proposed.md) fixa as
necessidades de Clima/Disponibilidade observáveis no código, preservando a origem
nativa airflow_deployment. Não contém pedidos descobríveis, limites inventados,
endpoints privados ou grants concedidos. Deve ser convertida nos contratos
oficiais apenas após alinhamento do catálogo e da capacidade com o operador.

## Clima #700 integrado e bloqueio de Água reproduzido

O proprietário integrou #700 às19:29:34 UTC, merge
4b715cdb12afd5103856b11d4fca44f913c01f72. O HEAD final assinado a1094eae
foi conferido na base d522777, CLEAN, deployment/platform-required SUCCESS,
com diff exclusivo do SHA do manifesto DEV: aa0926c→fab50ff. A seleção de Clima
é administrativa; nenhuma execução ou qualificação operacional é inferida.
GitOps nativo50372077098 estava queued na primeira leitura. Disponibilidade
#698 aguarda os recibos e a atualização nativa da base antes da revisão humana.

A reconciliação anterior50369979983 terminou DEV SUCCESS / PRD FAILURE.
O manager reproduziu o PRE-03 de Água77e no renderer nativo: faltam os bindings
administrativos de home_water_artifacts (RW, ambos os DAGs) e
home_water_billing_reviews (RO, só faturação). O gate do runtime b5 passou nessa
análise offline. A origem física DEV das reviews não está comprovada no inventário
Casa; os testes existentes só geram reviews sintéticos. Preparar o storage ou uma
fixture isolada não será descrito como fonte documental real ou paridade PRD.

A prioridade acordada com os operadores é resolver estes bindings, a capacidade
PG e o runtime de Eletricidade, em paralelo com o transporte protegido da prova
DEV→PRD. Nenhuma descoberta PG, DDL, mount, emissão ou merge administrativo foi
executado pela Casa durante a coordenação.

## Novas entregas e limites de admissão

O manager preparou Water #714 (draft/CI verde) com os dois bindings e a fixture
DEV proposta. A validação offline do renderer reconheceu os mounts RW/RO e
avançou até `Unregistered certificate identity` nas quatro Connections Water.
Nenhum volume ou certificado foi entregue por esta proposta.

Electricity tem build local de imagem0e5c, lock19ff preservado,45 wheels
verificadas e rclone1.76.1 upstream assinado. O owner reportou smoke offline
SDK/Postgres/dbt/dlt/OpenLineage/rclone PASS. A auditoria exacta registou um match
Grype e quatro findings Python (45pacotes, zero ignorados). Digests completos dos
relatórios e metadados mínimos estão no JSON; relatórios brutos permanecem
privados. A imagem não está admitida ou selecionada. IMAGE-SECURITY e
DEPS-SECURITY mantêm decisões distintas e exatas; a revisão de perfil695,
catálogo/atestado e proposta pode partilhar janela, sem herança de DEV/Casa.
Não investigar/remediar o âmbito adiado #163/orjson nesta migração.

A alteração Electricityv2 está preparada apenas localmente no worktree do
consumer draft11: troca ID/tipo/imagem, preserva lock e sete required_by.
Ainda não foi commitada/publicada; air-dev aed e o PR remoto mantêm a candidata
anterior. Não confundir esta preparação com source CI ou contrato admitido.

Após mainc568f79 (#713), o CI Health698 rejeitou a prova antiga. A Casa reteve o
pedido humano; o manager renovou uma única prova forward50375941159 e repetiu
só os checks falhados50374927046 attempt2. HEAD430de871 ficou CLEAN e verde.
A integração permanece retida enquanto o rollout c568 DEV aplicar/publicar.
Nenhum refresh ou merge paralelo pela Casa.

O operador PG confirmou custódia independente da recuperação e confiança da
nova CA cliente Mesh DEV instalada com reload/readback PASS; TCP continua reject.
Alias/perfil PKI Telemetry estão a ser rebased pelo operador; o perfil privado
antigo69a não é autoridade efetiva. Preparação das duas chaves/CSRs depende do
local final de custódia no worker e do passo revisto, sem copiar chaves. Não houve
emissão nem materialização de requests pela Casa. O lote Core8 terminou e abriu
a janela para revisão da origem Water; nenhum lote novo ou autoridade foi
alterado por este consumidor.

## Cinco revisões selecionadas em DEV; transporte integrado

O proprietário integrou #698 às20:18:34UTC, merge560f70763c57b27f88ae0e032f1f3901c5d70b12.
O manifesto Health agora seleciona39a79f3. Os cinco manifestos desejados DEV
correspondem às sources atuais da matriz; isto não é qualificação operacional.
O manager reportou DEV560f PASS/publicação concluída, Health desativado/PRE-03.

O proprietário integrou também #719 às20:24:46UTC, merge
a8337485dbdee14fe96e2c5991a0951064962b58. O transporte usa jobs protegidos do
mesmo workflow e tentativa, subject do manifesto/SHA/imagem/lock/componentes/
bindings e validade de15minutos. Observações privadas ficam em DEV. A integração
é de código: falta observar rollout e uma promoção real elegível. O observador
mapeado #718 continua separado. #717 pertence a PDKP, não ao transporte.

O operador prepara volumes C/H no draft720, além de Water714; os renders offline
avançam para identidades PostgreSQL em falta, sem criar volumes ou conceder
acessos. PG Water116 é um draft da autoridade privada, só registo de origem,
42pedidos/85dependências; assinatura verificada e CI ainda pendente no readback.
Nenhuma descoberta ou provisão decorre dessa preparação.

Telemetry já tem a branch privada postgresql-pki/dev com README no prefixo
hometelemetrypki, source5fae68d e zero JSON. O discover/request_prefix nativo
c599 foi exercitado com API em memória e árvore Git real: ignorou os pedidos
hometelemetry fora do prefixo e encontrou zero. Não prova autenticação ou
admissão real. Air-dev/main permanecem intactos. O operador mantém o pedido
humano único das duas novas chaves/CSRs e a preparação do alias; não foram
gerados materiais ou pedidos por esta publicação documental.

## Pedidos de fundação publicados sem aprovar recursos

Após revisão PG independente e CI, a Casa integrou apenas código de pedidos
C/H#6 em air-dev: Climated8d578a (pushCI50384552761 PASS) e Health8c1889b
(50384572784 PASS). A integração não aprova tetos/catálogo/provisão; os aliases
não estavam registados na autoridade. Sem alterar Water77e ou main PG.

Uma descoberta nativa por source criou742/743 e744/745. A alteração concorrente
da política para03b665 invalidou a candidate_key; a Casa diagnosticou a falha
`Deployment PR must incorporate current protected main`, renovou uma única prova
por projeto e executou uma única manutenção ci_only50386990689. Os mesmos PRs
ficaram CLEAN e com deployment/platform-required SUCCESS nos heads61c728ae e
c5be59ab. A matriz operacional continua BLOCKED. Não houve novos pedidos manuais,
provisão ou reexecução de dados. A revisão não será pedida de novo enquanto
falta finalizar a correção de endpoint abaixo.

O owner recebeu para revisão nativa as decisões de runtime DEV716/727, uma
por consumidor b5v2, hashes exatos conferidos e sem mudança de decisão após
atualização da base. São independentes de orçamento/PG/PRD. Volumes714/720 são
propostas separadas sob coordenação do manager.

## Endpoint PostgreSQL: bloqueio real confirmado

O operador confirmou em leitura: o literalpostgres dos contratos não coincide
com o nome canónico/TLS do Mesh DEV; a porta interna5432 coincide. O provider
preenche apenas campos null a partir de uma credencial central aprovada com
project_id/conn_id/secret_ref corretos. Um host explícito não é substituído.
O AccessContract networkhostpostgres é literal e aponta à entrada legada; não
é um remapeamento automático para o Mesh.

Antes de executar, usar o mecanismo nativo de binding por ambiente para campos
variáveis de Connection, preservando a base/role explícitas e verify-full.
A semântica de egress deve ser confirmada pelo owner antes de retirar/substituir
uma declaração de rede redundante. Não inventar hosts, aliases ou formatos,
publicar endpoints privados, usar metadata/legacy como destino ou criar um novo
resolver. Nenhuma Connection/egress foi alterada por esta análise. A prova de
lineage continua ligada à identidade física DEV/PRD aprovada no #27.

Water discovery117 terminou42/42pedidos e85/85dependências sem divergência:
AWAITING_APPROVAL, opt-ins false, sem SQL ou PKI. Esta descoberta não é prontidão.

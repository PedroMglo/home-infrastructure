# Ativação após revisão dos recursos — 13/12/2026

A autorização administrativa e o estado efetivo foram revistos após os merges.
O recibo sanitizado está em [activation-readiness-2026-12-13.json](activation-readiness-2026-12-13.json).
É uma observação datada, não uma fonte de autorização nem uma nova policy.

## Atualização funcional — Microsoft/OAuth PASS às 18:19 de 14/12

O endpoint público Microsoft respondeu HTTP 200 no worker. O teste oficial rclone
passou a renovação forçada do access-token cache, persistência do refresh e leitura
por um segundo processo com o perfil dedicado. UID/modos mantidos, coletor cloud
intacto, sem download de originais ou DAGs de negócio. O #46 está fechado e esta
verificação funcional passou; as falhas descritas abaixo são histórico.
Ver [recibo](onedrive-oauth-functional-2026-12-14.json).

Continuam pendentes inscrição Casa/production, recursos/perfil desse ambiente e
aplicação nativa da aceitação de risco já reiterada. A validação OAuth é do worker
conformance, não uma autorização ou um deployment de produção. Depois seguem
cargas autorizadas, reconciliação, operação, paridade e cutover.

## Entrada em produção pedida — preflight e restauro às 17:57–17:58 de 14/12

O proprietário pediu avançar para produção. O
[preflight atual](production-preflight-2026-12-14.json) confirma dois gates
administrativos ainda bloqueantes: Casa/production não registada e runtime v2
sem autorização de produção. O endpoint público Microsoft voltou a falhar com
exit 28/HTTP 000 no worker, apesar de #46 ter sido novamente marcado VERIFIED.
Não houve ativação de DAGs de negócio, carga real ou mudança de main.

Foi concluído um **restauro real do backup existente** em PostgreSQL novo,
sem rede e sem portas: 19 bases, comparação de dados/sequências PASS em 14,37 s.
O arquivo das 04:54 antecede as novas identidades/configurações e não inclui VM
ou todos os ficheiros privados; não equivale a recuperação integral do cutover.
Ver [recibo](backup-restoration-2026-12-14.json),
[sequência de produção](production-cutover-plan.md) e
[decisão proposta para o runtime](production-runtime-decision.proposed.md).

O proprietário reiterou depois a aceitação das vulnerabilidades conhecidas e o
seu tratamento noutra milestone. Mantém-se o runtime oficial v2: não há decisão
downstream pendente nem exigência de corrigir essas vulnerabilidades antes da
migração. Está preparado e validado o
[contrato nativo de exceção para produção](production-security-exception/README.md).
Falta ao manager publicar/aplicar essa aceitação no ambiente correto; o preflight
anterior continua a ser a observação datada da configuração efetiva.

O contrato vigente já distingue `air-dev`/development e `main`/production.
`airflow` permanece a origem canónica do trabalho e da conformidade histórica.
A sucessão de main exige qualificação e PR revisto, com permissões de ambiente
e continuidade do coletor E-REDES. Não é necessário inventar uma exceção para
permitir uma branch arbitrária de produção.

## Atualização de 14/12 — deployment conformance concluído; OAuth bloqueado por rede

O fluxo nativo terminou com sucesso na
[run 49341089227](https://github.com/PedroMglo/Airflow-Management/actions/runs/49341089227),
manager `9ab4222`. O recibo efetivo está PASS, sem projetos diferidos. A Casa usa
`9fd4c10` e runtime v2; a API apresenta os dez DAGs nesse SHA, todos pausados e
sem runs ativos. Os 17 contratos do consumidor e a exceção v2 têm status nativo
VERIFIED, hashes exatos e provas do worker atual. Não é uma ativação de produção.

O perfil dedicado OneDrive foi entregue ao volume autorizado: UID 1000, pasta
0700 e ficheiro 0600. A identidade pública e os scopes de leitura foram validados;
não foi usado nem alterado o perfil do coletor cloud. Porém, a renovação rclone
não foi demonstrada: dois testes excederam 90 s e o diagnóstico IPv4 excedeu 35 s.
A reconciliação nativa da rede passou, mas verificou-se divergência entre DNS e
ACL: oito respostas IPv4 para o login Microsoft no worker, zero autorizadas.
Um pedido sem credenciais ao endpoint público OpenID também terminou em timeout.

O [Access Contract existente #46](https://github.com/PedroMglo/Airflow-Management/issues/46#issuecomment-7708228720)
foi reaberto com a reprodução; o hash e a aprovação mantêm-se. É necessário
comprovar conectividade funcional e rotação DNS com os controlos autorizados;
não abrir Internet, desativar TLS ou fixar IPs à mão no worker. O status nativo
VERIFIED do controlo instalado não equivale a renovação OAuth operacional.

Ver [recibo atual](conformance-delivery-2026-12-14.json). Não houve DAG de negócio,
download de originais nesta verificação, carga real ou mudança de branch/default.
Continuam pendentes OAuth funcional, autorização/runtime de produção, interfaces
operacionais, paridade real, recuperação, lineage, cutover e retirada final.
As secções abaixo preservam o histórico das tentativas anteriores.

## Atualização de 14/12 — modo OAuth resolvido; revisão administrativa mudou

A plataforma integrou a correção equivalente pelo PR manager #201. O #202 foi
fechado como substituído; já não requer aprovação. Reativado o fluxo nativo após
CI verde, a tentativa `49336068811` confirmou UID 1000/modo 0700 e os **18 envelopes
VERIFIED no staging**: 17 contratos do consumidor e a exceção v2.

A publicação final foi recusada por `StaleAdministrativeSnapshot`: o PR #203
alterou a main durante o rollout. Entrou depois também o #204. O rollback nativo
voltou à versão anterior pausada; uma auditoria em leitura confirmou sete serviços
saudáveis com imagens anteriores, versões anteriores na API e zero runs ativos.
A reverificação administrativa de recursos/acknowledgement desta segunda
recuperação aguarda uma revisão estável da main. Não editar estados para PASS.

O deployment foi suspenso às 16:44 UTC para evitar repetir este ciclo. Para
concluir é necessária uma janela de cerca de 15 minutos sem merges no manager,
recuperação revista, rollout nativo e entrega/teste OAuth no worker. Desenvolvimento
e serviços podem continuar. O perfil não foi copiado e o coletor cloud permanece
intacto. Produção e dados reais continuam bloqueados.

Ver [recibo da segunda tentativa](deployment-after-private-mode-fix-2026-12-14.json).
As secções seguintes são observações históricas, incluindo bloqueios resolvidos.

## Atualização de 14/12 — rollout, rollback e modo privado OAuth

O PR manager #196 foi integrado com autorização expressa e o workflow foi
reativado. O deployment `49331660338` validou o candidato `9fd4c10`, incluindo
os dez DAGs e dbt. O staging encontrou o volume OAuth com UID 1000/modo 0770,
em vez do 0700 autorizado. O gate recusou a publicação e o rollback deixou a
referência anterior em `ROLLED_BACK_PAUSED`. O perfil OAuth não foi entregue,
não houve DAG de negócio, carga real ou habilitação de produção.

A causa está na agregação dos inicializadores de volumes do manager: o default
0770 substituía o 0700 específico. A correção está no
[PR #202](https://github.com/PedroMglo/Airflow-Management/pull/202), com 242 testes
e CI PASS, aguardando integração. Não se alteraram contratos nem permissões
autorizadas para fazer passar a verificação. A revisão do rollback confirmou
sete serviços saudáveis com imagens/montagens anteriores, zero runs ativos e
DAGs pausados. O reconciliador nativo voltou a verificar os recursos dos três
projetos retidos; só então foi reposto o recibo anterior, preservando o registo
da falha e a revisão privada. Isto não admite o candidato falhado.

O workflow foi temporariamente suspenso às 16:30 UTC para impedir novo rollout
com o defeito conhecido enquanto o PR #202 aguarda integração. Os serviços
continuam ativos. Após integrar a correção, reativar e repetir o fluxo nativo.

Ver o [recibo da tentativa](deployment-attempt-2026-12-14.json). Os 17 envelopes
VERIFIED observados no staging, de 18, não comprovam entrega no worker restaurado.
A conclusão exige recuperação revista, inicialização corrigida, novo rollout e
prova OAuth no volume/worker autorizados. As secções seguintes são históricas.

## Atualização de 14/12 — credenciais verificadas e exceção v2 integrada

Os PRs manager [#182](https://github.com/PedroMglo/Airflow-Management/pull/182)
e [#186](https://github.com/PedroMglo/Airflow-Management/pull/186) foram integrados
com autorização expressa do proprietário. A exceção específica v2 permite apenas
preparação/verificação em conformance até 20/12/2026; produção e execução de DAGs
de negócio continuam bloqueadas.

As seis roles novas têm LOGIN e credenciais entregues ao backend privado nativo,
após seis matrizes mTLS/permissões isoladas PASS e 18 rejeições reais de ligação
a metadados Airflow DEV/PRD e Marquez. Foram preservadas as entradas existentes.
Não houve consulta de linhas de negócio nem carga real. Ver
[recibo](credential-preparation-2026-12-14.json) e
[procedimento de acesso e rollback](migration-access-preparation.md).

O worker observado mantém runtime v1 e não recebeu ainda o perfil OneDrive.
O último deployment rejeitou corretamente o candidato no `dbt parse` isolado:
quatro sources exigiam `CASA_MIGRATION_RAW_SCHEMA`, mesmo estando a lógica de
migração desativada. Foi uniformizado o default de parsing já existente no source
legacy. Dois parses reais, sem rede e sem credenciais, passaram: default e schema
explícito alternativo. As tasks continuam a exigir os destinos reais autorizados.
O teste reproduzível está em `tests/dags/check_dbt_offline.py`.

Às 15:22 UTC o workflow de deployment continuava `disabled_manually`; a CI e a
aprovação não substituem o rollout. Não se alterou o índice para VERIFIED nem se
reativou o workflow. As observações anteriores abaixo preservam a cronologia.

## Atualização de 14/12 — Connections e destino dbt

Continuação da entrega: as propostas SQL `001`/`002`/`003` passaram primeiro em
transações com ROLLBACK e foram depois aplicadas aos seus destinos. Estão criadas
as seis roles **NOLOGIN**, os schemas vazios de migração e a vista restrita de
exportação legacy. Nenhuma role existente foi alterada e não houve carga ou
consulta de linhas de negócio. Dez verificações nativas de privilégios sobre
metadados passaram; não equivalem a autenticação por Connection ou teste no worker.
Ver [recibo](role-preparation-2026-12-14.json).

A emissão das credenciais e certificados continua pendente da localização do
emissor da CA existente. Não foi criada uma CA substituta. Antes de habilitar
LOGIN são necessários isolamento entre bases de dados e verificação mTLS nativa.
As roles novas permanecem sem login; os 17 contratos não foram alterados.

Após o merge do [manager PR #169](https://github.com/PedroMglo/Airflow-Management/pull/169),
reproduzido o preview nativo com main protegida `79872a0`: **57 checks PASS,
zero FAIL** para o candidato `498a567`, associado a runtime v2, lock correto,
oito Connections e dois Pools. O standard do repositório também passa.
As oito rejeições antigas descritas abaixo estão resolvidas na preparação do
candidato. O preview usa os oito campos do Deployment Contract v1 e `--index-only`;
não altera catálogo ativo, recursos, credenciais, perfis operacionais ou serviços.
Ver [revalidação](candidate-revalidation-after-pr169-2026-12-14.json).

**Ativação ainda bloqueada pela política de segurança:** a avaliação da função
nativa `checked_runtime` devolve `Uncovered runtime audit finding`. A auditoria
v2 contém quatro advisories orjson e nenhuma exceção específica v2 foi selecionada;
a exceção v1 é corretamente excluída. O [issue #163](https://github.com/PedroMglo/Airflow-Management/issues/163)
regista a remediação adiada, sem transformar a decisão em autorização operacional.
Este gate impede ativação também em conformance. Produção requer ainda as suas
aprovações e o registo/transição de branch compatíveis com o contrato vigente.

A entrega dos recursos está a ser tratada pela sessão do manager, conforme
indicação do proprietário. Na consulta desta revalidação, o índice conserva
2/17 hashes VERIFIED e o bundle efetivo continua em `23d4475`/runtime v1.
Não foram repetidos testes de recursos nem executadas tasks nesta sessão.
As secções abaixo são observações históricas anteriores a esta correção.

Observação após o merge do [PR #114](https://github.com/PedroMglo/Airflow-Management/pull/114)
em `a7d16a2`, às 06:01 UTC: **17/17 hashes pedidos têm aprovação administrativa**,
todos em conformance. O índice efetivo continua com **2/17 hashes VERIFIED**;
não foi efetuada uma nova verificação de recursos nesta sessão. O workflow
nativo [49223885724](https://github.com/PedroMglo/Airflow-Management/actions/runs/49223885724)
estava pendente na consulta. Ver o
[recibo atualizado](resource-delivery-after-pr114-2026-12-14.json).

A revalidação com a main protegida `a7d16a2` detetou regras novas de referências
Python. Foram substituídos imports dinâmicos dos testes por imports explícitos e
adotado o workflow oficial, preservando a CI completa em `casa-source.yml`.
Passam o standard do repositório, lint e 143 testes. **A admissão continua FAIL**:
54 checks passam, três rejeitam Connections/runtime/lock do binding antigo e
cinco rejeitam literais de path traversal usados pelo leitor XLSX e pelos testes
de segurança. Esses controlos de segurança e casos negativos foram preservados;
não se codificaram literais nem se contornou o gate. O
[relatório](manager-contract-compatibility-2026-12-14.json) identifica os ficheiros.

O bundle efetivo da Casa mantém `23d4475`, runtime v1 e as duas Connections de
teste. Aprovar recursos de um candidato futuro não seleciona esse candidato no
manifesto administrativo. O runtime novo do catálogo do manager tem zero findings
Python registados, mas `production_allowed: false`; não autoriza produção nem
substitui automaticamente o runtime v2 solicitado pela Casa. As observações
anteriores abaixo conservam o estado que existia em cada momento.

Candidato após a compatibilização: `498a5674101be5ee9af09cc14612de24ca6ac9c5`.
A proposta nativa de deployment seleciona esse SHA, sem aplicação. As alterações
são de CI/imports dos testes e evidências; runtime, lock, dados e os 17 contratos
permanecem inalterados. A admissão continua bloqueada pelos motivos acima.

Candidato anterior: `471f4c242bc535c353db8ff496f4c2372c3eb4d0`, com
[CI aprovada](https://github.com/PedroMglo/home-infrastructure/actions/runs/49203010569)
e 143 testes normais. O download nativo em dois lotes verificou as mesmas 25
versões de manifesto/24 originais em 23,983 s. O inventário encontrou apenas
2026/12 nos meses de captura atuais. Os nove XLSX reais passaram no leitor lexical
(13.527 linhas), sem carga de dados reais ou interpretação energética.

O novo egress é o pedido nativo
[#113](https://github.com/PedroMglo/Airflow-Management/issues/113), preparado no
[PR #114](https://github.com/PedroMglo/Airflow-Management/pull/114), com checks
aprovados e ainda sem merge nesta observação. Não altera os 16 hashes anteriores.
A proposta nativa de deployment aponta ao candidato atual e mantém conformance,
sem aplicação nem concessão de acessos. A entrega dos recursos acompanha os
issues oficiais; não requer encaminhar um handoff ou repetir aprovações antigas.

Atualização posterior à aprovação OAuth: o PR #112 foi integrado em `330b73b`.
Os 16 contratos conservam os hashes; o seu estado efetivo continua sujeito ao
lifecycle nativo, sem encaminhamento manual adicional de documentação.
A [reconciliação E-REDES](eredes-manifest-reconciliation.md) valida 25 versões de
manifesto/24 binários na origem, resolve o formato histórico e preserva caminhos.
Passaram 136 testes normais, 43 checks estruturais e a integração sintética
dlt/dbt (5 modelos, 20 testes dbt). Não houve carga real ou execução de DAG.
Foi acrescentado apenas um pedido de rede observado para os downloads OneDrive,
`my.microsoftpersonalcontent.com:443`; os 16 hashes anteriores não mudaram.

Atualização posterior: candidato `12e4a9264576d45e319f484be095f91d5926fcc5`
integra a aplicação dedicada OneDrive com Files.Read/offline_access. Consentimento,
binding privado à pasta existente e renovação oficial foram demonstrados
localmente; o coletor cloud permanece intacto. A admissão do arquivo real revelou
um manifesto histórico com nome não canónico e continua bloqueada, sem leitura
dos originais/carga PostgreSQL. Ver [recibo](onedrive-oauth-validation-2026-12-14.json).
Passaram 129 testes normais, incluindo onze do leitor, lint, scanner e 43 checks
de estrutura. A proposta nativa de deployment aponta ao novo candidato, sem aplicação.

A main protegida do manager contém **15/16 aprovações para os hashes atuais**,
incluindo as oito Connections; os seis pedidos de negócio são #19 e #49–#53.
Só o novo hash OAuth necessita de descoberta/decisão nativas. O índice efetivo
continua com **2/16 hashes VERIFIED**: falta provisionar/verificar, não repetir
aprovações existentes. Ver [entregas ao manager](manager-resource-delivery.md).
As autorizações observadas mantêm âmbito conformance, não habilitam produção.

Publicado `0f1420ab283a5e4e3d3ec611a4e6dd53e005b9aa`, com
[CI aprovada](https://github.com/PedroMglo/home-infrastructure/actions/runs/49188097894).
Os quatro builds dbt de migração usam profiles nativos por tentativa, com host,
base, utilizador e mTLS da mesma Connection aprovada. As cinco tasks de ingestão
também rejeitam endpoints diferentes dos Assets declarados antes dos loaders.
Passaram 126 testes normais, parsing de dez DAGs, dez testes das tasks e três
parsings dbt reais em container sem rede nem dados/secrets de produção.
Ver [detalhes](production-target-binding.md) e
[recibo](production-target-binding-validation-2026-12-14.json).

O manager integrou a organização de aprovações em PRs cumulativos. O antigo
PR #84 foi encerrado como substituído, sem merge; o
[PR #108](https://github.com/PedroMglo/Airflow-Management/pull/108) contém o mesmo
hash do pedido #53 e tem checks push/PR aprovados. Aprovação administrativa e
provisionamento continuam separados. O registo efetivo observado foi atualizado
para manager `0991d2e`, mas conserva bundle sintético `23d4475`, runtime v1 e duas
Connections de teste. A main administrativa entretanto avançou para `cec6164`;
não inferir desse avanço a aplicação do runtime v2 ou a migração de dados.

O issue #21 está fechado pela engenharia/testes isolados no draft #103, cuja
integração e habilitação operacional continuam pendentes. Não foram consumidas
APIs draft. Os guards de produção, opt-in, pausa inicial e pre_execute mantêm-se.

## Preparação cloud posterior à observação inicial

Publicado o código `470aee0be16bd03bfa7bbdb7561a7f8e3f285ed5`: os controladores
E-REDES e o coletor admitem seleção administrativa nativa de branch, mantendo
defaults `main`/`dev`. A recuperação de OAuth/sessão/TLS conserva proveniência e
isolamento por branch; o primeiro bootstrap em `airflow` exige reset manual.
Não foram mudados default branch, variáveis, trust, Secrets ou fontes operacionais.
A sonda antiga está arquivada byte a byte fora dos workflows ativos.

Passaram **126 testes locais**, lint, `actionlint` dos cinco workflows e scanner
do histórico/hooks. Após a publicação temporária do repositório pelo proprietário,
a [CI deste código, tentativa 2](https://github.com/PedroMglo/home-infrastructure/actions/runs/49116884599/attempts/2)
passou no GitHub, tal como a
[CI de abbfd21, tentativa 2](https://github.com/PedroMglo/home-infrastructure/actions/runs/49117136138/attempts/2).
Ambas executaram 126 testes, lint, compilação e scanner do histórico com sucesso;
ver [recibo remoto](../../docs/migration/public-ci-validation-2026-12-13.json).
O bloqueio anterior de faturação/limite ficou resolvido para estas execuções.
Esta observação de 13/12 capturava o PR #84 aberto e a referência `23d4475`;
a substituição pelo PR #108 está registada na atualização de 14/12 acima.
Ver [procedimento e rollback cloud](../../energy/eredes/docs/cloud-branch-transition.md)
e [recibo](../../docs/migration/cloud-branch-transition-validation.json).
O cutover cloud exige identidade/credenciais válidas e validação real, incluindo
cron natural. A preparação local não conclui esses testes nem a retirada de `main`.

## Resultado observado

- A revisão inicial tinha 13 dos 14 PRs de autorização integrados. O último,
  [#84, raw IoT](https://github.com/PedroMglo/Airflow-Management/pull/84), foi
  entretanto substituído pelo #108. Não foi feito merge nesta sessão.
- Worker e manifesto central ainda usam o SHA `23d4475e4f26db40749e95ad3b33c1c18ed72326`,
  ambiente `conformance`, runtime v1 e só duas Connections de teste.
- Apenas **2 dos 16 contratos pedidos** coincidem com recursos efetivamente
  VERIFIED. Quatro IDs têm verificações antigas de hashes diferentes; dez não
  constam do catálogo ativo com a identidade pedida. Aprovar não provisiona nem
  seleciona automaticamente um novo bundle.
- O validador nativo aceita as 43 verificações de estrutura/contrato. Com o índice
  efetivo do worker, bloqueia a admissão em três pontos: Connections autorizadas,
  binding do runtime e hash aprovado do lock. Não foi contornado qualquer gate.
- Runtime v2 não consta do catálogo central de imagens auditadas. O perfil atual
  continua sem habilitação de produção. A matriz de providers publicada continua
  limitada a PostgreSQL; [manager #21](https://github.com/PedroMglo/Airflow-Management/issues/21)
  é uma dependência externa, sem substituir o contrato por tipos inventados.

## Segurança do runtime

A dependência `orjson` 3.13.0 continua obrigatória nos metadados de dlt 1.33.0.
A investigação não encontrou uma versão corrigida: ver [OSV](https://osv.dev/vulnerability/PYSEC-2026-4403)
e [divulgação](https://www.openwall.com/lists/oss-security/2026/12/11/1).
A configuração oficial [DLT_USE_JSON=simplejson](https://dlthub.com/docs/reference/performance)
é exigida agora pelos seis loaders da Casa antes de importar dlt ou aceder às fontes.
Se `orjson` já tiver sido importado, a execução falha. Não se alteram dependências,
metadados de packages, imagem, contratos ou exceções para esconder o finding.

Passaram seis novos testes, incluindo rejeição dos seis entry points antes de
qualquer I/O. Total: 116 testes de aplicação/dados/cloud. Um processo novo do
runtime real fez roundtrip de zero, false, Unicode e inteiro superior a 64 bits,
sem importar `orjson`. Isto prova a configuração da biblioteca, **não** elimina
a vulnerabilidade instalada nem permite produção. A exceção v1/conformance tem
scope e validade próprios; não se aplica automaticamente ao runtime v2.

## Entregas necessárias para continuar em ambiente real

1. Owner: o PR #108 já foi integrado. Não repetir a aprovação dos hashes existentes;
   rever apenas alterações nativas, incluindo o novo pedido OAuth dedicado.
2. Plataforma: rever o candidato pelo Deployment Contract v1, selecionar o SHA
   imutável, associar runtime/lock e conjuntos de Connections, e resolver a auditoria
   da imagem e o âmbito de segurança antes de promover. Não trocar o projeto ativo
   nem usar o v1 como substituto silencioso do v2.
3. Plataforma/DBA/owners: entregar credenciais/roles/TLS e interfaces restritas,
   catálogo de identidades/generações, volume OAuth dedicado, egress real e prova
   de backup/restore. A configuração atual só tem as credenciais de teste registadas.
4. Executar reconciliação/provisionamento/deployment pelos workflows oficiais do
   manager. Aprovar um registo de recurso não atualiza os restantes catálogos
   administrativos nem concede acesso por si só. Não executar código da branch
   de trabalho concorrente do manager para contornar `main` protegida.
5. Após admissão efetiva: completar wiring conforme as interfaces entregues,
   executar shadow/backfill e paridade real, recuperação/desempenho/lineage/alertas,
   e só então decidir cutover e retirada física PIF.

Nenhuma destas observações é aprovação de produção. Não foram lidos dados reais,
alterados serviços/host, instalados packages globais ou reativada a PIF. O coletor
E-REDES mantém o GitHub Actions cloud existente; não depende do PC/Airflow.

A [proposta de manifesto](deployment-contract-v1.proposed.json) usa o formato nativo
de oito campos e aponta agora ao código publicado `471f4c242bc535c353db8ff496f4c2372c3eb4d0`.
Passou o JSON Schema oficial do Deployment Contract v1. É uma proposta ao owner
da plataforma, sem aplicação, edição do manager ou novo issue fora dos contratos
autorizados. Mantém conformance e não amplia permissões. Os gates acima impedem
a ativação enquanto bindings/auditoria/provisionamento não estiverem resolvidos.
Não substituir a referência funcional antes de validar esse rollout.

## Histórico da CI e recuperação

Os 116 testes locais, lint, scanner de secrets e hooks passaram. A
[CI do SHA 874bf24](https://github.com/PedroMglo/home-infrastructure/actions/runs/49108083450)
não iniciou nenhum step: o GitHub recusou o job por bloqueio de faturação/limite.
Na primeira observação a Casa continuava privada, independentemente da
visibilidade do manager. Posteriormente o proprietário tornou a Casa pública
temporariamente e autorizou a continuação. As duas repetições acima passaram em
runners standard GitHub, sem modificar privacidade/faturação nesta sessão ou
usar um runner privilegiado. O recibo anterior preserva o insucesso inicial;
o novo recibo distingue a tentativa 2 e os seus steps/testes reais. A CI de fontes
passou; admissão/runtime, deployment e paridade de produção continuam separados.

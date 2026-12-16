# Consumidores por caso de uso — execução de 16/12/2026

Cinco repositórios privados criados na organização PedroMglo-Labs, plano Free.
A App dedicada foi verificada e CONSUMER_ORG definido no consumer-bootstrap.
Os cinco planos do workflow passaram. O proprietário recusou plano pago e
autorizou explicitamente privados sem os rulesets indisponíveis. Usou-se a
alternativa de onboarding manual privado documentada no manager, com CLI oficial
1.1.2 do commit e4558a8c077fe7e5a30a840131d4ad55c5646286. Não se alterou o manager,
a faturação, a visibilidade do repo antigo ou qualquer serviço.

## Estado consolidado — após recuperação da CI

- Cinco source CIs verdes. Os quatro derivados usam refs locais e a sua BD canónica;
  os 37 modelos mantêm SQL compilado idêntico após a substituição declarada de schemas.
  Duas builds povoadas por domínio, 16 pares EXCEPT ALL/replay sem diferenças,
  falhas de qualidade e quatro escritas indevidas por role rejeitadas. Não houve
  transporte real: refs foram semeadas sinteticamente. Ver o JSON e os relatórios
  mesh-validation-2026-12-16.json de cada consumidor.
- Telemetry mantém air-dev ffa0f2c. #416 e #429 foram integrados pelo proprietário,
  aprovando manifesto DEV e dez pedidos lógicos; #441 publicou o perfil DEV em a7.
  Entrega/verificação não inferidas. PRE-03 continua bloqueado por metadados
  administrativos em project-bindings e runtime #428 PENDING_CONTROL. Os metadados #449 e o binding físico #463 foram integrados; faltam os restantes
  gates de entrega, mTLS e runtime.
- Os manifestos Water #436, Eletricidade #438, Clima #439 e Device Health #440
  foram integrados pelo proprietário. #449 (metadados Telemetry) e #463 (bindings
  físicos dos volumes DEV) também integrados. Os novos pedidos #477/#478 ainda
  precisam da decisão nativa; não equivalem a volumes entregues. Quatro identidades
  mTLS #422–#425 continuam sem registo/entrega comprovados. Runtime #428 sem caminho
  DEV elegível pela política vigente, segundo o owner do manager.
- Correções para produção em PR Telemetry #4, SHA 3ea2294, CI verde: no-op antes do
  replace; recuperação de pacotes pendentes e de artefactos após commit sem
  recarregar; falha explícita sem trace; dbt exclui catálogo de loads incompletos.
  Dez checks SQL/dlt reais, 38 testes Python e parser 5 DAGs passaram. A regressão
  de Recorder incompleto falhou antes da correção; dois builds completos passaram
  depois (99 modelos +161 data tests +1 unit test cada). Candidato ffa0f2c/lock
  inalterados. Sem paridade real, execução live ou publicação DP atómica demonstrada.
- CI: quota API esgotada (reposição 19:02:28 UTC), depois bases/provas obsoletas
  por mudanças na main. Corrigido com refresh nativo das branches e Request
  Deployment forward focado, reutilizando issues #433/#434/#435. Não se alteraram
  checks, credenciais, visibilidade ou permissões. #442 corrigiu no manager um
  dispatch de publicação vazio. A sessão respetiva executa o rollout e os locks.
- Teste dlt reproduzível em branch separada test/catalog-state-recovery (d599c6e):
  filtro de fonte vazia dentro de replace rejeitado porque esvaziou a fixture;
  preflight antes de pipeline.run preservou dados/zero pacotes. Falha SQL real e
  perda apenas do diretório local recuperaram o último estado nativo concluído.
  Não foi implementado no-op de produção nem alterado o candidato air-dev.

O registo detalhado abaixo conserva a evidência histórica, com âmbitos/datas.
O estado consolidado prevalece sobre pendências históricas entretanto resolvidas.

## Código publicado

main contém a estrutura oficial inicial; air-dev contém a portabilidade candidata.

| Repo | SHA air-dev | Modelos | DAGs candidatos |
| --- | --- | ---: | ---: |
| [PedroMglo-Labs/home-telemetry](https://github.com/PedroMglo-Labs/home-telemetry/tree/air-dev) | `ffa0f2c5a1177c376e96ed4e205410c70dd115bc` | 99 | 5 |
| [PedroMglo-Labs/home-electricity](https://github.com/PedroMglo-Labs/home-electricity/tree/air-dev) | `57665aca1f81ac6416ef3a701f77f6f6c14d477a` | 15 | 3 |
| [PedroMglo-Labs/home-climate](https://github.com/PedroMglo-Labs/home-climate/tree/air-dev) | `aa0926c4c834d08b5a4e48cffe2bef0f94e27eb2` | 18 | 1 |
| [PedroMglo-Labs/home-water](https://github.com/PedroMglo-Labs/home-water/tree/air-dev) | `774a8c9eed04f7adc890044714606ec624c63132` | 2 | 1 |
| [PedroMglo-Labs/home-device-health](https://github.com/PedroMglo-Labs/home-device-health/tree/air-dev) | `ddc853e3d03551587c451acd6e9810b667736f57` | 2 | 1 |

Os 121 modelos originais incluem variantes históricas de paridade. A revisão mesh
acrescenta 15 views candidatas de interface em Telemetry, totalizando 136 modelos.
As views pertencem a dois DPs; não são 15 produtos novos. Os modelos não são apenas os outputs
finais a manter. As três SQL fixtures do exemplo sintético permanecem recuperáveis
na baseline Git; não viraram um novo caso de uso ou modelos de negócio. Fontes
e testes de ingestão foram separados em Telemetria/Eletricidade; os restantes
consumidores usam Airflow/dbt/lineage, sem dependência dlt desnecessária.

Foram preservados os algoritmos SQL e contratos de admissão das fontes. As
alterações são propriedade/namespaces de projeto, schemas e source() para
dependências entre repos. Os novos pipelines dlt têm identidades próprias; não
se copiou estado ou presumiu migração automática de checkpoints.

Matter/Tapo: bibliotecas portadas, dois DAGs de aquisição ainda por ligar a
interfaces operacionais revistas e aprovadas. Há 10 DAGs permanentes candidatos
e um temporário de arquivo; o alvo continua 12 permanentes e um temporário.
Todos os candidatos têm schedule manual, pausa inicial, opt-in e guard oficial.
Os guards de produção da baseline permanecem; DEV e cutover não estão qualificados.

## Validação comprovada e limites

- CLI do manager: PASS nos cinco consumidores, incluindo 38 contratos nativos
  preparados (dez Connections, sete worker/Pool, cinco runtimes e 16 acessos), sem aprovações herdadas.
- Parsing dbt de todos os 121 modelos: PASS, dbt 1.12.8/postgres 1.11.0, container
  existente de validação, sem rede, secrets ou acesso à base de dados. A análise inicial foi seguida pelos ensaios sintéticos descritos abaixo;
  não houve acesso a dados reais.
- Parsing Airflow 3.4.1 com as políticas oficiais: PASS nos 11 DAGs, com catálogo
  administrativo exclusivamente sintético no container; IDs globalmente distintos.
- Guard oficial rejeitou ausência de registo; mocks dos seis builds provaram
  opt-out sem credenciais, falha dbt propagada, artefactos por tentativa e ausência
  de password nos argumentos. Isso não constitui execução end-to-end.
- Testes unitários iniciais: 32 Telemetria e 49 Eletricidade PASS; a revisão mesh
  acrescentou dois testes Telemetry (34 no candidato atual); lint/scanner de secrets PASS.
- Source CI no GitHub: PASS nas main e air-dev dos cinco repos. Os runs e SHAs
  estão registados no JSON e no histórico dos consumidores.

Nenhum dado real foi migrado, nenhum secret/checkpoint copiado e nenhum deployment
foi ativado. Novos project_ids exigem registo e identidade read-only de origem,
runtimes compatíveis, recursos, credenciais e gates por ambiente. A proposta inicial de schemas em casa_tapo foi substituída pelo ADR PostgreSQL:
BDs canónicas por domínio em instâncias DEV/PRD independentes. casa_tapo e o arquivo
E-REDES em acounting são origens legadas preservadas, ainda sujeitas a reconciliação
e transferência validada antes do cutover.
Clima/Água/Disponibilidade têm agora testes nativos e builds sintéticos descritos
abaixo; continuam pendentes paridade e qualidade sobre dados reais.

## Ensaios adicionais executados nesta continuação

- Clima, Água e Disponibilidade: 22 modelos construídos duas vezes com dbt build,
  dez unit tests e 14 data tests por build, com replay idêntico. Comparação nativa
  EXCEPT ALL de 11 pares sobre inputs sintéticos: zero diferenças.
- Quatro escritas proibidas rejeitadas e CONNECT negado aos outros dois fixtures
  por role, sem superuser nas execuções dbt. Isto só prova as roles sintéticas.
- dbt test deliberadamente errado terminou com código não zero em cada projeto.
- Recorder: recuperação nativa dlt após remoção apenas do diretório descartável
  da pipeline de teste, cursor restaurado em 4 e cinco revisões de quatro eventos.
  Replay, correções/reversões, precisão, atrasos, watermark regressivo e permissões
  foram exercitados. Não foi transferido estado antigo da Casa.
- OpenLineage: processador oficial sobre artefactos reais dos builds sintéticos,
  60 eventos recolhidos em memória; identidade física dos datasets, parent sintético
  e filtragem de facets SQL/código verificados. Nenhum evento enviado ao Marquez.
- Limitação reproduzida: OpenLineage 1.55.0 no modo de artefactos ignora resultados
  isolados de unit_test. Os cinco helpers passaram a registar WARNING quando não
  há eventos. Não fabricar eventos nem repetir escritas para remediar observabilidade.
- A execução SQL detetou aliases lógicos longos que excediam o limite de nomes CTE
  do PostgreSQL. Os aliases source() foram abreviados nos quatro consumidores
  derivados; os identifiers físicos permaneceram iguais.

Relatórios sanitizados e hashes estão em airflow/docs/domain-validation-2026-12-16.json
nos três consumidores de domínio, recorder-validation-2026-12-16.json na Telemetria e
lineage-validation-2026-12-16.json nos três consumidores de domínio. Os artefactos
nativos dbt e logs de teste ficam em .private/ dos respetivos projetos. Os containers
PostgreSQL e redes exclusivos das fixtures foram removidos; nenhum serviço existente
foi parado ou alterado. Source CI apenas compila/scaneia fontes, não executa estes
ensaios de integração nem qualifica o deployment.

### Eletricidade e contratos adicionais

O consumidor home-electricity executou dois dbt build com 15 modelos, oito unit
tests e 28 data tests por build. Replay idêntico, cinco pares EXCEPT ALL com zero
diferenças, quatro escritas negadas e duas falhas deliberadas (unit/data test)
rejeitadas pelo dbt. As fixtures cobrem resets/gaps/mudança de origem/tempo
ambíguo, DST, energia não alocada, unidades/proveniência P410M, âncoras de
interrupção e capturas distintas do mesmo binário. JSON conserva zero linhas
posicionais. Nenhuma lógica E-REDES nova, ingestão real ou autenticação P410M.

No ensaio offline, OpenLineage produziu 58 eventos sobre o build e quatro sobre
a falha de data test, incluindo FAIL no dataset correto. Isto complementa a
limitação de unit_test, não a resolve. Não houve transporte nem acesso ao Marquez.
Relatórios em home-electricity/airflow/docs/domain-validation-2026-12-16.json e
lineage-validation-2026-12-16.json. As duas fixtures PostgreSQL exclusivas desta
continuação foram removidas após verificar ownership/IDs; artefactos conservados.

Os cinco contratos runtime usam type=python e requirements.lock, sem inventar uma
imagem aprovada. O manager mantém PENDING_CONTROL até rever o binding central
imutável; dbt/Airflow continuam nos ambientes da plataforma e Eletricidade exige
rclone oficial verificado. Os 16 acessos pedem oito volumes (cinco artefactos,
dois estado e um OAuth) e oito redes (cinco PostgreSQL e três Microsoft).
Não foram aprovados, provisionados ou submetidos como issues de recurso antes do
registo. Volumes são lógicos e precisam de binding físico isolado por ambiente.

O proprietário aprovou e foi aberto o pedido administrativo
[Airflow-Management #357](https://github.com/PedroMglo/Airflow-Management/issues/357)
para qualificar leitura Matter e secrets Tapo pelo mecanismo existente. O #21
implementou a generalização de Connections mas não habilitou esses acessos;
o #357 não concede recursos nem substitui o registo #355.

### Bootstrap completo de Telemetria

Os 84 modelos de home-telemetry executaram dois dbt build reais, com 135 data tests
e um unit test por build, numa fonte vazia com censos explícitos. Foram corrigidos
os ramos incompatíveis do UNION Recorder: a projeção atual tinha quatro colunas e
a histórica cinco; ambas preservam agora created, com contrato dbt enforced do
catálogo alinhado. O unit test verifica revisão mais recente, fallback e nulos.

Relatório: home-telemetry/airflow/docs/empty-projection-validation-2026-12-16.json,
com hashes e artefactos nativos privados. A fixture foi removida após validação de
ownership. Este ensaio prova bootstrap/SQL; não substitui paridade com valores,
histórico real, ID allocation populado, desempenho ou precisão numérica. Os avisos
do adapter sobre numeric sem precisão/escala permanecem visíveis nos logs.

Assim, os 121 modelos foram executados em fixtures separadas, com âmbitos diferentes:
84 em bootstrap vazio e 37 com os casos sintéticos de domínio documentados acima.
Não comprova integração cross-project, execução Airflow, entrega Marquez ou produção.

## Atualização normativa mesh — 16/12/2026

O [registo DEV #355](https://github.com/PedroMglo/Airflow-Management/issues/355)
foi concluído com source App read-only verificado para os cinco consumidores.
Não há manifestos efetivos, runtimes aprovados ou bindings PostgreSQL entregues
para estes IDs. Os PRs DEV #398/#399/#400/#403/#404 referem versões anteriores e
ficam por promover até revisão de fonte/base e gates. A CLI local antiga continua
sem evidência remota, pelo que o seu onboarding UNVERIFIED não contradiz o registo.

O [ADR PostgreSQL #26](https://github.com/PedroMglo/PostgresSQL-Manager/issues/26)
e [mapping #27](https://github.com/PedroMglo/PostgresSQL-Manager/issues/27) aprovam
DEV/PRD em instâncias independentes, nomes canónicos idênticos por domínio e
ambiente determinado pelo binding: home_telemetry, home_electricity, home_water,
home_climate e home_device_health para estes consumidores. casa_tapo e acounting
são origens legadas preservadas, não destinos do mesh. Os oito pedidos de destino
PostgreSQL foram corrigidos; os dois reads legacy mantêm o âmbito de origem.

O catálogo aprovado totaliza 16 DPs (13 prioritários e três condicionados),
incluindo Core e Knowledge coordenados pelos respetivos owners. Não confundir
repositórios, DAGs, modelos e Data Products. Climate, Water Leakage e Device
Reliability só ativam com cobertura real comprovada. A primeira implementação
usa apenas fontes existentes/autorizadas; não desenvolve nova recolha E-REDES.

Telemetry preserva os 84 modelos/lógica e adota raw/staging/intermediate, com 15
views candidatas em dp_iot_device_registry e dp_iot_observations. Dois manifestos
JSON Schema locais, default deny e publicação desativada por defeito. Duas builds
PG18.4/dbt1.12.8 passam 99 modelos, 161 data tests e um unit test cada; 34 testes
Python e parse dos cinco DAGs com políticas d64 do manager também passam.
Aliases nativos não resolvidos substituem URIs fixas da Casa; nenhum Asset foi
emitido. Não equivale a publicação, lineage ligado, no-op ou execução live.
Artefactos e limitações: home-telemetry/airflow/docs/mesh-validation-2026-12-16.json.

### Pedido nativo da revisão Telemetry

A única submissão [run 49865627994](https://github.com/PedroMglo/Airflow-Management/actions/runs/49865627994)
passou planeamento, App token e checkout privado read-only. Falhou no manager,
`deployment_requests.py:651`, ao consultar a permissão administrativa do ator
(HTTP 403). Nenhum issue/sucessor foi criado para o SHA ffa0f2c; os pedidos antigos
mantêm as identidades anteriores. A sessão do manager recebeu a evidência; não
se repetiu a Action nem se contornou o gate com credenciais pessoais. O problema
não é falta de minutos ou falha da source CI. Os bindings reais continuam pendentes.
O PR PostgreSQL #36 é prova de instâncias/restauro em fixtures, não entrega DEV/PRD;
#29/PR #35 tem COPY/FDW sintéticos em revisão, sem decisão operacional de transporte.

A sessão do manager esclareceu que a seleção explícita `commit_sha` é reservada a
rollback/reativação. Iniciou a descoberta forward normal, sem esse parâmetro:
[run 49866225459](https://github.com/PedroMglo/Airflow-Management/actions/runs/49866225459).
Este segundo run também falhou, agora no POST de criação do issue
(`deployment_requests.py:519`, HTTP403), não no teste de administrador. Nenhum
pedido/sucessor novo foi criado. A sessão responsável recebeu este erro distinto;
esta sessão não fez um novo dispatch nem criou o issue à margem do fluxo nativo.

### Recuperação confirmada do fluxo nativo

A única repetição controlada da sessão do manager, [run 49867074479](https://github.com/PedroMglo/Airflow-Management/actions/runs/49867074479),
passou na main protegida 2e506f3 sem alterar permissões ou gates. A causa do POST
403 anterior não ficou estabelecida; não atribuir retroativamente uma causa.
Foi criado o [pedido #415](https://github.com/PedroMglo/Airflow-Management/issues/415)
e o [PR #416](https://github.com/PedroMglo/Airflow-Management/pull/416), somente
projects/dev/home-telemetry.json, air-dev no SHA ffa0f2c5a1177c376e96ed4e205410c70dd115bc.
Origem/estrutura/contratos/dependências/secrets PASS; route/deployment/platform-required
verdes no head 970be93. Revisão administrativa humana nativa pendente, pedida ao
proprietário. Nenhum recurso, runtime ou execução PRD aprovado por esta evidência.
O merge-only/v1 autoriza só o manifesto; parsing/runtime/autorizações/aplicação
seguem os gates próprios. #395/#398 continuam vinculados à versão anterior;
a reconciliação cabe ao fluxo nativo, sem fechar/superseder manualmente.

### Manifesto DEV integrado e interfaces ainda pendentes

O proprietário reviu/integrou o PR #416 nativamente em 16/12/2026 às 18:08:15Z.
Apenas o manifesto DEV/ffa0f2c está aprovado; runtime, recursos e aplicação ainda
precisam de qualificação/entrega/verificação próprias. Não é admissão PRD.
A sessão do manager foi notificada, sem dispatch paralelo desta sessão.

O [inventário de interfaces](telemetry-consumer-interface-gap-2026-12-16.md) e o
[JSON](telemetry-consumer-interface-gap-2026-12-16.json) identificam 32 referências
nos quatro derivados para 22 relações únicas upstream. Quinze referências têm
interface candidata; quinze referências históricas e duas de recibos Tapo não
têm interface governada. Não mapear versões congeladas para atuais, eliminar
modelos de paridade, publicar blobs raw ou abrir schemas privados por conveniência.
Falta provar a última publicação SQL validada e estável; views sobre intermediates
mutáveis e emissão de Assets pós-run não garantem isoladamente essa propriedade.
O inventário não concede acessos, cria projeções, escolhe transporte ou altera dados.

## Sequência que permanece necessária

1. Consumidores: completar no-op/hash/revisões/remoções/ACL e processamento seletivo;
   validar dados povoados, histórico, precisão e recuperação sem reset de checkpoints.
2. Fechar interfaces publicadas e o transporte incremental versionado do
   [PoC #29](https://github.com/PedroMglo/PostgresSQL-Manager/issues/29). Provisionar e ligar o transporte das
   projeções locais refs já adaptadas nos quatro derivados; sem ler schemas internos de
   Telemetry, SQL cross-database ou FDW nos domínios. Manter modelos de paridade.
3. Plataforma/PostgreSQL: provisão e verificação por contratos de instâncias,
   Connections/roles, runtimes imutáveis, Pools, volumes e rede de cada ambiente.
   #357 mantém a qualificação de acesso restrito Matter/Tapo. Sem herdar grants Casa.
4. DEV real: full/incremental/backfill, concorrência/recuperação, reconciliação,
   permissões negativas, estado operacional de falhas dbt, alertas, publicação de
   Assets apenas após alteração/commit/qualidade e grafo/privacidade/resiliência
   OpenLineage no Marquez. Provar cobertura antes de ativar os três condicionados.
5. Promoção por contratos e revisão PRD separados; cutover e rollback comprovados
   segundo [#30](https://github.com/PedroMglo/PostgresSQL-Manager/issues/30). Retirar
   bindings antigos e só então remover os ficheiros inventariados do consumidor Casa.

Há trabalho nos consumidores e dependências externas; não estamos apenas à espera
de aprovações. As correções de contratos ainda não entregam recursos. E-REDES mantém
somente a funcionalidade existente, no runner/coletor cloud e repositório original.

## Retirada autorizada do consumidor antigo

Inventário concreto: [airflow-consumer-retirement.json](airflow-consumer-retirement.json).
Não foi executada a remoção: falta demonstrar paridade funcional/de segurança,
recuperação, qualificação DEV e promoção controlada dos substitutos e retirar os
bindings antigos através da governação do manager. A criação dos repos não basta.

Depois desses gates, remover airflow/ e o workflow exclusivo de consumidor,
ajustar CI/hooks/README e retirar o registo Casa. Manter evidência de migração
em docs/migration/. Não apagar dados, secrets, estado, histórico, branches ou
worktrees. O coletor, runner e workflows E-REDES cloud e os serviços operacionais
continuam no repositório atual. Nenhuma intervenção do host foi efetuada.

## Armazenamento e assinatura

Checkouts novos em /home/pmglo/Projects/<repo>, owner do respetivo projeto, T1
interno até conclusão revista/cutover e janela de rollback. Os containers foram
descartáveis, sem rede, volumes de produção ou Docker socket no container.
Locks foram resolvidos offline com constraints da baseline, sem atualização de
versões ou instalação global. Commits locais usaram a dispensa expressa de
assinatura por comando; hooks/configuração global não foram desativados e esses
commits não são apresentados como assinados. Gates de release continuam próprios.

## Organização GitHub revista

A milestone original [Migration — Airflow 3 + dlt + dbt](https://github.com/PedroMglo/home-infrastructure/milestone/1)
foi atualizada para os cinco consumidores. O [issue #37](https://github.com/PedroMglo/home-infrastructure/issues/37)
passa a acompanhar a separação por caso de uso e a retirada condicionada do bundle
antigo; o seu registo histórico foi preservado. Mantêm-se 29 issues abertos e um
concluído: testes sintéticos não justificam encerrar paridade/cutover/retirada.
A conclusão histórica #12 diz respeito à baseline Casa, não ao onboarding dos novos IDs.

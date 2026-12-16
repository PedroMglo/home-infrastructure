# Consumidores por caso de uso — execução de 16/12/2026

Cinco repositórios privados criados na organização PedroMglo-Labs, plano Free.
A App dedicada foi verificada e CONSUMER_ORG definido no consumer-bootstrap.
Os cinco planos do workflow passaram. O proprietário recusou plano pago e
autorizou explicitamente privados sem os rulesets indisponíveis. Usou-se a
alternativa de onboarding manual privado documentada no manager, com CLI oficial
1.1.2 do commit e4558a8c077fe7e5a30a840131d4ad55c5646286. Não se alterou o manager,
a faturação, a visibilidade do repo antigo ou qualquer serviço.

## Código publicado

main contém a estrutura oficial inicial; air-dev contém a portabilidade candidata.

| Repo | SHA air-dev | Modelos | DAGs candidatos |
| --- | --- | ---: | ---: |
| [PedroMglo-Labs/home-telemetry](https://github.com/PedroMglo-Labs/home-telemetry/tree/air-dev) | `537cc736ebbd16c890c89fd601aa33096cf18c33` | 84 | 5 |
| [PedroMglo-Labs/home-electricity](https://github.com/PedroMglo-Labs/home-electricity/tree/air-dev) | `d2eb6d49c423c327d7cf82b7546027646bc60b3e` | 15 | 3 |
| [PedroMglo-Labs/home-climate](https://github.com/PedroMglo-Labs/home-climate/tree/air-dev) | `a59f59802f78205768b067a34ae5a9b05afede1f` | 18 | 1 |
| [PedroMglo-Labs/home-water](https://github.com/PedroMglo-Labs/home-water/tree/air-dev) | `482c6fbfc75c4f852b45549e922829c1d76580bc` | 2 | 1 |
| [PedroMglo-Labs/home-device-health](https://github.com/PedroMglo-Labs/home-device-health/tree/air-dev) | `6ea4a26a0c8013aff84b1f7341e4f17305b3d552` | 2 | 1 |

Os 121 modelos incluem variantes históricas de paridade, não apenas os outputs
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
- Testes unitários: 32 Telemetria e 49 Eletricidade PASS; lint/scanner de secrets PASS.
- Source CI no GitHub: PASS nas main e air-dev dos cinco repos. Os runs e SHAs
  estão registados no JSON e no histórico dos consumidores.

Nenhum dado real foi migrado, nenhum secret/checkpoint copiado e nenhum deployment
foi ativado. Novos project_ids exigem registo e identidade read-only de origem,
runtimes compatíveis, recursos, credenciais e gates por ambiente. A topologia
proposta usa casa_tapo com schemas próprios; o arquivo antigo E-REDES em acounting
permanece intacto e precisa de reconciliação/transferência validada antes do cutover.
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

## Sequência que permanece necessária

1. Registo DEV e checkout privado read-only dos cinco IDs: pedido administrativo
   [Airflow-Management #355](https://github.com/PedroMglo/Airflow-Management/issues/355),
   aprovado pelo proprietário para abertura. Não aprova recursos ou produção.
2. Confirmar topologia e isolamento DEV: base/schemas/roles/Assets, runtimes imutáveis,
   volumes, rede e secrets. Os DAGs ainda conservam o guard de produção da baseline;
   adaptar e testar a qualificação DEV após definição do destino autorizado.
3. Submeter/decidir/entregar os contratos nativos de cada identidade, sem herdar grants
   Casa; o CLI local PASS não representa aprovação nem entrega.
4. Concluir aquisição Matter/Tapo através de interface oficial/limitada autorizada;
   limites em home-telemetry/airflow/docs/acquisition-boundaries.md. Não montar a
   configuração HA completa nos workers, não criar scheduler/runner alternativo.
5. DEV real: full/incremental/backfill, concorrência/recuperação, reconciliação de
   dados antigos, permissões negativas, estado operacional de falhas dbt, alertas,
   Assets e grafo/privacidade/resiliência OpenLineage no Marquez.
6. Promoção por contratos e revisão, cutover e rollback comprovados; retirar bindings
   antigos e só então remover os ficheiros inventariados do consumidor Casa.

Não estamos dependentes apenas de aprovações: os pontos 2, 4 e 5 incluem trabalho
nos consumidores e testes que ainda não foram realizados. E-REDES permanece limitado
à funcionalidade existente; o runner/coletor cloud fica no repositório original.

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

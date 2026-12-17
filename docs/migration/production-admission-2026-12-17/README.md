# Preparação PRD — executar o caminho crítico

Prioridade explícita do proprietário: passar os consumidores a produção.
A VPS/runner PRD está online. O primeiro consumidor a preparar é Telemetry,
fundação dos restantes; preparar Electricity em paralelo onde não depende de
Telemetry. Preservar o coletor E-REDES cloud e migrar só o já desenvolvido.

## Trabalho concreto preparado

- Consumer Telemetry #8, DRAFT, main ← release/production-07358c0; versão congelada
  07358c0, CI49950821302 SUCCESS. Não há merge, alteração de main ou deployment.
- manager-production-registration.proposed.md contém o único pedido administrativo
  faseado para os cinco consumidores. Não há registo PRD equivalente; #355 é DEV.
- contract-source-references.json aponta para os onze contratos nativos Telemetry
  dessa source. As somas são hashes de ficheiro para revisão, nunca fingerprints
  de aprovação. O bot calcula estes últimos no ambiente e binding efetivos.
- home-telemetry-prd-security-exception.proposed.yml é uma proposta nativa v1
  manager-only, schema validado. Não pertence ao consumidor e não é uma decisão
  de risco ou elegibilidade da imagem. A publicação requer o fluxo administrativo
  do manager e a decisão PRD específica. DEV não concede produção.

## Sequência mínima de execução

| Passo | Próxima evidência | Responsabilidade |
|---|---|---|
| Concluir DEV de Telemetry | PostgreSQL recursos/PKI/bindings e PRE/POST, dados/qualidade/recuperação | Operadores PG/plataforma; Casa executa o caso autorizado |
| Congelar a release | Mesmo SHA literal qualificado em DEV e publicado na main | Casa e revisão do proprietário |
| Registo administrativo PRD | Repositório/main/origem read-only e metadados registados | Manager, pedido proposto após revisão prévia |
| Elegibilidade do runtime PRD | Imagem/lock/relatório exatos, decisões e gate de imagem válidos | Manager e autoridade humana |
| Recursos de dados PRD | Catálogo/roles/Connection/Pools/volumes/secrets/rede e recibos próprios | Autoridades PG/Airflow pelos contratos existentes |
| Request Deployment PRD | Manifesto do mesmo SHA e checks nativos válidos | Fluxo existente, uma execução após verificar concorrência |
| Execução e cutover | Reconciliação, segurança, lineage/alertas, Assets, desempenho/rollback | Casa; ativação faseada pela evidência |

Registo, revisão de source, qualificação do runtime e preparação de bindings podem
avançar em paralelo. Não esperar um pelo outro para preparar a revisão, nem
alterar uma autoridade com lote selado ativo. Reserve a próxima janela segura
Telem depois do lote Knowledge já em curso. Não repetir builds/testes isolados
que já passaram e não substituir gates operacionais por esses resultados.

## Identidade do código e gates

promotion_checks.py exige o mesmo commit, slug, lock, componentes, tasks, DAGs,
artefactos e validação compatível, com recibo DEV PASS efetivo e projeto enabled.
Árvore igual não basta. Main f299983 é ancestral de 07358c0, permitindo FF
tecnicamente. Usar PR para revisão/CI e o procedimento suportado. Se o processo
produzir merge SHA M, publicar M em air-dev e recolher a qualificação DEV M antes
de PRD. Não fazer force-push, alterar proteções ou inventar prova de promoção.

A imagem 079967d foi observada com production_allowed=false. Esta proposta não
muda essa flag. Conserva a versão/lock e quatro findings; a remediação continua
fora desta migração conforme decisão do proprietário. A eventual exceção PRD
proposta expira em 15/01/2027 23:59 UTC e está limitada aos cinco DAGs e artefacto
exatos, com imagem/lock/relatório resolvidos pelo fluxo central. Aprovação do
onboarding não é aprovação dessa exceção. O operador qualifica a produção pelos
gates existentes; nenhuma alteração de política ou waiver é feita pela Casa.

## Binding e isolamento

A autoridade PG PRD tem só metadados no último readback. Para Telemetry reutilizar
os seis JSON nativos como pedidos da origem main, com instância/scope/recibos e
PKI PRD novos. Base e roles mantêm os nomes canónicos. Não copiar estado dlt,
volumes ou credenciais DEV para PRD, nem assumir que um certificado assinado
pela mesma CA está isolado entre ambientes. Comprovar isolamento com testes.
Grants de schema dlt/dbt e publicação energy_feed são fases próprias.

As Connections legacy/Recorder exigem origem autorizada. Não inventar snapshot
DEV ou permissões PRD. A Connection de publicação energy_feed precisa dos seus
recursos/bindings. Não ampliar acessos por ter adicionado um projeto ao registo.

Artefactos e fonte em Git são propostas/referências sem secrets. Nenhuma query,
DDL, credencial, emissão, manifesto, runtime, binding ou proteção foi alterado
para preparar este pacote. Não foi disparado novo workflow ou DAG.


Tuplo imutável a rever pelo fluxo central para Telemetry:

- Imagem: sha256:079967d254a38c8a5de88fec2fd677eda552d6b57e6b1ca81f698f2482aaf7a7.
- Lock: 2a1fcdda7d493114f521f1079dadd409e6439cc8e5e78d6fef139c940ac02e65.
- Relatório de dependências: 09fee5294d0039968ec89ec2e1b37b1e876fd332fad19b57d2518a5e194f2ee2.
- Evidência pública: docs/evidence/DEPENDENCY-AUDIT-HOME-TELEMETRY-DEV-SUCCESSOR.json
  do manager; os relatórios brutos permanecem privados. Não foram reabertos.

A referência do leitor existe ao nível do repositório, atualizada em16/12 às
15:50:30 UTC; não existe uma cópia no environment production na consulta feita.
Isso não é bloqueio por si: GitHub Actions pode usar a referência do repositório.
Validar o checkout efetivo no fluxo, sem ler/copiar chaves.


## Pedido aberto após revisão prévia

O proprietário aprovou explicitamente a abertura em17/12. Publicado o issue
Airflow-Management #512 às09:25:20 UTC, engineering/milestone2, com o texto exato
revisto em92ec63b. A sessão do manager recebeu o pedido para preparar o registo
PRD faseado. Isto não é aprovação de risco, runtime, recursos, DDL, deployment
ou execução. A source/release073 e PR consumidor#8 continuam estáveis.

O PostgreSQL#58 foi integrado pelo owner em a46d5b7 às09:13:40; o preflight dos
seis recursos é coordenado pela sessão responsável, sem operações concorrentes
Casa/PRD desta sessão. A seleção DEV073 foi publicada pelo PR#510 para que os
pedidos corrigidos fossem reconciliados. Nenhuma descoberta ou execução PRD
foi disparada para abrir este pedido administrativo.

## Registo Telemetry PRD integrado

O proprietário integrou o PR #516 em 17/12 às 09:52:39 UTC, commit
c0b0bf3be920cc63bba8778dfe52906555f9dae0, com platform-required PASS no head
cd44545. O âmbito é apenas o registo da origem Telemetry em production;
os outros quatro consumidores continuam DEV-only nesta alteração.

O readback após o merge confirmou main do consumidor ainda em f299983
(scaffold) e PR #8 OPEN/DRAFT, head 07358c0. A source ainda não foi promovida.
A sessão do manager foi avisada para acompanhar a descoberta automática e não
tratar uma seleção do scaffold como qualificação ou promoção válida. Nenhum
novo dispatch foi feito pela Casa. Este merge não concede recursos, runtime,
risco, DDL, execução ou prova de deployment PRD.

O preflight nativo PostgreSQL dos seis pedidos DEV passou; a execução concreta
continua sujeita à autorização solicitada pela sessão operadora. Não foram
inferidos recibos CONNECT, emissão mTLS ou acesso às origens a partir desse teste.

## Execução PostgreSQL DEV autorizada pelo proprietário

Em resposta à pendência concreta, o proprietário declarou «eu autorizo, temos
ue avançar para prod». A autorização foi transmitida à sessão operadora para
uma execução do lote DEV já revisto no PG #58: home_telemetry, owner NOLOGIN,
duas roles LOGIN e dois grants CONNECT, vinculados aos seis pedidos da source
07358c0. Antes de executar, o operador confirma preflight, janela e recibos
existentes para evitar repetir uma operação concluída noutra sessão.

A Casa não executa DDL em paralelo. A autorização não foi interpretada como
DDL PRD, emissão PKI ou dispensa de gates. O resultado e os recibos ainda não
foram verificados por esta sessão. O transporte suportado das provas DEV para
a VPS continua a ser uma dependência central, separada desta operação.

## Lote DEV concluído e recibos conferidos

O run PG 50038207759 terminou SUCCESS; o operador confirmou os seis pedidos
VERIFIED/fechados e os recursos criados. A Casa verificou independentemente
os dois recibos CONNECT com a função nativa do pin 16438ea, revisão esperada
7361442, chave pública confiada e ambiente dev: assinaturas, scope e freshness
PASS na hora real, sem alargar o limite de duas horas. Isto não prova acesso
TCP/TLS pelo worker ou grants nas camadas de dados.

A proposta seguinte está em ../telemetry-pki-dev.proposed/. A política do alias
PKI e a prova completa da CA ainda faltam; não foram materializados contratos
ou pedidos de emissão, e a source do consumidor não foi alterada.

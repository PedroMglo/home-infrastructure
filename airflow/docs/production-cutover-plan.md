# Entrada em produção e retirada legacy — 14/12/2026

O proprietário autorizou avançar para produção. O
[preflight observado](production-preflight-2026-12-14.json) ainda rejeita a
prontidão: falta inscrição Casa/production e aplicação da exceção de risco já
autorizada ao runtime de produção. A falha Microsoft do preflight inicial foi
superada nesta verificação: HTTP 200, refresh oficial persistido e leitura por
segundo processo PASS às 18:19. Ver [recibo](onedrive-oauth-functional-2026-12-14.json).
Não houve ativação de DAGs de negócio ou alteração das branches operacionais.

## Atualização posterior — contratos e preflight

O registo e o manifesto de produção já foram integrados (#214/#219/#236 do
manager), com fonte `80d97c5`. As 16 autorizações de recursos foram integradas
no #255; a política de aceitação exata da imagem e a leitura imutável do
relatório foram integradas nos #256/#259. O preflight nativo index-only
passou com 17 contratos, preservando os 31 matches e a validade das exceções.
O pedido nativo adicional IMAGE-SECURITY é o manager #262; o seu registo
independente ainda precisa de integração. Ver o
[recibo administrativo](production-runtime-acceptance-2026-12-14.json).

Os seis certificados e inputs de credenciais estão preparados privadamente.
Não foram instalados no backend de produção, não houve rotação de passwords
nem retirada de acessos DEV. A transição prevê retirar só a Casa da
conformance, confirmar drain, guardar rollback privado e validar os acessos
PRD pelo provider oficial. PostgreSQL, VM e o coletor cloud são preservados.
A sequência abaixo conserva o plano completo; os pontos administrativos
acima já concluídos não devem ser pedidos novamente.

## Atualização — transição autorizada e recuperação DEV pendente

Os PRs #264 e #265 foram integrados. A deploy key PRD exclusiva está registada
read-only e o snapshot do SHA aprovado passou no mecanismo nativo. O plano
`gitops_deploy.py --plan` em `aab2265` avançou até PRE-11 e devolveu apenas
PENDING_CREDENTIALS para as seis Connections Casa. Os 17 contratos estão
autorizados; isto ainda não verifica recursos entregues ou PRE/POST operacional.

A aplicação de DEV foi bloqueada pelo recibo anterior ROLLED_BACK_PAUSED,
com alvo `abbaee1` e snapshot anterior preservado. A recuperação dessa
transação pertence ao owner do manager e está registada no
[issue #20](https://github.com/PedroMglo/Airflow-Management/issues/20#issuecomment-7715006559).
Não substituir o recibo por PASS sem recuperação efetivamente verificada.

A transição dos seis acessos foi autorizada após drain e tem rollback privado
preparado. Aguarda a aplicação efetiva da retirada de Casa/conformance:
passwords, acessos DEV e perfil OAuth permanecem inalterados. Os dez DAGs DEV
estão pausados, sem runs ativos; PRD ainda não tem DAGs Casa. Ver
[recibo desta transição](production-transition-blocker-2026-12-14.json).

## Atualização — 15/12, execução nativa e qualificação restante

A recuperação DEV foi concluída em `dd0b593`: Casa/conformance disabled, sem
DAGs/runs ativos e sem o worker anterior. A transição autorizada foi aplicada:
seis passwords rodadas, certificados e inputs PRD instalados, seis entradas
de negócio retiradas do backend DEV e rollback privado preservado. Não houve
alteração de grants, schemas ou dados.

O workflow manager `49424327513` verificou os 17 recursos, incluindo conectividade
nativa das seis Connections PostgreSQL no worker dedicado. A promoção depois
falhou em PRE-08 (incremental), PRE-09 (dbt_quality) e PRE-10
(integration/regression/quality), por ausência de qualificação DEV do mesmo SHA.
Parsing, unit tests isolados, runtime, autorizações e recursos passaram.
O rollback automático conservou a produção anterior e deixou a transação em
ROLLED_BACK_PAUSED. Não se executou negócio nem se transferiu OAuth.

A Casa precisa de qualificar os módulos reais em development isolado. O leitor
de evidência do manager exige runs DEV do mesmo SHA e artefactos nativos;
hoje pressupõe dlt e dbt em cada DAG e diretórios UUIDv5(run_id)/dbt ou dlt.
A Casa separa ingestão/transformação e preserva artefactos por DAG/run/task/
tentativa. Compatibilizar esse contrato com o owner do manager no issue #20,
sem fabricar PASS ou dispensar checks, antes de adaptar os consumidores.
Depois recuperar PRD pelo mecanismo nativo revisto e repetir os gates.
Ver [recibo](production-qualification-blocker-2026-12-15.json).

## Sequência executável e responsáveis

1. **Runtime — decisão do proprietário tomada; manager aplica o contrato.**
   Manter o runtime v2 e distribuições oficiais; o proprietário reiterou aceitar
   as vulnerabilidades conhecidas e adiar a correção para outra milestone que
   irá criar. Não adotar o downstream nem voltar a condicionar a migração à
   remediação. Foi preparado o [Security Exception Contract v1 de produção](production-security-exception/README.md),
   validado nativamente e vinculado à imagem/lock exatos. O manager publica e
   processa a exceção pelo fluxo existente, aplicando-a à política efetiva de
   produção. A aprovação conformance anterior não satisfaz esse âmbito técnico.
   Preservar os findings e os restantes gates; não simular um audit limpo.
2. **Ambientes — autoridade administrativa do manager.** Registar os ambientes
   necessários e o perfil de execução autorizado. O contrato existente usa
   `air-dev`/development e `main`/production; o registo histórico `airflow` é de
   conformance. Os autores não se inscrevem nem se concedem privilégios através
   de `project.yml`. Coordenar no issue existente manager #20, sem criar um
   formato novo de pedido ou substituir aprovação por comentário.
3. **Recursos — contratos nativos, por ambiente.** Rever manifesto, Connections,
   Pools, runtime, volumes de estado/artefactos/OAuth e rede para o destino
   autorizado. Preparar portabilidade apenas onde justificada; valores literais
   de Connection não são substituídos pelo manager. Qualquer alteração do pedido
   ou dos bindings gera o hash aplicável. Os 17 contratos conformance não passam
   automaticamente para DEV/PRD. Usar descoberta, issues e PRs nativos, sem
   duplicar manualmente pedidos ou reutilizar secrets de outro ambiente.
4. **Microsoft — prova funcional conformance concluída; manter validação operacional.**
   O #46 está fechado. HTTPS/TLS, refresh rclone persistido e leitura por segundo
   processo passaram no worker atual, sem tocar no coletor cloud ou originais.
   Não repetir aprovação/consentimento deste recurso por causa do histórico de
   timeouts. Verificar de novo no ambiente de produção autorizado e cobrir rotação
   DNS nos testes operacionais; a prova atual não concede acesso nesse ambiente.
5. **Qualificação — Casa, em ambiente e destinos autorizados.** Executar os gates
   de parsing/policies/runtime e a referência sintética isolada. Qualificar as
   migrações em shadow contra uma baseline recuperável, com ingestão incremental,
   replay, dados atrasados, deduplicação, schema evolution, recuperação de estado,
   builds/testes dbt e reconciliação por origem/janela. Os DAGs reais exigem hoje
   ambiente production: não mudar Variables ou guards para os executar sob a
   exceção atual. A qualificação anterior à promoção de main precisa de percurso
   explicitamente autorizado e testado; este ponto não está resolvido apenas
   por existir uma referência sintética ou uma branch nova.
6. **Aceitação operacional — Casa e owners das interfaces.** Validar Recorder,
   Matter/Tapo e ficheiros autorizados; lineage conectado no Marquez, alertas
   recebidos, qualidade, desempenho, concorrência, reinícios e recuperação.
   Distinguir os testes contra fixtures dos testes com interfaces reais.
7. **Promoção de código — PR revisto, sem perda de operação.** Preparar sucessão
   integral de main a partir de airflow após qualificação/paridade, preservando
   históricos e ferramentas domésticas. Rever workflows e referências E-REDES
   antes do merge: o coletor continua cloud, não passa a DAG Airflow. Fixar o SHA
   aprovado e runtime; submeter os oito campos do Deployment Contract v1 e as
   provas exigidas. Aprovação de recursos não é aprovação desse deployment.
8. **Cutover — um writer, consumidores e rollback.** Fazer snapshot final e
   reconciliação da janela; ativar apenas os processos aceites, validar PRE/POST
   nativos e promover consumidores progressivamente. Demonstrar rollback de
   código/runtime e tratar dados, schemas e checkpoints separadamente. A PIF não
   é reativada automaticamente como estratégia de rollback.
9. **Retirada — lista exata e autorização após paridade.** Revalidar o
   [inventário local](../../docs/migration/retirement-plan.md), dependências Git,
   dados privados, retenção e owners dos recursos partilhados. Só depois executar
   remoções/revogações concretamente aprovadas, mantendo PostgreSQL, VM/HA,
   coletor cloud, dados/histórico e recuperação. Alterações persistentes do
   anfitrião exigem fontes e commit em sysworkspace.

## Recuperação já demonstrada e limites

O backup PostgreSQL de 04:54 foi realmente restaurado às 17:57 num cluster
descartável sem rede/portas, em tmpfs: 19 bases e comparações de dados/sequências
PASS em 14,37 segundos. `casa_tapo`: 37 tabelas COPY, 180 163 registos;
`acounting`: 12 tabelas COPY, zero registos. Ver
[recibo sanitizado](backup-restoration-2026-12-14.json).

Isto valida a recuperação desse arquivo, não a baseline final nem a recuperação
completa da casa. Faltam os objetos/identidades criados depois do backup, os
ficheiros privados e identidades/VM, a consistência entre fontes, ACL/schema e
consumidores, RPO/RTO aceites e o ensaio de rollback de dados/checkpoints. Nenhum
arquivo existente foi eliminado e nenhum dado em uso foi restaurado.

Foi também validada uma cópia independente dos objetos Git: 13 referências e
os sete HEADs de worktrees, `git fsck --full` PASS, zero hardlinks/alternates.
[Recibo](git-recovery-validation-2026-12-14.json). O checkout ativo continua
dependente do Git comum antigo; ficheiros privados, alterações não commitadas,
objetos apenas em reflogs e commits posteriores exigem preservação separada.
A cópia no mesmo disco não substitui recuperação noutro dispositivo.

## Issues existentes e ordem

#11/#13/#14 e manager #20/#46/#163 desbloqueiam os recursos/segurança e o percurso
de qualificação. #9/#15 fixam baseline e recuperação. #16–#26 validam cada fluxo;
#27/#29–#32 validam operação, lineage, integração, recuperação e paridade. #33
trata cutover, #37 a sucessão de main coordenada com esse cutover. #28/#34–#36
concluem inventário, retirada e certificação. Não fechar estas issues por um
status administrativo, teste sintético ou container saudável.

Referências do contrato: [governação de ambientes](https://github.com/PedroMglo/Airflow-Management/blob/eafe97b63350a9298c10a50b80a7e2701a91b755/docs/ENVIRONMENT-GOVERNANCE.md),
[Deployment Contract v1](https://github.com/PedroMglo/Airflow-Management/blob/eafe97b63350a9298c10a50b80a7e2701a91b755/contracts/v1/deployment.schema.json).

# Casa — projeto completo e migração de dados

A branch órfã airflow é a origem canónica de deployment, independente de main/dev.
O proprietário autorizou consolidar nesta branch os componentes públicos do
projeto completo, preparando a futura sucessão de main. Manter aplicação,
blueprints, ferramentas operacionais, documentação e testes fora do bundle de
dados. Testes acompanham as fontes também numa futura main; a antiga restrição
de os manter exclusivamente em dev não se aplica a esta consolidação.
Não promover/renomear branches nem mudar a branch por defeito nesta etapa.
Novo código de dados permanente pertence aos consumidores PedroMglo-Labs. Esta
branch conserva a baseline e registos/ajustes de retirada. Não alterar serviços, branches ou
dados operacionais para testar. Preservar a referência sintética, desativada por defeito em produção.
O Airflow-Management em construção é o owner
do contrato, runtimes, Connections, Pools e promoção; não o modificar daqui.
Manifestos só pedem recursos e nunca autorizam acessos.

Sem dependências PIF. Sem scheduler/runner/checkpoint/ledger próprio.
Preservar dados históricos e serviços Home Assistant/Recorder/Matter.
Mudanças persistentes do host pertencem a sysworkspace, com fontes e commit.
Segredos, perfis, dados privados e outputs ficam fora de Git.
Hooks permanecem ativos. O proprietário dispensou expressamente a assinatura
de commits durante esta tarefa de migração, por se ausentar. Usar apenas a
opção por comando git -c commit.gpgsign=false; não alterar configuração global
ou políticas do manager/GitHub. Não declarar esses commits assinados/verificados.
Requisitos de assinatura para publicação/deployment continuam gates externos.
O código HA Container preservado é histórico e não gere a VM atual. Não reativar
serviços legacy nem aplicar o home.json histórico durante os testes. Exceção expressa do proprietário nesta sessão: a recolha E-REDES mantém o
GitHub Actions/runner cloud e a entrega no OneDrive, sem depender do PC. Não criar
um DAG Airflow concorrente para a recolha. Airflow assume apenas ingestão dos
originais e processamento posterior. Preservar os workflows cloud operacionais
atuais; a proibição de scheduling paralelo mantém-se para os restantes fluxos. O inventário docs/migration/source-inventory.json distingue fontes
integradas, funcionalidades ainda em migração e artefactos locais preservados.

Owner de fontes, testes e state: Casa Inteligente. Worktree interno T1,
retido até revisão de integração/rollback. Os worktrees anteriores de migração e
integração conservam os seus locks Git; não os remover por esta consolidação. Fixtures
descartáveis de testes são T2, exclusivamente sintéticas. Nenhum artefacto
externo, build volumoso ou eliminação de recursos existentes foi autorizado.

## Pedidos ao Airflow-Management

Em 19/12/2026, o proprietário confirmou «eu aprovo sempre» no âmbito da
entrega dos recursos e conclusão desta migração. Prosseguir com a preparação,
submissão, entrega e verificação dos lotes necessários já definidos pelos
contratos, sem pedir uma nova confirmação em chat por cada draft ou lote.
Esta autorização inclui integrar autonomamente PRs desta migração quando os
checks e as revisões exigidas estiverem válidos, não faltar um ato obrigatório
do proprietário e a janela de integração estiver coordenada. Não pedir nova
autorização em chat depois de uma revisão nativa válida.
A revisão humana ou ação nativa que o GitHub efetivamente exigir continua a
ser feita pelo proprietário: comunicar apenas o link e a ação necessária,
sem simular essa identidade nem repetir o pedido de autorização em chat.
Manter o âmbito dos contratos e os gates de execução; a retirada de dados,
revogação de acessos e cutover seguem o inventário e as decisões já definidos.

Por instrução expressa do proprietário, dependências da plataforma usam os
contratos obrigatórios já definidos no manager e o respetivo fluxo nativo.
Não criar issues genéricos/manualizar pedidos de recursos nem contornar gates.
Qualquer issue de outro tipo no manager exige revisão e aprovação prévia do
utilizador, com proposta concreta preparada. Continuar as partes independentes
sem alterar o trabalho concorrente da plataforma.

O coletor cloud existente é preservado em energy/eredes/ e .github/; não pertence
ao GitDagBundle. Os workflows têm defaults main (controlador) / dev (coletor).
Na branch airflow continuam bloqueados por defeito. A transição preparada usa
as variáveis nativas EREDES_CONTROLLER_BRANCH e EREDES_COLLECTOR_BRANCH; não as
alterar nem mudar default branch, trust OIDC ou credenciais durante testes locais.
Consultar energy/eredes/docs/cloud-branch-transition.md antes de qualquer ativação.
Não reativar os jobs antigos de promoção/release HA Container. A fonte operacional
cloud continua nas branches atuais até uma transição separada e autorizada.

## Orientação atual — consumidores por caso de uso (16/12/2026)

O proprietário decidiu separar os consumidores de dados em repositórios por caso
de uso na organização PedroMglo-Labs. Cada repo pode ter vários DAGs do mesmo
caso. O restante projeto, serviços e coletor E-REDES cloud ficam neste repo. Esta
orientação substitui o objetivo anterior de fazer do bundle Casa consolidado o
único consumidor permanente; a consolidação existente é baseline preservada.

A criação foi autorizada e executada em 16/12/2026. Os cinco repos privados têm
main com scaffold oficial e air-dev com código candidato, contratos e validação
offline. Consultar docs/migration/use-case-consumers-2026-12-16.md. Não reaproveitar
grants Casa para os novos project_ids nem apresentar source CI como qualificação.
Cada consumidor passa pelo registo, contratos, recursos e gates nativos próprios.
Preservar o repo atual e os serviços durante a qualificação e transição.

O proprietário escolheu consumidores privados. CONSUMER_ORG=PedroMglo-Labs já
foi definido no environment consumer-bootstrap e os cinco planos nativos passaram.
A App dedicada está instalada na organização. O proprietário recusou custos e
autorizou explicitamente os cinco privados no Free sem os rulesets indisponíveis.
Usou-se onboarding manual privado documentado em docs/CONSUMER-WORKFLOWS.md do
manager e o CLI oficial 1.1.2; não foi feito apply parcial do bootstrap automático.
CI não equivale a PR/review, assinatura ou proteção contra force-push/apagamento.
Não contratar planos pagos ou tornar repos públicos. A dispensa da YubiKey foi
reconfirmada; usar apenas a opção de assinatura por comando já descrita acima.

O proprietário autorizou retirar a componente Airflow deste repo ao terminar a
migração, pois deixará de ser consumidor. O inventário concreto está em
docs/migration/airflow-consumer-retirement.json. A autorização não dispensa a
paridade/recuperação e retirada administrativa dos bindings antes da remoção.
Não apagar dados, estado, secrets, histórico Git, worktrees ou serviços. Preservar
energy/eredes/ e os workflows/runner cloud, mesmo quando mencionem a branch airflow.

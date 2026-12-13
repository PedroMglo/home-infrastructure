# Casa — projeto completo e migração de dados

A branch órfã airflow é a origem canónica de deployment, independente de main/dev.
O proprietário autorizou consolidar nesta branch os componentes públicos do
projeto completo, preparando a futura sucessão de main. Manter aplicação,
blueprints, ferramentas operacionais, documentação e testes fora do bundle de
dados. Testes acompanham as fontes também numa futura main; a antiga restrição
de os manter exclusivamente em dev não se aplica a esta consolidação.
Não promover/renomear branches nem mudar a branch por defeito nesta etapa.
Novo código de dados pertence a airflow/. Não alterar serviços, branches ou
dados operacionais para testar. Preservar a referência sintética, desativada por defeito em produção.
O Airflow-Management em construção é o owner
do contrato, runtimes, Connections, Pools e promoção; não o modificar daqui.
Manifestos só pedem recursos e nunca autorizam acessos.

Sem dependências PIF. Sem scheduler/runner/checkpoint/ledger próprio.
Preservar dados históricos e serviços Home Assistant/Recorder/Matter.
Mudanças persistentes do host pertencem a sysworkspace, com fontes e commit.
Segredos, perfis, dados privados e outputs ficam fora de Git.
Hooks e assinatura YubiKey permanecem ativos.
O código HA Container preservado é histórico e não gere a VM atual. Não reativar
serviços legacy nem aplicar o home.json histórico durante os testes. Não copiar
workflows antigos de scheduling/dispatch: os processos de dados migram para
Airflow. O inventário docs/migration/source-inventory.json distingue fontes
integradas, funcionalidades ainda em migração e artefactos locais preservados.

Owner de fontes, testes e state: Casa Inteligente. Worktree interno T1,
retido até revisão de integração/rollback. Os worktrees anteriores de migração e
integração conservam os seus locks Git; não os remover por esta consolidação. Fixtures
descartáveis de testes são T2, exclusivamente sintéticas. Nenhum artefacto
externo, build volumoso ou eliminação de recursos existentes foi autorizado.

## Pedidos ao Airflow-Management

Por instrução expressa do proprietário, dependências da plataforma usam os
contratos obrigatórios já definidos no manager e o respetivo fluxo nativo.
Não criar issues genéricos/manualizar pedidos de recursos nem contornar gates.
Qualquer issue de outro tipo no manager exige revisão e aprovação prévia do
utilizador, com proposta concreta preparada. Continuar as partes independentes
sem alterar o trabalho concorrente da plataforma.

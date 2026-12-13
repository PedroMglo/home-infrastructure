# Casa — migração de dados

A branch órfã airflow é a origem canónica de deployment, independente de main/dev.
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

Owner de fontes, testes e state: Casa Inteligente. Worktree interno T1,
retido até revisão de integração/rollback; está locked no Git. Fixtures
descartáveis de testes são T2, exclusivamente sintéticas. Nenhum artefacto
externo, build volumoso ou eliminação de recursos existentes foi autorizado.

## Pedidos ao Airflow-Management

Por instrução expressa do proprietário, dependências da plataforma usam os
contratos obrigatórios já definidos no manager e o respetivo fluxo nativo.
Não criar issues genéricos/manualizar pedidos de recursos nem contornar gates.
Qualquer issue de outro tipo no manager exige revisão e aprovação prévia do
utilizador, com proposta concreta preparada. Continuar as partes independentes
sem alterar o trabalho concorrente da plataforma.

# Casa — migração de dados

Esta branch órfã airflow-migration é independente de main/dev/airflow.
Novo código de dados pertence a airflow/. Não alterar serviços, branches ou
dados operacionais para testar. O Airflow-Management em construção é o owner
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

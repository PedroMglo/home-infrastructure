# Consumidores privados no GitHub Free — decisão aprovada

## Âmbito concreto

Criar cinco repositórios privados independentes em PedroMglo-Labs:
home-telemetry, home-electricity, home-climate, home-water e home-device-health.
Sem contratação de plano pago nem alteração de visibilidade do projeto atual.

Usar a criação GitHub CLI e o onboarding manual privado documentado em
Airflow-Management/docs/CONSUMER-WORKFLOWS.md no commit
e4558a8c077fe7e5a30a840131d4ad55c5646286. Preparar e validar os ficheiros com o
CLI oficial airflow-manager 1.1.2. Não executar o bootstrap automático até falhar
nem declarar regras aplicadas quando o plano não as disponibiliza.

## Limitação de segurança a autorizar explicitamente

GitHub Free não disponibiliza os rulesets exigidos pelo bootstrap para estes
repos privados. Não ficam impostos pelo GitHub PR/review obrigatório, assinatura
obrigatória, proibição de force-push ou eliminação de main/air-dev.
Uma conta com escrita pode modificar essas branches sem essas garantias.
CI e convenções de colaboração não substituem a proteção nativa ausente.

Esta decisão permite apenas criação/publicação de código. Não autoriza recursos,
credenciais, grants, promoção, execução ou uma exceção automática aos gates do
manager. Cada novo project_id continua sujeito a registo e contratos próprios.
Se a admissão exigir evidência de proteção, o deployment continua bloqueado até
uma decisão válida no âmbito administrativo do manager.

## Retirada do consumidor Casa

A retirada futura está autorizada pelo proprietário. Inventariar os ficheiros
Airflow/CI/contratos e referências, preservar o histórico Git e os dados, provar
paridade por caso e recuperação, migrar os bindings pelo fluxo do manager e só
depois remover os caminhos do consumidor antigo. Não apagar estado, logs, dados,
secrets ou serviços operacionais como parte da limpeza de código.

## Estado

APPROVED_AND_CREATED em 16/12/2026. Após a rejeição inicial, o proprietário
respondeu «eu autorizo de forma espelicita» ao pedido que enumerava os cinco
privados sem as proteções nativas indisponíveis no Free. A nova tentativa foi
autorizada e os cinco repos criados por onboarding manual documentado.
Nenhum repo foi criado pela tentativa rejeitada; não se contornou essa rejeição.
Registo e evidências: ../../docs/migration/use-case-consumers-2026-12-16.md na
raiz do repo (docs/migration/use-case-consumers-2026-12-16.md).

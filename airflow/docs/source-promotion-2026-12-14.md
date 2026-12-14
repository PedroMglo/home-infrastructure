# Publicação de fontes antes do pedido production

O Deployment Contract vigente do manager fixa production em `main`. O código
de dados foi desenvolvido exclusivamente em `airflow`; a publicação será por
PR de uma branch de integração nova, sem trocar ou editar os checkouts
operacionais. O merge proposto preserva os históricos completos de ambas as
branches e apresenta a árvore canónica para revisão. Não renomeia branches,
altera a default branch ou concede permissões de deployment.

A base operacional observada é `d34f172184a5d3709b3283d1d634e54f38c80c4b`
em main, e o coletor cloud permanece em dev
`d3839d0e4df3f7f56886d393c89bb02f0973969b`. Os componentes públicos foram
consolidados segundo `docs/migration/source-inventory.json`. Os scripts e as
configurações HA Container conservados são históricos; publicar fontes não
autoriza iniciá-los ou substituir a VM operacional.

## Cloud E-REDES

Não alterar as variáveis de seleção, Secrets, caches OAuth, OIDC ou horários.
Sem variáveis de seleção, os defaults preservados são controlador main e
coletor dev. O dispatcher preparado valida esses defaults e o workflow na dev
continua a ser a fonte de execução; não há coletor Airflow concorrente.

A consulta GitHub de 14/12/2026 às 19:47 UTC encontrou os workflows diário,
exploração e canário em `disabled_manually`, sem variáveis de seleção definidas.
Este PR conserva esse estado; não comprova recolha ou cron operacional.
O canário antigo é preservado fora dos workflows ativos como arquivo inerte.
Uma reativação e eventual retirada da dev exigem validação cloud própria, sem
desenvolver funcionalidades E-REDES adicionais nesta migração.

## Validação e sequência

- Suites locais de aplicação, dados e cloud, Ruff, compilação e scanner de
  secrets executados pelos hooks; parsing e guards no runtime aprovado sem rede.
- O caminho de CI antigo `ci.py --validation-source` foi também executado
  contra o SHA imutável de `release.json`, sem iniciar o HA Container.
- Qualificação histórica real e atualização reversível do export têm recibos
  separados; não substituem a qualificação live, lineage ou alertas.

Depois de rever e integrar o PR de fontes, o responsável pela migração executa
`Request Deployment` no manager, selecionando Casa/production e SHA publicado.
O fluxo nativo gera o pedido de oito campos, os issues de recursos e os PRs
de decisão. Não criar markers manuais nem transferir aprovações conformance.

O registo #214 está integrado; os bindings #219 são uma proposta administrativa
separada. Só após as decisões nativas, credenciais PRD verificadas e drain da
conformance se entrega o bundle pausado e se ensaia cada processo. Ativação,
reconciliação live, continuidade, rollback e retirada física legacy têm gates
próprios. Publicar fontes em main é uma etapa, não o aceite da migração total.

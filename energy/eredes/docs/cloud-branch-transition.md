# Sucessão da branch cloud E-REDES

Atualização de 14/12/2026: o contrato atual do manager promove dados production
a partir de `main`. A proposta atual integra as fontes canónicas de `airflow`
em `main` por PR, preservando ambos os históricos e a default branch existente.
O controlador continua em `main` e o coletor em `dev`, sem alterar variáveis,
Secrets, OIDC ou caches. A sequência abaixo que muda a default branch para
`airflow` é histórica e fica suspensa; não é necessária para o deployment de
dados. Uma futura retirada de `dev` exige um cutover cloud próprio e validado.

Preparação em `airflow`, 13/12/2026. Não é uma ativação nem uma prova de recolha
real nesta branch. Não se alteraram `main`/`dev`, default branch, variáveis,
Secrets, trust OIDC, tailnet ou workflows ativos. O Airflow-Management não foi
modificado. A recolha continua no runner alojado GitHub e entrega OneDrive;
o Airflow assume apenas a ingestão posterior dos originais.

## Configuração nativa e limites

| Variável de repositório | Default ausente/vazio | Valores previstos | Efeito |
| --- | --- | --- | --- |
| `EREDES_CONTROLLER_BRANCH` | `main` | `main`, `airflow` | Branch dos lançadores diário e de exploração |
| `EREDES_COLLECTOR_BRANCH` | `dev` | `dev`, `airflow` | Branch de `pipeline.yml` e do workflow reutilizável de recolha |

Usar os nomes exatos em minúsculas. A opção pertence ao administrador, não a um
input de dispatch nem ao manifesto de dados. Não há ficheiro de schedules novo:
os horários continuam nos workflows nativos. Os lançadores aplicam os mesmos
defaults no YAML e no dispatcher Python. O dispatcher valida repositório, evento,
ref completa de branch e nome; recusa tags, forks e configurações não previstas
antes de chamar a API. A consulta de runs ativos e o dispatch usam o mesmo destino.
Um resultado de dispatch incerto nunca é repetido automaticamente.

Os jobs de recolha, verificação, sessão, incidentes e navegador reutilizável
usam a branch selecionada, o repositório fixo e dispatch manual. Em `airflow`, sem
configuração explícita, esses jobs e ambos os lançadores ficam bloqueados.
Não foram reintroduzidos os jobs antigos de promoção/release HA Container.

Os Secrets existentes, os scopes OIDC e os inputs de autenticação humana não
foram ampliados. Uma variável **não autoriza** a emissão de credenciais na
Tailscale nem comprova que a branch está protegida/aprovada. O backend federado
tem de aceitar o subject exato da execução. Não criar wildcards, desativar IDs
imutáveis ou conceder acesso doméstico/PG para resolver uma falha de autenticação.

## Estado e credenciais

A credencial OAuth OneDrive rotativa continua cifrada e limitada, com proveniência
do run, repositório, workflow e branch. Só se aceitam runs concluídos do workflow
previsto; artifacts de outra branch não são restaurados, mesmo sendo mais recentes.
A sessão do portal e o material TLS também conservam a branch no envelope e na
proveniência do artifact. Não se muda um envelope `dev` para parecer `airflow`.
O mesmo formato de envelope continua utilizável nos runs antigos de `dev`.

Sem cache válido em `airflow`, o bootstrap automático é recusado. É necessária
uma verificação manual OneDrive com `eredes_verify_onedrive=true` e
`eredes_reset_auth_cache=true`, após o titular preparar uma credencial atual e
autorizada no Secret existente. Essa verificação usa o original/readback já
existente; não inicia login nem extração E-REDES. Um cache inválido não provoca
fallback silencioso. O reset não é permitido por cron.

Um refresh de OAuth numa branch pode tornar obsoleto o bootstrap ou o cache da
outra. Por isso, não ensaiar refresh em ambas em paralelo. Não afirmar que basta
voltar uma variável para recuperar uma credencial já rodada. Em caso de dúvida,
o titular reconsente e faz reset manual; não se copiam tokens para Git ou issues.
Não se misturam as credenciais cloud com o volume OAuth da futura ingestão Airflow.

## Passagem operacional futura

Esta sequência exige autorização de cutover e evidências; não foi executada.

1. Registar SHAs de origem/destino, default branch, variáveis presentes/ausentes,
   estados enabled/disabled dos workflows, runs em curso e perfis autorizados.
   Guardar referências ao estado de credenciais no cofre, nunca os valores nos
   recibos. Confirmar orçamento GitHub Actions e checks do SHA candidato.
2. O owner revê proteções/credenciais da branch `airflow`. Confirmar a configuração
   OIDC atual pelo endpoint de customization documentado em
   [phone-login.md](phone-login.md). Se o browser privado for utilizado, preparar
   uma identidade restrita ao subject `<sub_claim_prefix>:ref:refs/heads/airflow`,
   à mesma tag e ao scope mínimo já existente. Preservar a via `dev` durante a
   validação/rollback, sem wildcard. Não presumir que o subject antigo funciona.
3. Na janela autorizada, desativar temporariamente os dois controladores pelo
   mecanismo nativo de workflows. Esperar que runs filhos e uploads terminem;
   não cancelar um refresh/publicação em curso. A exploração permanece desativada.
4. Selecionar `EREDES_COLLECTOR_BRANCH=airflow`. A cópia operacional antiga do
   dispatcher ainda fixa `dev`; mantê-la parada enquanto se valida a nova branch.
   Executar o smoke sintético diretamente em `pipeline.yml`, ref `airflow`,
   `eredes_remote_smoke=true`. Não usar o controlador antigo para este ensaio.
5. Se o titular precisar de renovar a autorização Microsoft, fazê-lo pelo fluxo
   existente e atualizar o Secret com menor privilégio. Executar a verificação
   OneDrive/reset manual acima na ref `airflow`, sem outro escritor OAuth ativo.
   Confirmar preservação do original, integridade e persistência do cache cifrado.
6. Executar uma recolha real já existente, uma família de cada vez, e depois outra
   execução com o cache renovado. Se exigido, testar o browser privado com o
   telemóvel e login/CAPTCHA/MFA humano. Confirmar originais, hashes, manifestos,
   upload/readback, recuperação, resumo e incidente; não testar potência mensal
   nem desenvolver funcionalidades novas. Um desafio não resolvido continua a
   ser falha/necessidade de intervenção, nunca paridade aceite.
7. Apenas após aceitação cloud e dos restantes componentes da Casa, autorizar a
   sucessão de default branch para `airflow` e selecionar
   `EREDES_CONTROLLER_BRANCH=airflow`. Não renomear `airflow` para `main`: o
   Deployment Contract v1 do manager usa o nome `airflow`. Preparar a passagem
   conjunta para evitar lacuna de cron; reativar apenas o diário aprovado.
8. Observar um evento **natural** de cada horário diário, run filho na branch
   selecionada e resultado real. Dispatch manual/smoke não provam cron. Só então
   considerar o sucessor cloud validado. A exploração exige incidente resolvido,
   prazo UTC explícito até 24 h e autorização própria para reativar.

O GitHub executa schedules apenas na default branch; o controlador selecionado
tem de coincidir com ela para haver cron útil. Pode haver atraso/perda de eventos
na plataforma. Não prometer continuidade sem medir a janela e as recolhas reais.
Se uma etapa falhar, manter os lançadores parados e aplicar o rollback abaixo.

## Rollback

1. Desativar os controladores e aguardar conclusão de uploads/refresh em curso.
2. Repor default branch e valores anteriores das duas variáveis (incluindo
   ausência, se era o estado inicial). Repor o SHA aprovado pelas proteções
   existentes; não fazer force-push nem sobrescrever branches operacionais.
3. Revalidar a identidade `dev`, Secrets e validade da credencial OneDrive. Se
   houve rotação em `airflow`, reconsentir/reset manual em `dev` quando necessário,
   antes de retomar. Os caches mantêm proveniência; não contornar o isolamento.
4. Validar um run manual no coletor anterior e originais/readback, depois reativar
   só os workflows previamente autorizados e observar cron natural. Preservar
   todos os originais/revisões; rollback de código não apaga dados nem checkpoints.

O rollback downstream Airflow é independente. A PIF não é uma opção de rollback.
Não revogar identidades, eliminar branches, artifacts, volumes, dados ou serviços
antes da paridade/recuperação e de uma lista concreta autorizada.

## Evidência e pendências

Os testes locais exercitam os defaults existentes, os quatro pares previstos de
controller/coletor, rejeição de tags/forks/configuração inválida, ausência de
retry num dispatch incerto, consulta de runs na branch selecionada, bootstrap
manual e isolamento de OAuth/sessão/TLS. `actionlint` valida os quatro workflows
alterados. Estes ensaios usam exclusivamente mocks e fixtures sintéticas;
não comprovam OIDC real, Microsoft, E-REDES, cron ou interação do titular.

A antiga sonda `eredes-cron-canary.yml` foi preservada, byte a byte, como
[arquivo inativo](../../../docs/migration/archive/eredes-cron-canary.yml), proveniente
de `main` SHA `d34f172184a5d3709b3283d1d634e54f38c80c4b`. Não reside em
`.github/workflows/`. A prova futura é o próprio evento natural dos controladores,
sem outro scheduler/sonda periódica.

As duas CIs remotas passaram após a repetição autorizada pelo proprietário,
que tornou o repositório público temporariamente. Continuam pendentes ativação
autorizada, identidade/credenciais e paridade cloud real. Os gates de dados do manager continuam em
[activation-readiness.md](../../../airflow/docs/activation-readiness.md).
O [recibo de validação local e CI](../../../docs/migration/cloud-branch-transition-validation.json)
regista 126 testes, análise estática dos cinco workflows e a rejeição remota por
limite da conta na primeira tentativa, com zero steps executados. A
[recuperação da CI](../../../docs/migration/public-ci-validation-2026-12-13.json)
regista separadamente a tentativa 2 aprovada dos dois SHAs, com 126 testes remotos,
lint, compilação e scanner do histórico. Não comprova deployment ou recolha real.

Referências oficiais:
[variáveis nativas](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables),
[schedule/default branch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule),
[dispatch por branch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

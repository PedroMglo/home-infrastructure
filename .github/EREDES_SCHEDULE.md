# Agendamento cloud E-REDES

Estes ficheiros apenas lançam o coletor cloud, por defeito em `dev`. Não instalam
serviços na casa, não alteram a aplicação Home Assistant e não recebem passwords
E-REDES/OneDrive. O workflow filho recebe os Secrets já aprovados do repositório.
O estado operacional preservado tem controladores em `main` e coletor em `dev`.
O candidato em `airflow` permite selecionar branches por variáveis nativas,
mantendo esses defaults. Não foi ativado: ver a
[transição cloud e rollback](../energy/eredes/docs/cloud-branch-transition.md).
Cron só funciona na branch predefinida; uma variável não promove código,
autoriza OIDC ou transfere credenciais. Não fazer merge integral de `dev`.

## Funcionamento

- `eredes-schedule.yml`: diariamente às 05:17 UTC, diagrama do mês atual e
  anterior para sobreposição de 30 dias; às 06:17 UTC, runner experimental
  independente de leituras/potências. Também permite dispatch manual.
  A opção manual `smoke` testa o encadeamento entre workflows sem contactar
  E-REDES ou disponibilizar credenciais ao navegador.
- `eredes-explore.yml`: sondagem do mês atual às :07/:22/:37/:52, apenas dentro
  de uma janela UTC explicitamente configurada com duração restante até 24 h.
  Sem janela, com prazo ultrapassado ou com incidente aberto, desativa-se.
- `eredes_dispatch.py`: chama o workflow `pipeline.yml` na branch selecionada
  (`EREDES_COLLECTOR_BRANCH`, default `dev`), em modo
  `eredes_unattended=true`, com uma única submissão normal de login. Publica o
  link do run filho no resumo. Sucesso do lançador significa dispatch confirmado;
  o resultado da recolha está no filho.

O coletor fecha o Chromium ao capturar os originais, verifica o upload OneDrive
e persiste só a configuração OAuth cifrada. Não mantém um JWT temporário como
credencial permanente. Se surgir CAPTCHA/MFA, termina e abre/atualiza uma issue
privada «E-REDES: falha na recolha cloud», atribuída ao proprietário. Não resolve
desafios nem repete passwords. A exploração de 15 minutos é interrompida após
falha sem acompanhamento; o diário é independente. GitHub pode atrasar cron:
isto não é um SLA nem prova de publicação dos dados a cada 15 minutos.

As duas famílias têm VMs separadas. A autenticação OAuth OneDrive rotativa é
serializada pelo workflow filho; não selecionar ambos os coletores no mesmo
dispatch. A família `daily` de leituras/potências ainda aguarda aceitação real:
o teste 48927854546 parou em HTTP 403 com desafio, após uma única submissão.
O seu agendamento é exploração diária, sem garantia de extração; tem a mesma
paragem e aviso. Sem ingestão PIF nem acesso PG nestes runners.

## Ativar a exploração limitada

Depois de resolver qualquer incidente, definir a variável de repositório
`EREDES_EXPLORATION_UNTIL` com um timestamp UTC, por exemplo seis horas no futuro,
e reativar **E-REDES bounded 15 minute exploration** na página Actions. Não
configurar um prazo superior a 24 h: é recusado. Não há extensão automática.
No primeiro merge a variável pode continuar ausente; nesse caso não há recolhas
exploratórias e o workflow desativa-se na primeira execução. O diário permanece.

## Recuperação

No telemóvel, abre [o workflow de recolha](https://github.com/PedroMglo/home-infrastructure/actions/workflows/eredes-schedule.yml),
escolhe **Run workflow**, seleciona `daily` para leituras/potências ou
`load_profile` para diagramas e marca **ajuda_no_telemovel**. No resumo segue o
link do run filho e a sua entrada móvel. Só tens de completar login/CAPTCHA/MFA;
a seleção da instalação, dos períodos e a exportação são automáticas.
O endereço Tailscale é temporário e desaparece quando o navegador termina.
Consulta primeiro o resultado do run: se terminou com sucesso, não precisas de
entrar. Este modo é exclusivamente manual; o cron continua sem navegador remoto
e a exploração não o pode ativar.

Em 12/12 às 18:10 UTC ainda não existia prova de cron natural. Posteriormente,
o [lançador 49024363081](https://github.com/PedroMglo/home-infrastructure/actions/runs/49024363081)
confirmou o evento natural; o filho recebeu HTTP 403/CAPTCHA sem exportação.
A antiga sonda `eredes-cron-canary.yml` está preservada como arquivo inativo em
`docs/migration/archive/`, fora de `.github/workflows/`. Não se copia outro cron
de diagnóstico para o sucessor. A validação após cutover exige os eventos
naturais dos próprios controladores e os resultados das respetivas famílias.

Consultar o run indicado na issue. Se exigir validação humana, executar o mesmo
coletor em `dev`, com `eredes_automatic_login=true` e `eredes_unattended=false`.
Completar pessoalmente o desafio através do navegador Tailscale. Esse navegador
existe só durante o job; o telemóvel é apenas o terminal de acesso. Não é preciso
manter o PC ligado. Uma validação humana não garante que o pedido seguinte passe.
Evitar sequências de tentativas quando o fornecedor continua a pedir desafios.

Para a Microsoft, `invalid_grant` exige reconsentir apenas a aplicação pessoal
Eredes/AppFolder e atualizar o bootstrap Secret; usar o reset explícito já
documentado no consumidor. Nunca substituir credenciais cifradas inválidas por
um bootstrap antigo de forma silenciosa. Originais e revisões ficam preservados.

Pode parar cada agendamento individualmente em Actions → Disable workflow.
Não é necessário parar a casa nem modificar Tailscale/OneDrive/PostgreSQL.

## Custos e limites

Só runners standard alojados GitHub e OneDrive já existentes; nenhum recurso
cloud pago novo. O teste de dois meses demorou cerca de cinco minutos incluindo
validação e readback; um lote diário dessa ordem consome cerca de 150–180 minutos
de runner por mês, além do lançador e do segundo coletor experimental. Dois
lotes de duração semelhante representariam cerca de 300–360 minutos/mês mais
os lançadores; o segundo ainda precisa de medição com dados reais.
A exploração de seis horas tem até 24
sondagens e deve ser medida antes de prolongar. São estimativas, não teto de
faturação; a quota GitHub Pro é partilhada com os outros workflows da conta.
Os originais ficam na AppFolder OneDrive, sem artifacts energéticos no GitHub.

O login automático já passou em ensaios reais, mas também recebeu desafios.
Não há garantia de autonomia permanente, API pessoal oficial validada,
backfill anterior ao limite histórico da conta, deduplicação lógica ou ingestão
PostgreSQL neste coletor. A ingestão dos sete contratos existentes é candidata
em `airflow/`, sujeita ao manager e à validação real. A PIF está descontinuada e
não é destino, dependência ou rollback. Unidades, semântica energética e DST
não são desenvolvidos nesta migração; o arquivo preserva os originais existentes.

Referências: [cron e ramo predefinido](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule),
[dispatch com GITHUB_TOKEN](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow),
[API de workflows](https://docs.github.com/en/rest/actions/workflows).

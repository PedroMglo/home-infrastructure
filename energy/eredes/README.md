# E-REDES → OneDrive → PIF

Estado: extração real cloud e transporte OneDrive demonstrados; agendamentos
integrados em main pela PR #5. **A autonomia continua condicionada aos desafios
do portal.** Cada execução faz login normal, sem instalar um JWT temporário
como se fosse uma credencial permanente. Ingestão e semântica PIF pendentes.

Este componente pertence ao projeto da casa `home-infrastructure`, consumidor
PIF `casa-inteligente`. O proprietário pediu um coletor cloud de originais
separado da PIF; ingestão,
normalização e persistência continuam na PIF. Código/ambiente deste consumidor
permanecem neste repositório privado. PostgreSQL e Tapo não são alterados.

A landing zone é **OneDrive pessoal → Apps → Eredes**, confirmada pela Graph
`special/approot` da aplicação exclusiva Eredes. Os dados ficam na cloud; não
necessitam de sincronização local. A aplicação só recebeu AppFolder e manutenção
de acesso. O grant antigo do app partilhado rclone não é usado nos runners.

## Provas reais obtidas

O [run 48923018414](https://github.com/PedroMglo/home-infrastructure/actions/runs/48923018414)
fez um login normal automático num Chromium cloud novo, sem importar sessão
E-REDES, e arquivou cinco originais: Excel e JSON de novembro, Excel e JSON do
mês atual e JSON de metadados. Sem intervenção humana nesse ensaio. Todos
passaram readback SHA-256 e segunda publicação sem escrita. A janela pedida para
dezembro inclui o mês inteiro; isso não afirma existência de medições futuras
nem cobertura completa. Outros ensaios receberam CAPTCHA e precisam do titular.

Login E-REDES manual legítimo; diagrama de novembro de 2026 observado; pedido
`POST /ms/reading/data-usage/edm/get` HTTP 200; exportação XLSX original com
802677 bytes, SHA-256
`c271a0472ae07ee391b9293ed6ed36b4e14b9ac87cf5491deb7c8d44a3d5987d`.
Original e HAR privados preservados. Sem validação semântica PIF ainda.

OAuth Microsoft pessoal com refresh token e scope efetivo AppFolder confirmado.
Upload do original e manifesto para a app exclusiva, download com SHA-256 igual e
repetição sem alterações passaram localmente. Refresh controlado passou; aceitação em dois runners separados passou. O segundo recuperou a config cifrada
do primeiro e confirmou novamente integridade e idempotência. O terceiro runner renovou automaticamente o token após expiração natural
e confirmou novamente o original e a idempotência.
O workflow manual inclui essas verificações e cache de credenciais cifrado.

O ensaio real `eredes_auth_probe=true` recebeu HTTP 403 com desafio de segurança
após uma submissão e parou. Não valida a password nem estabelece autonomia.
Usa Chromium normal novo num runner alojado,
sem importar sessão. Secrets `EREDES_USERNAME` e `EREDES_PASSWORD` são usados
apenas no passo de login. Para em CAPTCHA/MFA/erro, sem retries de credenciais,
sem stealth, sem imprimir valores e sem artifacts de navegador. Não faz extração.

## Diagnóstico disponível

`auth_evidence.py` lê um HAR privado e emite apenas campos permitidos de diagnóstico
de autenticação. Não autentica, não faz pedidos de rede e não extrai dados de
energia. Não imprime NIF/CPE/moradas/passwords/tokens/URLs de download. Um HTTP 200
sem sessão ativa não é aceite como prova de login; um CAPTCHA não é classificado
automaticamente como token expirado. Os tempos JWT são metadados não verificados.

```sh
python3 -m unittest discover -s energy/eredes/tests -v
python3 -m energy.eredes.auth_evidence /CAMINHO/PRIVADO/portal.har
```

Guardar HARs/capturas/downloads apenas em `.private/` (0700), nunca em Git. O HAR
original pode conter credenciais mesmo quando exportado pela opção sanitizada do
navegador. O sumário também precisa de revisão humana antes de publicação.

## Dependências que ainda precisam de prova

1. Recorrência sustentável depois da expiração efetiva e recuperação humana de CAPTCHA.
2. Leituras/potências reais e backfill desde 26/10/2026; rolling e metadados já passaram.
3. Eficácia da correção de apresentação quando surgir um desafio real oculto.
4. Correções históricas reais, contratos Excel/API e semântica temporal/qualidade.
5. Handoff/inventário scoped PIF e conexões aprovadas: [pedido #28](https://github.com/PedroMglo/PIF/issues/28).

Não há identidade PIF de energia entregue ao consumidor; não é possível afirmar
que um driver existe ou falta a partir do catálogo de outro projeto. Não usar
credenciais de administração para ultrapassar esta dependência.

Ver [operação e recuperação](docs/operations.md) e
[evidência e investigação](docs/investigation.md). Dados reais e capturas são
privados; este repositório guarda apenas código e conclusões sanitizadas.

[Evidência cloud sanitizada](docs/cloud-acceptance-2026-12-11.json) e
[pedido técnico à E-REDES, ainda não enviado](docs/official-access-request.md).

[Login pelo telemóvel e jobs independentes](docs/phone-login.md). A renovação
OneDrive após expiração natural passou no run 48899455376.


Execução exploratória atual (repo privado, runner alojado, branch dev):

```sh
gh workflow run pipeline.yml --repo PedroMglo/home-infrastructure --ref dev \
  -f eredes_remote_load_profile=true -f eredes_automatic_login=true \
  -f eredes_period=rolling
```

`current` pede só o mês atual; `YYYY-MM` escolhe um mês completo desde novembro
2026; `rolling` cobre a janela de 30 dias por meses originais. No primeiro dia
do mês, reconcilia os meses fechados que intersectam os 90 dias anteriores,
sem exigir um Excel do mês acabado de começar. `reconcile` permite essa mesma
reconciliação manualmente. O mês parcial de aquisição continua explícito como
backfill por intervalo oficial pendente; nunca é pedido outubro inteiro.
A execução
48915824590 provou login e exportação completos sem intervenção para novembro.
O alargamento rolling/metadados passou no run 48923018414; a repetição após
expiração efetivamente validada continua pendente.
Se surgir CAPTCHA/MFA, só o proprietário o completa no navegador privado. O
navegador cloud fecha após as exportações; fechar o noVNC no telemóvel não cancela
o runner. O cron diário está configurado e ativo; às 14:39 UTC de 12/12 ainda
não havia runs com `event=schedule`. O encadeamento manual sem credenciais passou
no [run 48984293794](https://github.com/PedroMglo/home-infrastructure/actions/runs/48984293794),
mas não demonstra disparo natural do cron. A exploração de 15 minutos desativou-se
perante o incidente aberto #4. Ainda não há ingestão PIF autorizada.

Para execução sem acompanhamento, acrescentar `-f eredes_unattended=true` ao
dispatch automático. O Chromium continua normal e headed, mas sem gateway,
Tailscale ou arquivo da sessão E-REDES. Aguarda os controlos do login por condição,
faz no máximo uma submissão e termina se exigir validação humana. Falhas abrem
ou atualizam uma issue privada atribuída ao proprietário. O primeiro ensaio
desse modo não chegou a submeter credenciais. A espera foi corrigida e o
[run 48927455128](https://github.com/PedroMglo/home-infrastructure/actions/runs/48927455128)
passou com uma submissão normal, perfil autenticado e quatro originais entregues
e verificados, sem intervenção humana ou arquivo de sessão. A fixture offline
também passou com formulário atrasado e bloqueio perante um desafio visível.
Não confundir timeout de UI com CAPTCHA; a recorrência continua condicionada
pelos desafios que o portal pode exigir.
Os lançadores de cron estão preparados em
[.github/EREDES_SCHEDULE.md](../../.github/EREDES_SCHEDULE.md), integrados em main
pela [PR #5](https://github.com/PedroMglo/home-infrastructure/pull/5).

Segundo coletor, implementado mas ainda sem aceitação real: `eredes_remote_daily=true`
em vez de `eredes_remote_load_profile=true`. Recolhe o JSON e Excel das leituras
e JSON da potência máxima mensal pelos controlos normais do portal. Pedidos com
datas anteriores à aquisição ou futuras são bloqueados, sem reescrever pedidos.
Os dois coletores usam VMs independentes, em dispatches separados para serializar
a configuração OAuth rotativa do OneDrive. O passo só passa com os originais
obrigatórios capturados; a ingestão/qualidade semântica continua na PIF.

A preparação da integração está em [pif/README.md](pif/README.md): pipeline e
processor pinned, bindings JSONB compatíveis com o DDL existente, propostas de
destino próprio para JSON e grants mínimos. Handoff privado fora do Git;
produção/perfis/conexões e aplicação do DDL continuam dependentes do owner PIF.

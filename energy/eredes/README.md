# E-REDES → OneDrive → PIF

Estado: investigação de autenticação e exportação real em curso. **Não existe ainda
um coletor autónomo em produção.** Não instalar um JWT temporário num agendamento
como se isso resolvesse autenticação permanente.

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

1. Login não interativo legítimo e nova execução depois da expiração real.
2. Extração cloud de todos os conjuntos e backfill desde 26/10/2026.
3. Login E-REDES humano no navegador cloud pelo telemóvel (gateway sintético passou).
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
2026; `rolling` cobre a janela de 30 dias por meses originais. A execução
48915824590 provou login e exportação completos sem intervenção para novembro.
O alargamento rolling/metadados e repetição após expiração estão em validação.
Se surgir CAPTCHA/MFA, só o proprietário o completa no navegador privado. O
navegador cloud fecha após as exportações; fechar o noVNC no telemóvel não cancela
o runner. Ainda não há cron ativo nem ingestão PIF autorizada.

# Login pelo telemóvel no navegador cloud

Migração preparada em `airflow`: os exemplos `dev` e o subject OIDC abaixo são
da identidade existente, não autorizações da nova branch. Consultar a
[transição cloud](cloud-branch-transition.md) antes de mudar variáveis, trust
ou credenciais. A nova branch não lê o arquivo de sessão/TLS de `dev`.

Estado em 12/12/2026: coletor em dev, controladores agendados instalados em main;
a execução natural do cron ainda não está comprovada. O run
[48915824590](https://github.com/PedroMglo/home-infrastructure/actions/runs/48915824590)
fez um login normal automático, exportou o Excel e JSON de novembro e confirmou
a entrega e integridade no OneDrive, sem intervenção humana. Outros ensaios
receberam CAPTCHA: nesses casos, o titular opera pessoalmente o mesmo Chromium
cloud. Um sucesso não garante que o próximo login dispense intervenção.
O arquivo experimental de sessão não demonstra renovação ou autonomia após
expiração.

O JWT observado declarou 5460 segundos (91 minutos), sem validação criptográfica
ou prova de duração efetiva da sessão. O indicador `/session token=true`
persistiu depois desse prazo e não é prova de autenticação. Este número não
define de quanto em quanto tempo o titular terá de entrar: o coletor normal
tenta uma autenticação nova por lote, com uma única submissão automática.
Só pede ajuda perante CAPTCHA/MFA. A frequência desses desafios ainda não é
previsível; não há garantia de uma intervenção por dia ou a cada 91 minutos.

## Preparação única

Reutilizar a conta/rede Tailscale já usada no telemóvel. Não instalar nada no
Fedora nem adicionar rotas, exit nodes, Funnel ou acesso ao PostgreSQL.

1. Na consola Tailscale, criar a tag exclusiva `tag:eredes-runner`, com owner
   administrativo. Acrescentar ao `tagOwners` existente, preservando as outras
   regras. A identidade federada seguinte só deve poder criar nós com essa tag.
2. Em [Trust credentials](https://console.tailscale.com/admin/settings/trust-credentials),
   criar credencial **OpenID Connect**, issuer **GitHub Actions**, subject exato
   `repo:PedroMglo@252005422/home-infrastructure@1445421795:ref:refs/heads/dev`,
   scope **Keys → Auth Keys → Write**
   e apenas `tag:eredes-runner`. Não autorizar outros repositórios, branches,
   tags, rotas ou administração da rede. Copiar Client ID e Audience apresentados.
3. Nos [Secrets Actions do repositório](https://github.com/PedroMglo/home-infrastructure/settings/secrets/actions),
   criar `TS_OAUTH_CLIENT_ID`, `TS_AUDIENCE` e `EREDES_REMOTE_PASSWORD`.
   Os dois primeiros são identificadores públicos do OIDC; não há secret OAuth
   permanente. Para a password exclusiva do navegador, gerar 32 caracteres
   usando apenas A–Z, a–z e 0–9 e guardar no gestor de passwords. Não reutilizar
   a password E-REDES nem enviar valores pelo chat.

O Subject acima foi confirmado pela API do repositório e pelo erro de validação
da Tailscale em 12/12/2026. Este repositório usa o formato OIDC com IDs imutáveis;
o formato antigo só com nomes não coincide. Verificar a configuração atual com
`gh api repos/PedroMglo/home-infrastructure/actions/oidc/customization/sub`.
Usar `sub_claim_prefix` seguido de `:ref:refs/heads/dev`, sem wildcards e sem
desativar a proteção de IDs imutáveis no GitHub. **OAuth Keys** é uma permissão
diferente; não é necessária para este cliente. O scope final é `auth_keys`,
restrito à tag exclusiva do runner.

A regra de acesso deste projeto está em `../tailscale-access.json` e foi
acrescentada à política existente em 12/12/2026, preservando as outras cinco
regras. Permite apenas `pedromglo@github` → `tag:eredes-runner` em TCP 443.
Apenas criar a tag/credencial não permite acesso de rede ao novo nó.
Rollback: remover só esse grant; não substituir a política inteira.
O protótipo usa rede userspace sem proxy SOCKS/HTTP, sem rotas/DNS recebidos e
sem interface TUN. Os processos da aplicação só escutam em loopback; a única
publicação é HTTPS privada no Tailscale Serve, com Basic Auth adicional e
validação de Origin para WebSocket. Não é uma ligação do runner à rede doméstica.

## Ensaio

Para iniciar pelo telemóvel, abrir o [workflow E-REDES](https://github.com/PedroMglo/home-infrastructure/actions/workflows/eredes-schedule.yml),
escolher **Run workflow**, família `daily` ou `load_profile` e marcar
**ajuda_no_telemovel**. O resumo liga ao job do coletor e ao endereço privado
temporário. Os agendamentos continuam sem espera humana.

Com Tailscale ativo, abrir a raiz do endereço anunciado, entrar com `eredes` e
a password exclusiva do navegador e tocar em **Abrir navegador**. A janela
vertical e os controlos de acesso foram testados com um cliente móvel sintético.
O titular completa apenas login/CAPTCHA/MFA. A automação escolhe instalação,
períodos e exportações. Depois de um novo login aceite, tenta retomar a navegação
até duas vezes, descartando a associação ao período anterior. Este mecanismo
passou a fixture cloud [49020711353](https://github.com/PedroMglo/home-infrastructure/actions/runs/49020711353);
a recuperação real após expiração continua em validação.

O endereço só existe durante o job: «DNS não encontrado» depois do encerramento
não demonstra uma falha da configuração do telefone. Fechar o separador não
interrompe a extração cloud. O navegador cloud fecha ao concluir ou atingir o
limite; o upload prossegue sem ele. A janela humana total é limitada a vinte
minutos e não é prolongada indefinidamente por novos logins.

O input `eredes_remote_smoke=true` executa primeiro um teste sintético no runner,
sem Secrets, sem aderir à tailnet e sem contactar E-REDES: Chromium visível,
401 para acesso anónimo/password errada, 200 autenticado, WebSocket funcional,
403 para WebSocket de outra origem. Passou no run [48899250667](https://github.com/PedroMglo/home-infrastructure/actions/runs/48899250667).
Não prova acesso pelo telefone nem login real.

Depois escolher **um** dos inputs manuais:

- `eredes_remote_load_profile=true`: runner destinado ao diagrama de carga.
- `eredes_remote_daily=true`: runner independente de leituras Excel/JSON e
  potência máxima mensal JSON, implementado e ainda a aguardar aceitação real.

```sh
gh workflow run pipeline.yml --repo PedroMglo/home-infrastructure --ref dev \
  -f eredes_remote_load_profile=true -f eredes_automatic_login=true \
  -f eredes_period=rolling
```

Abrir o resumo do job no GitHub e, com Tailscale ativo no telefone, seguir o link
do navegador. Utilizador HTTP: `eredes`; password: `EREDES_REMOTE_PASSWORD`.
Com `eredes_automatic_login=true`, os Secrets E-REDES preenchem o formulário
normal e permitem uma única submissão automática. Só abrir o navegador se for
necessária ajuda: completar pessoalmente qualquer CAPTCHA/MFA, sem reenviar
credenciais repetidamente. Sem esse input, o titular submete o formulário.
Os serviços de acesso remoto não recebem esses Secrets no seu ambiente.
O ensaio aguarda até quinze minutos pela autenticação. O runner de diagrama
prossegue para exportar os meses pedidos e fecha o navegador assim que os
originais forem capturados. O upload continua depois de o navegador fechar;
uma desconexão noVNC nessa altura é esperada. Fechar apenas o separador do
telemóvel não interrompe o runner. Não cria screenshots/HARs/artifacts GitHub
de dados energéticos. O nó efémero é removido no final do job.

Se o separador do telefone fechar ao seguir o link, colar o endereço diretamente
num separador privado do Chrome funcionou no ensaio do proprietário. A causa
desse comportamento do telefone não foi estabelecida.

O proprietário observou um desafio visual atrás do diálogo E-REDES, inclusive
com rato físico. Uma compatibilidade de apresentação remove o modo popover
apenas do diálogo do portal que contém a caixa de verificação, preservando o
iframe e os handlers do fornecedor. Não responde ao desafio. A fixture offline
passou no run [48922391204](https://github.com/PedroMglo/home-infrastructure/actions/runs/48922391204);
no run 48924218701 o titular conseguiu interagir com o desafio real, mas recebeu
muitos desafios e não completou a autenticação. O runner continuava ativo quando
foi reportada possível expiração no portal; esse prazo não foi validado. O ensaio
foi encerrado sem originais, sem pedir mais repetições.

A identidade Tailscale permanece em memória; um diretório temporário 0700 serve
o armazenamento TLS necessário ao HTTPS. `tailscale cert` é executado antes de
anunciar prontidão. Chave TLS e eventual cookie `aat` autorizado são cifrados
com `EREDES_CACHE_KEY` num passo posterior ao navegador. Só `credentials.gpg`
entra no artifact privado por noventa dias, sem dados energéticos ou passwords.
Na primeira execução de uma família, ou sem cache elegível, é permitida emissão
normal do certificado pela Tailscale. Um arquivo elegível mas inválido falha
fechado; não é confundido com ausência de cache.
O restauro TLS foi confirmado com o mesmo certificado em dois runners e HTTPS
validado no cliente; o coletor normal restaura apenas TLS, sem importar cookies
do portal. O ensaio separado de reutilização de `aat` recebeu um desafio e não
confirmou o perfil. Arquivo não torna um token temporário permanente.

## Próxima fase, depois da prova

As duas famílias têm jobs/VMs separados. Rolling e metadados passaram no run
48923018414. Falta validar leituras/potências e o backfill parcial de outubro,
agendamento, avisos e recuperação após desafios. A duração efetiva da sessão e
a recorrência após expiração não estão demonstradas. Não interpretar
`/session` com `token=true` ou um signin HTTP 200 como perfil autenticado.

Para a exploração, testar atualização do diagrama com sondagens limitadas de
15 minutos; intervalo de medição não implica atualização nessa frequência.
Outros dados terão lote diário, potências/metadados menos frequentes conforme a
fonte. Não ativar cron indefinido antes de provar extração/frescor e rever quota:
96 runs/dia podem consumir milhares de minutos/mês se cada um iniciar navegador.
Os minutos de espera humana também contam no GitHub e no plano Tailscale.
Sem recursos cloud pagos criados pelo protótipo.

Referências: [OIDC Tailscale](https://tailscale.com/docs/features/workload-identity-federation),
[GitHub Action](https://tailscale.com/docs/integrations/github/github-action),
[Serve privado](https://tailscale.com/docs/reference/tailscale-cli/serve),
[noVNC](https://github.com/novnc/noVNC).

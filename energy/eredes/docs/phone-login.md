# Login pelo telemóvel no navegador cloud

Estado: protótipo em dev. O login cloud automático recebeu desafio 403; este
ensaio permite ao titular operar pessoalmente o formulário e CAPTCHA no mesmo
Chromium do runner. Não é um CAPTCHA solver nem um login na app móvel E-REDES.
Ainda não extrai dados nem agenda recolhas. Uma credencial de sessão obtida
legitimamente pode ser preservada em arquivo cifrado experimental; isso não
demonstra renovação ou autonomia pós-expiração dessa sessão.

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

O input `eredes_remote_smoke=true` executa primeiro um teste sintético no runner,
sem Secrets, sem aderir à tailnet e sem contactar E-REDES: Chromium visível,
401 para acesso anónimo/password errada, 200 autenticado, WebSocket funcional,
403 para WebSocket de outra origem. Passou no run [48899250667](https://github.com/PedroMglo/home-infrastructure/actions/runs/48899250667).
Não prova acesso pelo telefone nem login real.

Depois escolher **um** dos inputs manuais:

- `eredes_remote_load_profile=true`: runner destinado ao diagrama de carga.
- `eredes_remote_daily=true`: runner independente destinado aos outros dados.

```sh
gh workflow run pipeline.yml --repo PedroMglo/home-infrastructure --ref dev \
  -f eredes_remote_load_profile=true
```

Abrir o resumo do job no GitHub e, com Tailscale ativo no telefone, seguir o link
do navegador. Utilizador HTTP: `eredes`; password: `EREDES_REMOTE_PASSWORD`.
Os Secrets E-REDES já existentes podem preencher o formulário normal; no
telemóvel, premir Confirmar e completar pessoalmente qualquer CAPTCHA/MFA.
Os serviços de acesso remoto não recebem esses Secrets no seu ambiente. O ensaio aguarda até dez minutos,
confirma uma resposta autenticada de perfil e fecha o navegador. Não cria
screenshots/HARs/artifacts de dados energéticos. Só imprime estados fixos e metadados
de duração JWT não verificados. O nó efémero é removido no final do job.

A identidade Tailscale permanece em memória; um diretório temporário 0700 serve
o armazenamento TLS necessário ao HTTPS. `tailscale cert` é executado antes de
anunciar prontidão. Chave TLS e eventual cookie `aat` autorizado são cifrados
com `EREDES_CACHE_KEY` num passo posterior ao navegador. Só `credentials.gpg`
entra no artifact privado por sete dias, sem dados energéticos ou passwords.
Restauro de certificados/sessão e limites de emissão ACME ainda precisam de
validação antes de ativar cron. Arquivo não torna um token temporário permanente.

## Próxima fase, depois da prova

As duas famílias têm jobs/VMs separados. Ainda falta implementar a extração em
cada sessão, persistência cifrada permitida, retoma com intervenção apenas quando
necessária, aviso útil e medição de expiração durante os runs. Não afirmar
autonomia ou duração da sessão com base no teste de gateway.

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

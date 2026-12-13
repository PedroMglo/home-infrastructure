> Nota de migração, 13/12/2026: este documento conserva o registo histórico
> do coletor. Referências operacionais à PIF estão revogadas; não executar
> onboarding, discovery, processors ou refresh da PIF. A fronteira atual e os
> procedimentos válidos constam do [README](../README.md) e da
> [migração](../../../airflow/docs/migration-completion.md).

# Operação e recuperação

## Agendamento integrado

Os lançadores revistos estão em `.github/EREDES_SCHEDULE.md`, integrados pela
[PR #5](https://github.com/PedroMglo/home-infrastructure/pull/5). O diário está
configurado: diagramas às 05:17 UTC e leituras/metadados às 06:17 UTC.
Até à observação inicial de 12/12/2026, não havia execuções naturais. Depois,
o parent 49024363081 foi confirmado com `event=schedule`, criado às 20:47:27 UTC.
Lançou o filho 49024374478, que parou num signin HTTP 403 com CAPTCHA após uma
submissão, sem originais. A entrega do evento está comprovada; a extração
agendada bem-sucedida e a regularidade dos horários continuam por demonstrar.
A exploração de 15 minutos foi desativada pelo incidente aberto de autenticação;
não afirmar que está a extrair nessa frequência. O teste cloud do lançador,
48929427920 → 48929438727, passou sem contactar a fonte ou depender do PC.
O teste 48929431493 confirmou a desativação por incidente com GITHUB_TOKEN.
Só os quatro ficheiros de controlo GitHub foram promovidos; a aplicação/rede
de produção permanece na release existente. Não houve merge integral de dev.
O checkout auxiliar
`/home/pmglo/home-infrastructure-eredes-schedule` pertence a esta tarefa da casa,
é fonte T1 no armazenamento interno, partilha objetos Git e não recebe ambientes,
credenciais ou dados. Retenção até revisão/integração da PR; remoção só após
autorização concreta. Rollback: não integrar ou reverter apenas esses ficheiros
de agendamento, sem alterar a release local ou os originais OneDrive.

No primeiro dia do mês, a política `rolling` reconcilia meses fechados dos 90
dias anteriores; nos outros dias cobre 30 dias, incluindo o mês atual. `reconcile`
permite repetir a reconciliação manualmente. O mês parcial da aquisição requer
exportação oficial por intervalo e não é obtido pedindo dados anteriores à
aquisição. O limite histórico declarado nos metadados atuais é posterior à data
de aquisição; isso é uma limitação da cobertura disponível, não consumo zero.
O navegador usa os botões normais de ano do calendário Ant com limites de passos;
a passagem de ano tem fixture offline, não uma extração futura simulada.
O job sem acompanhamento tem teto de 20 minutos para lotes históricos; a espera
de autenticação é limitada a 90 segundos e não há espera por assistência manual
nesse modo. Não há retries de passwords ou respostas automáticas a desafios.

## Destino e fronteiras

**OneDrive pessoal → Apps → Eredes** é a landing zone cloud da aplicação
exclusiva Eredes. A resposta Graph `special/approot` confirmou esse nome. O app
partilhado rclone foi usado apenas no diagnóstico inicial; o seu grant antigo
não foi revogado, modificado ou enviado para runners.

A credencial exclusiva foi consentida apenas para `Files.ReadWrite.AppFolder`
e `offline_access`; refresh devolveu apenas `Files.ReadWrite.AppFolder`.
É possível enumerar metadados da raiz com esse token (HTTP 200). Uma tentativa
controlada de escrita sintética fora da AppFolder devolveu HTTP 404, sem criar
ficheiro. Não interpretar a visibilidade de metadados como prova de um grant de
escrita sobre toda a drive. O código fixa o root_folder_id da AppFolder e recusa
config de outra aplicação, conta Business, secret confidencial ou scopes amplos.

Originais seguem `{readings,load_profile,monthly_power,metadata}/AAAA/MM/SHA.ext`.
`AAAA/MM` usa o mês UTC da extração. O nome original fica no manifesto privado.
O índice `manifests/objects/SHA.json` permite reutilizar bytes idênticos mesmo
em meses diferentes. Cada extração tem manifesto próprio em `manifests/AAAA/MM`;
conteúdos corrigidos criam novos objetos, sem substituir anteriores.

## Publicar um original autorizado

```sh
export EREDES_CLIENT_ID=IDENTIFICADOR_PUBLICO_DA_APP_EXCLUSIVA
python3 -m energy.eredes.transport --config /PRIVADO/rclone.conf publish \
  --file /PRIVADO/original.xlsx --metadata /PRIVADO/extracao.json
```

`extracao.json` contém source (URL oficial sem parâmetros privados), file_type,
extracted_at com offset, reference_period com from/through inclusivos, sha256,
original_name e contract_version da fonte. Não inventar a data da extração nem
a semântica da fonte. O início mínimo é 26/10/2026.

O processo verifica SHA local, envelope XLSX/XLS ou sintaxe JSON, publica bytes
imutáveis, descarrega-os para confirmar SHA e só depois entrega o manifesto.
Reexecução igual não escreve novamente; corrupção/conflito falha sem overwrite.
Não interpreta folhas, headers, unidades, qualidade ou timestamps de medições.
Essas validações, dedup lógica e quarentena semântica pertencem à PIF (#28).
Não executar produtores locais concorrentes com jobs cloud de publicação.

## Aceitação real num runner alojado

O workflow já existente `pipeline.yml` recebe o input manual
`eredes_verify_onedrive=true`, no ramo dev:

```sh
gh workflow run pipeline.yml --repo PedroMglo/home-infrastructure --ref dev \
  -f eredes_verify_onedrive=true
```

O job instala rclone oficial fixado por versão/SHA antes de disponibilizar
credenciais. Usa o Excel real autorizado de novembro já arquivado no OneDrive,
descarrega-o, compara SHA, publica o manifesto canónico e repete a publicação.
Não lê passwords E-REDES, não faz login E-REDES e não conta como extração E-REDES
cloud autónoma. Não há runner local, túnel, PostgreSQL exposto ou dados energéticos
em artifacts/cache GitHub. Este ensaio manual não ativa cron nem faz merge.

## Persistência e renovação OAuth

Secrets privados: `EREDES_RCLONE_CONFIG` (bootstrap) e `EREDES_CACHE_KEY` (chave
aleatória de alta entropia). `EREDES_CLIENT_ID` é uma variável, não um segredo.
O token não está no código, parâmetros CLI ou logs. A config em cada runner é
0600, num diretório temporário 0700. Rclone renova tokens pelo fluxo Microsoft.

Depois do run, a config atualizada é cifrada com GnuPG AES-256 e chave do Secret.
**Só** `credentials.gpg` entra no artifact privado `eredes-auth-cache-v1`, até
90 dias. O runner seguinte valida repositório, ramo, evento e workflow de origem,
descarrega o último cache elegível e verifica a cifra antes de escrever plaintext.
Um cache inválido falha fechado; não adota automaticamente o bootstrap antigo.
O estado é persistido também se a verificação de dados falhar depois do restore.
O GitHub serializa runs do mesmo workflow/ramo e limita este job a dez minutos.

Se passar mais tempo do que a retenção sem execução, a Microsoft revogar o grant
ou surgir `invalid_grant`, é necessária reautorização pessoal. Reautorizar apenas
o app Eredes em `tenant=consumers`, manter AppFolder/offline_access e sem secret,
atualizar `EREDES_RCLONE_CONFIG` pelo canal seguro e executar uma vez com ambos
`eredes_verify_onedrive=true` e `eredes_reset_auth_cache=true`. Isso regista um
novo cache cifrado; não exige apagar artifacts ou outras configurações. Trocar a
chave de cifra exige o mesmo reset explícito. Nunca enviar tokens pelo chat.

Uma renovação forçada demonstra funcionamento do refresh; **não substitui**
um teste depois da expiração natural. Os dois primeiros runners passaram, incluindo restore cifrado no segundo.
O terceiro run [48899455376](https://github.com/PedroMglo/home-infrastructure/actions/runs/48899455376)
recuperou o cache às 23:38:16 UTC, depois de o token expirar naturalmente às
23:37:36 UTC. A auditoria privada dos artifacts cifrados anterior/posterior
confirmou mudança do access token e avanço de expiry para 00:38:16 UTC de 12/12.
Download SHA-256 e repetição sem escrita passaram. Nenhuma alteração de relógio
ou expiry foi aplicada para esse ensaio. A prova de refresh natural refere-se
à Microsoft, não à sessão E-REDES.

## Fonte E-REDES e dados pendentes

O acesso manual e o Excel real funcionaram. O login cloud standard em 11/12
respondeu 403 com desafio após uma submissão; parou sem retry/bypass. Isso não
valida a password nem prova indisponibilidade de toda a alternativa oficial.
Não foi demonstrado refresh E-REDES
autorizado nem foi configurado agendamento de login com token temporário.
Os [termos públicos dos canais digitais](https://www.e-redes.pt/pt-pt/politica-e-condicoes/termos-e-condicoes)
incluem uma restrição a mecanismos automáticos (8.f). A aplicabilidade e a via
autorizada para recolha pessoal recorrente no Balcão precisam de confirmação da
E-REDES; não inferir autorização de ausência de CAPTCHA numa execução.

O ensaio cloud autorizado pelo proprietário usa login standard novo, por
`eredes_auth_probe=true`, com uma única submissão e paragem em CAPTCHA/MFA.
Criar `EREDES_USERNAME` (NIF de login) e `EREDES_PASSWORD` diretamente nos Secrets
Actions do repositório privado, nunca no chat. As dependências Playwright e
Chromium são instaladas antes de disponibilizar as credenciais. O lockfile fixa
versões/hashes Python; não se usam projetos scraper externos com credenciais.
Apenas códigos de estado e duração/deadline JWT não verificados entram nos logs.
Não há gravação de sessão, trace, screenshot, HAR ou cookie em artifacts.

```sh
gh workflow run pipeline.yml --repo PedroMglo/home-infrastructure --ref dev \
  -f eredes_auth_probe=true
```

Uma falha de CAPTCHA não permite tentativas alternativas de evasão. Sucesso
isolado também não demonstra recorrência sustentável ou autorização contratual.
Continuar a investigar APIs/entrega oficial, consentimento e elegibilidade Smart
Metering Plus. O pedido de conexões PIF está em
https://github.com/PedroMglo/PIF/issues/28.

O ensaio [49010805426](https://github.com/PedroMglo/home-infrastructure/actions/runs/49010805426)
obteve leituras JSON (3505 bytes), Excel (8415 bytes) e metadados (5217 bytes).
Os três originais passaram upload, download com SHA e repetição sem escrita.
O job ficou parcial por faltar potência mensal; sucesso dos três ficheiros não
equivale a sucesso do lote completo. O contrato de leituras usa `Body.Result`
como array, distinto do objeto usado por outros conjuntos de dados.

Ainda faltam: backfill completo desde aquisição, potências reais, semântica
Excel/API e DST, correções históricas reais, inventário/run PIF, persistência
energética PG e recorrência E-REDES garantida. Nenhum desses pontos é provado por
fixtures ou CI verde. As views existentes preservam histórico, mas a ingestão
terá de sinalizar explicitamente downgrades real→estimado/missing.

## Custos e manutenção

O ensaio usa runners standard Ubuntu do GitHub e o OneDrive existente; não criou
recursos cloud pagos. Os lotes reais de diagramas demoraram alguns minutos;
dois lotes diários semelhantes, incluindo validação e lançadores, representam
uma estimativa da ordem de 400–600 minutos/mês. O lote de leituras/potências ainda
precisa de medição com dados reais. Está sujeito à quota partilhada e tarifário
do plano. Não há custo
zero garantido sem consultar o consumo total da conta. O cache cifrado tem poucos
KiB por run; 90 cópias ocupam muito menos de 1 MiB. Os dados ficam no OneDrive e
o conteúdo igual é reutilizado. Os horários diários estão instalados, com
primeiro evento natural comprovado mas extração desse lote bloqueada por CAPTCHA; a exploração
de 15 minutos permanece desativada pelo incidente de autenticação.

Ver as falhas na página Actions e ativar notificações de workflows falhados nas
preferências GitHub. A issue privada atribuída ao proprietário contém o link
permanente de recuperação móvel; uma nova falha acrescenta um comentário para
voltar a notificar, evitando repetir a notificação do mesmo último run. O job emite códigos fixos sem NIF/CPE/moradas/tokens. Atualizar
rclone revendo a release e o SHA oficial; validar em dev antes de promover. Não
atualizar dependências por `latest`, expor PostgreSQL ou alterar Tapo para recuperar.


Em 12/12/2026, o login humano pelo telemóvel no navegador cloud foi confirmado
pela resposta autenticada `/ms/auth/user/get` (run 48908297702). O navegador
fechou intencionalmente após a confirmação: um erro noVNC ao tentar reconectar
nessa altura é esperado. O cookie `aat` foi preservado apenas no arquivo cifrado
de credenciais, com retenção de 7 dias. Claims não verificadas indicam 5460 s;
isto não prova renovação nem autonomia após expiração.

O input manual `eredes_reuse_session` testa a sessão num novo runner sem enviar
passwords ou interagir com CAPTCHA/MFA. A restauração exige proveniência do
repositório/workflow/branch/família, ZIP limitado a um ficheiro e integridade GPG.
Apenas etiquetas estáticas revistas e atributos de controlos são diagnosticados;
sem DOM bruto, valores pessoais ou respostas privadas nos logs. Certificados
continuam arquivados para recuperação; a reutilização TLS foi validada no ensaio
48914358150, sem importar cookies para o coletor normal.


O ensaio 48910309471 restaurou o cookie com integridade e proveniência corretas,
mas o novo navegador apresentou «Validação de Segurança», sem confirmar o perfil.
Não houve submissão de password nem interação automática com esse controlo.
Não se conclui que o token tenha expirado ou que outra sessão completa funcionaria.

O runner interativo `load_profile` tenta agora a exportação de novembro no próprio
contexto em que o proprietário confirma o login. Seleciona apenas uma instalação
inequívoca e usa o calendário e exportação normais. Só aceita o contrato observado
`request_type=3`, de `2026-11-01 00:15:00` a `2026-12-01 00:00:00`; estes timestamps
são limites pedidos pela interface, sem inferir UTC ou semântica dos intervalos.
Preserva resposta JSON e Excel original no OneDrive, com manifesto/SHA/readback e
republicação idempotente. Casos desconhecidos param com diagnóstico estático.
É ainda um ensaio exploratório: backfill completo, semântica e PIF pendentes.


No ensaio 48911361855 houve novamente autenticação real, mas nenhum original:
passados 5 s, a lista de instalações ainda não tinha um controlo selecionável.
O job ficou verde pela prova de autenticação, o que não significou extração.
A revisão seguinte aguarda o carregamento por condição (até 60 s), diagnostica
apenas contagens/etiquetas estáticas e exige Excel capturado para passar o passo.
Só quando a exportação precisa de intervenção mantém o navegador até mais 3 min;
ao obter o Excel fecha imediatamente. Fechar a página no telemóvel apenas
termina a visualização noVNC; o runner e o upload continuam na cloud.


No ensaio 48912546297, o separador privado no telemóvel permitiu entrar no noVNC.
Os campos normais recebiam cliques, mas o proprietário reportou que o CAPTCHA
não reagia ao toque nem a Tab/Espaço. O login não foi confirmado: terminou pelo
limite de 10 min, sem qualquer original. O motivo do CAPTCHA inativo ainda não
está estabelecido; não atribuir o problema ao servidor ou ao noVNC sem comparação.
A revisão de diagnóstico aumenta a espera para 15 min e regista apenas estados
HTTP agregados dos recursos recaptcha e o resultado fixo do signin, sem URLs,
queries, imagens, respostas Google ou interação automática com o desafio.

O certificado já emitido é agora restaurado separadamente do cookie E-REDES,
apenas para o hostname exato do runner e com a proveniência cifrada validada.
O cache oficial `certs/<hostname>.{crt,key}` foi revisto em
https://github.com/tailscale/tailscale/blob/v1.104.5/feature/acme/certstore.go .
O próprio Tailscale valida cadeia, hostname, chave e validade ao usá-lo. A prova
cloud desta reutilização ainda está pendente; nenhum cron foi ativado.


Prova real 48914358150: login humano no computador, sem CAPTCHA apresentado,
resposta de perfil confirmada; instalação selecionada automaticamente. O seletor
por regex do mês falhou apesar de `get_by_text("nov", exact=True)` encontrar uma
célula. O operador escolheu novembro e confirmou a exportação normal através do
noVNC. O runner capturou JSON (372502 B) e XLSX (802677 B), publicou os originais
no OneDrive, verificou SHA-256 por readback e repetiu ambas as publicações sem
criar outro binário/manifesto. O navegador fechou logo após capturar o Excel.
Isto prova o percurso cloud com assistência, não extração autónoma completa.

A revisão seguinte corrige o seletor com texto exato normalizado. O input manual
`eredes_automatic_login=true`, usado juntamente com `eredes_remote_load_profile`,
testa uma única submissão do formulário normal em Chromium headed. Não muda
flags de deteção, não interage com CAPTCHA/MFA nem repete credenciais. O estado
mínimo em `/status.json` fica protegido pelo mesmo HTTP Basic e grant Tailscale;
só contém fases fixas, sem identificadores, URLs da origem, tokens ou valores.
Autonomia após expiração, backfill desde 26/10, outros tipos e semântica PIF
continuam pendentes. Não ativar cron a fingir que uma sessão temporária resolve
as verificações de segurança da origem.


Prova sem intervenção 48915824590 (73b0835): contexto novo, só certificado TLS
restaurado; uma submissão normal automática, signin 200 e perfil confirmado.
O seletor normalizado encontrou uma opção de novembro. JSON e XLSX foram
capturados e enviados para OneDrive, com readback SHA e repetição sem duplicados.
Nenhum CAPTCHA foi resolvido automaticamente. Uma execução bem-sucedida não
prova que a origem nunca exigirá intervenção, nem prova renovação após expiração.

A extensão em preparação permite `eredes_period=current`, `YYYY-MM` ou `rolling`.
Rolling pede os meses necessários para cobrir 30 dias, do mais recente para o
mais antigo; guarda cada Excel/JSON original. Não pede o mês parcial anterior à
posse (26/10/2026): outubro exige a exportação oficial por datas. Mudanças de ano
que não sejam navegáveis pelos controlos reconhecidos param para revisão, sem
selecionar silenciosamente um mês de outro ano.

O contrato `eredes.landing/2` declara `reference_period_semantics` como
`source_requested_calendar_month`: o mês atual pode terminar no futuro porque é
a janela pedida pelo próprio portal. Isso não declara medições futuras nem mês
completo; a cobertura real continua `PENDING_PIF`. Só este caso estreito permite
fim futuro e nunca para snapshots de metadados. O manifesto de coleção regista
meses pedidos, exportações em falta e referências verificadas em
`manifests/runs/YYYY/MM/<run>-<attempt>-<family>.json`.

Os metadados de contrato/instalação/contador são preservados passivamente na
resposta original `get-contract-details`, sem chamadas adicionais e sem valores
pessoais nos logs. Nenhuma interpretação de kW/kWh/kVA, flags ou timestamps foi
introduzida no coletor. PIF continua a precisar do handoff da issue #28.


O ensaio 48919408437 começou após o prazo declarado no primeiro JWT. A origem
pediu validação humana; o proprietário identificou o desafio atrás da janela
E-REDES, não um problema exclusivo do toque. Houve duas submissões observadas,
com signin final 200/Success, mas nenhum perfil autenticado confirmado: terminou
por timeout sem originais. A execução autónoma após expiração não ficou provada.
O mesmo cookie original em `/session` deu token=true antes e depois do exp;
esse endpoint não demonstra por si a duração/renovação da sessão.

Investigação visual: o módulo público `chunk-DVLofJZ7.js` configura overlays CDK
com `usePopover=true` por omissão; estes ficam na top layer, acima de elementos
externos, independentemente do z-index. A revisão prepara compatibilidade só para
um popover da própria E-REDES que contenha um iframe de verificação visível.
Conserva a janela, o iframe e os handlers; muda apenas a apresentação para a
pilha CDK clássica. Não lê respostas, puzzles ou tokens, não clica nem assinala
CAPTCHA e não altera deteção do browser. A validação real humana continua a ser
necessária. Primeiro testar fixture offline sem Secrets, com rede abortada.

## Lote diário e experiência de potências

O lote diário padrão conclui com leituras JSON e Excel; captura também metadados
quando o portal os disponibiliza. Esse subconjunto já passou em ensaios reais,
com readback/replay. A versão atual termina antes da navegação experimental de
potências. A execução final [49028589728](https://github.com/PedroMglo/home-infrastructure/actions/runs/49028589728)
passou com três originais após uma validação humana: JSON de leituras 3505 bytes,
Excel 8415 bytes e metadados 5225 bytes. Seleção da instalação e exportações
automáticas, SHA/readback e segunda publicação sem escrita. O navegador fechou
antes do upload. Não houve um segundo login aceite nesse ensaio; não prova
recuperação após nova expiração.

Uma experiência de potência exige dispatch manual de `pipeline.yml` em dev com
`eredes_remote_daily=true` e `eredes_power_probe=true`; não é ativada pelo cron ou
pelo lançador móvel padrão. Está pendente de contrato real e não é admitida pelo
processor PIF 0.2.0. Se produzir um novo original, a descoberta PIF deverá parar
para revisão do contrato, sem omitir esse ficheiro. Não fazer esta experiência
em paralelo com onboarding/ingestão sem coordenação do owner PIF.

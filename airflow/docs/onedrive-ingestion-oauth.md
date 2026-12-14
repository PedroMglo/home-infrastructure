# OneDrive — aplicação dedicada de leitura

## Entrega no worker — 14/12/2026

O deployment conformance está concluído e o perfil dedicado foi entregue ao
volume aprovado, UID 1000, pasta 0700 e ficheiro 0600. Validada a configuração
estrita com cliente público, consumers e Files.Read/offline_access. O perfil do
coletor cloud e os originais ficaram intactos.

A renovação no worker está **comprovada às 18:19 UTC**. O OpenID público respondeu
HTTP 200; o rclone oficial renovou o token após expiração forçada do cache local,
persistiu a renovação e um segundo processo conseguiu ler metadata com o perfil.
Ver [recibo funcional](onedrive-oauth-functional-2026-12-14.json). Não houve
novo consentimento, aumento de scopes, uso do perfil cloud, download de originais
ou carga de dados. O [pedido #46](https://github.com/PedroMglo/Airflow-Management/issues/46)
está fechado e já existe esta prova funcional, além do VERIFIED administrativo.

Os timeouts e a divergência DNS/ACL anteriores ficam documentados nos recibos
históricos. Este ensaio não prova resiliência contínua à rotação DNS. Os recursos
e permissões de produção continuam a precisar do seu próprio âmbito autorizado.

O rclone continua responsável pelo refresh. A expiração local do access token
dedicado foi usada apenas para forçar a prova, sem alterar/revogar tokens remotos;
o refresh token permanece no perfil privado. Este volume passa a ser o destino
de execução; a origem privada conservada não deve ser utilizada como escritor
concorrente nem sobrepor um token já rodado. Nenhum token ou ID físico é publicado.
Ver [recibo](conformance-delivery-2026-12-14.json). Os resultados locais anteriores
abaixo não comprovam a disponibilidade atual no worker.

O proprietário disponibilizou em 14/12/2026 a aplicação
`Airflow-OneDrive-Ingestion`, client ID público
`f9bd87e8-2a3c-4a46-8657-99bef2ad872b`, authority
`https://login.microsoftonline.com/consumers`, permissões delegadas
`Files.Read` e `offline_access`, cliente público sem Client Secret.

O leitor e o [template nativo rclone](../dlt/onedrive-ingestion.conf.example)
passam a exigir esta aplicação, estes scopes e endpoints consumers. Rejeitam
a identidade do coletor, scopes adicionais, escrita, conta business, endpoints
alternativos e configuração ambiente. Rclone continua a gerir OAuth/renovação;
não foi adicionada biblioteca, implementação de refresh, scheduler ou dependência.
O runtime mantém rclone 1.75.2 e o lock/imagem anteriores.

## Fonte e limite de permissões

Ler a pasta **existente** `OneDrive pessoal → Apps → Eredes`, onde o coletor
cloud publica. Usar o seu `drive_id` e `root_folder_id` físicos confirmados pelo
owner. Não chamar `special/approot` com a aplicação nova: identifica a pasta da
aplicação nova, não o arquivo do coletor. Não criar/mover/copiar originais nem
modificar a configuração, tokens, grants ou workflows do coletor.

`Files.Read` autoriza leitura dos ficheiros do utilizador na drive; fixar
`root_folder_id` e usar operações de leitura remota/download local limita o comportamento do leitor,
**não** cria isolamento IAM por pasta. Não solicitar `Files.Read.All`,
`Files.ReadWrite*`, `Sites.Read.All` ou `User.Read` para contornar uma falha.
Esta amplitude de leitura deve constar da revisão administrativa.

## Provisionamento antes da execução no worker

- Consumir o contrato nativo
  `airflow/contracts/access/casa_inteligente_onedrive_auth.yml`, atualizado
  para a aplicação dedicada. O novo conteúdo altera o hash: descobrir a partir
  do SHA publicado e seguir o lifecycle de autorização do manager; não editar
  o issue canónico #47 nem reutilizar a aprovação do hash antigo.
- Owner da plataforma: disponibilizar o volume OAuth aprovado no caminho do
  contrato, privado, persistente e gravável pelo UID do runtime, diretório 0700
  e ficheiro 0600. A escrita é local para renovação de tokens, não no OneDrive.
  Separar do state dlt e de artefactos; backup cifrado/rotação e restauro próprios.
- Verificar os contratos de rede Graph/Microsoft-login. Downloads podem seguir
  redirects para CDN: o owner deve identificar e autorizar os destinos reais
  necessários, sem interpretar estes dois contratos como wildcard de Internet.
- Configuração central autorizada: `onedrive_client_id` igual ao ID acima,
  `onedrive_config` no volume aprovado e `rclone_binary` do runtime imutável.
  Nunca inserir tokens na Variable, Connection extra, manifesto, XCom ou bundle.

## Consentimento inicial interativo

O rclone **1.75.2** existente usa autorização via browser/loopback. Não presumir
suporte a device-code nessa versão nem implementar um fluxo OAuth próprio.
O owner da aplicação deve confirmar o redirect URI
`http://localhost:53682/` registado como **aplicação móvel/desktop pública**.
Não adicionar Client Secret ou converter a aplicação para cliente confidencial.

Depois dessa confirmação, preparar uma cópia privada do template, com os IDs
físicos do arquivo confirmado. Não substituir um perfil existente nem usar
`~/.config/rclone/rclone.conf` ou o perfil cloud. O administrador deve verificar
a identidade/montagem do volume antes de o preencher; não criar uma pasta local
para simular um volume em falta. Se for necessário consentimento local antes da
entrega, o perfil fica exclusivamente no estado privado do projeto, T1, 0700/0600,
e a entrega segura ao runtime continua a ser uma operação da plataforma.

Numa sessão interativa privada, usar o comando oficial com o binário e ficheiro
explicitamente revistos:

```sh
/BINARIO_RCLONE_REVISTO --config /PERFIL_PRIVADO_REVISTO/rclone.conf config reconnect eredes_app:
```

Escolher browser local e a drive pessoal correta se o wizard perguntar. Não
usar pesquisa SharePoint, nem substituir os IDs do arquivo pelos da raiz ou da
AppFolder da aplicação nova. Autenticar no site Microsoft como titular dos
ficheiros, confirmar **Airflow-OneDrive-Ingestion** e as permissões de leitura.
Password/MFA permanecem no browser Microsoft. Nunca enviar tokens, config ou
respostas completas OAuth por chat, screenshot, logs ou artefactos públicos.
Não executar o consentimento num DAG: tasks só usam a credencial já entregue.

No regresso, validar de novo a configuração privada com o leitor e os IDs
aprovados: o wizard pode ter acrescentado opções ou alterado a drive. Só depois
autorizar uma listagem limitada dos manifests do mês acordado, sem publicar
nomes de ficheiros, IDs pessoais ou conteúdo. Renovação deve ser demonstrada pelo
backend oficial e por um novo processo, incluindo preservação do token rodado.
Nunca provocar essa prova com a credencial do coletor nem desativar MFA.

## Resultado real e aceitação ainda pendente

O proprietário confirmou o redirect público e concluiu o consentimento Microsoft.
O rclone guardou a credencial exclusiva no estado privado do projeto, 0700/0600;
a drive e a pasta existente foram identificadas sem usar o perfil do coletor.
A expiração exclusivamente local do access token dedicado forçou a renovação
oficial num novo processo: novo access token, validade futura e refresh token
ficaram persistidos. Nenhum token/ID físico entrou no Git ou em mensagens.
Ver [recibo sanitizado](onedrive-oauth-validation-2026-12-14.json).

A listagem limitada de dezembro devolveu 25 entradas: 24 nomes canónicos e um
manifesto histórico com sufixo. O leitor recusou a admissão do mês; foi lido só
esse manifesto de metadados para diagnóstico, não o original energético.
O nome histórico não corresponde ao hash canónico dos seus metadados atuais;
não o renomear, ignorar ou marcar como válido para fazer passar a carga. A
reconciliação de proveniência fica no issue de migração #22, antes da admissão,
sem interpretar dados energéticos novos nem alterar a origem cloud.

Autenticação/renovação local comprovadas não são credencial entregue ao worker,
recurso VERIFIED, carga concluída ou paridade do arquivo. Faltam entrega segura
do perfil ao volume aprovado, egress do worker, reconciliação do arquivo e testes
de ingestão reais. Não foi modificado workflow cloud, executado DAG ou carregado
PostgreSQL. Os issues de migração #21/#22 continuam abertos.

Atualização posterior: a [reconciliação do formato histórico](eredes-manifest-reconciliation.md)
resolveu a incompatibilidade sem modificar a origem. Foram validados em leitura
os 25 manifestos e os 24 originais distintos do mês, preservando as duas versões
de envelope. O recibo OAuth acima mantém a observação inicial de rejeição;
o novo recibo distingue a validação posterior da carga/deployment ainda pendentes.

Owner: Casa (leitor e fonte), titular Microsoft (consentimento), plataforma
(volume/segurança/runtime/deployment). Retenção do perfil é T1 até entrega e
validação/rollback aceites; eliminação ou revogação exige decisão explícita.

Referências oficiais: [OneDrive/rclone](https://rclone.org/onedrive/),
[OAuth v1.75.2](https://github.com/rclone/rclone/blob/v1.75.2/lib/oauthutil/oauthutil.go),
[AppFolder Microsoft](https://learn.microsoft.com/en-us/graph/onedrive-sharepoint-appfolder).

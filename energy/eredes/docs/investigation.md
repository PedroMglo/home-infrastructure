> Nota de migração, 13/12/2026: este documento conserva o registo histórico
> do coletor. Referências operacionais à PIF estão revogadas; não executar
> onboarding, discovery, processors ou refresh da PIF. A fronteira atual e os
> procedimentos válidos constam do [README](../README.md) e da
> [migração](../../../airflow/docs/migration-completion.md).

# Investigação e registo de evidência — 11/12/2026

## Atualização prática

Componente integrado em home-infrastructure/energy/eredes no worktree dev, por
pedido do proprietário. O remoto privado já existe. Consumidor PIF correto:
`casa-inteligente` (mesmo projeto das pipelines Recorder locais; não implica
herança de scopes para E-REDES). Código e fixtures apenas; evidência real fora do
Git. Nenhum pipeline Tapo ou deployment foi alterado.

Novembro respondeu HTTP 200 no EDM e o portal apresentou dados reais/estimados.
Excel original efetivamente descarregado: 802677 bytes, SHA-256
`c271a0472ae07ee391b9293ed6ed36b4e14b9ac87cf5491deb7c8d44a3d5987d`.
Cópia privada com bytes idênticos. HAR contém a resposta relevante; formato e
semântica ainda não validados por PIF. Tentativa de exportação por datas desde
26/10 não teve submissão/sucesso confirmado; não contar como backfill.

Aplicação Microsoft exclusiva Eredes registada e consentida pessoalmente pelo
proprietário, apenas contas pessoais, cliente público sem segredo. Scope efetivo
após refresh: `Files.ReadWrite.AppFolder`. Graph approot HTTP 200 confirmou
**OneDrive → Apps → Eredes**. Upload real do Excel e manifesto concluído;
download com SHA-256 igual; repetição imutável não alterou conteúdo. O transporte
versionado repetiu a publicação e a segunda execução não escreveu objetos.
O teste negativo de escrita sintética fora da AppFolder devolveu HTTP 404,
sem criar ficheiro; enumeração de metadados da raiz respondeu 200.

O ensaio inicial com app partilhado rclone herdava permissões antigas amplas.
Esse grant não é usado em cloud, não foi revogado e a configuração global cifrada
permanece inalterada. A credencial exclusiva foi entregue via Secrets privados;
cache rotativo AES-256 é validado por proveniência. Dois runners reais verificaram o original, repetição sem escrita e cache
cifrado recuperado no segundo. O terceiro run, 48899455376, recuperou o cache
às 23:38:16 UTC, após expiry natural às 23:37:36; o token mudou e expiry avançou
para 00:38:16 de 12/12. Integridade e repetição passaram, sem forçar expiração.

Login novo num Chromium standard cloud preparado, sem stealth, sessão importada,
CAPTCHA solver ou headers forjados. Uma única submissão normal, paragem perante
desafio. Secrets entregues pelo titular. Teste cloud efetuado: uma submissão normal,
HTTP 403 com header recaptcha, paragem por desafio. Password não validada por
esse resultado; backfill e correções históricas reais continuam NOT_RUN.

## Testes locais efetivamente realizados

- PostgreSQL consultado em modo READ ONLY: versão 18.7. Confirmados sete tabelas
  e três views nos schemas E-REDES. `import_files`, `import_rows`, `meter_readings`,
  `load_profile` e `monthly_power` têm zero linhas. DDL real consultado por pg_dump
  schema-only; corresponde ao desenho fornecido em Downloads. Nenhum DDL/DML.
- `GET https://balcaodigital.e-redes.pt/session`, sem cookies/credenciais:
  HTTP 200, `{"token":false}`. Prova que 200 isolado não prova autenticação.
- Catálogo API via HTTPS local: HTTP 403. Não se tentou contornar a restrição.
  O índice público consultado pelo motor web lista infraestrutura e gestão da
  rede. Não foi identificada aí uma API pessoal de histórico de consumo; não
  significa que um produto privado/delegado não exista.
- Login manual concluído pelo proprietário; observadas `/home` e navegação até
  `/consumptions/history` com instalação selecionada, sem divulgar identificadores.
- Consulta inicial de dezembro mostrou erro do portal: «De momento não é possível
  aceder ao seu pedido. Por favor tente mais tarde.» Autenticação bem-sucedida e
  disponibilidade do backend são evidências distintas. Novembro funcionou posteriormente, conforme prova acima.
- `gh auth status` com rede permitida confirmou acesso. A falha anterior no sandbox
  era conectividade; não exigiu trocar tokens ou reconfigurar a conta.
- Config global rclone existente está cifrada; não foi lida/desbloqueada/copied.
  O remote exclusivo foi autorizado e testado posteriormente, conforme acima.
- Diagnóstico HAR: quatro testes sintéticos passaram. Testam privacidade e
  classificação, não extração E-REDES, dados reais ou autonomia cloud.

## Auditoria estática das alternativas

### API oficial e consentimento

[Catálogo](https://apiportal.e-redes.pt/public/product) e
[Grid Management](https://apiportal.e-redes.pt/public/product/559): produtos de
rede/avarias não substituem histórico de um CPE. O acesso delegado oficial deve ser
investigado com E-REDES; consentimento por si não fornece credenciais nem contrato
de API. [Procedimentos ERSE](https://www.erse.pt/eletricidade/procedimentos-de-acesso-a-dados-de-energia/)
publicam o mapeamento português. O ficheiro EREDES_05072025.xlsx está referenciado;
conteúdo não foi extraído por um parser alternativo à PIF.

### Smart Metering Plus

[Informação oficial](https://www.e-redes.pt/pt-pt/smart-metering-plus) e
[FAQ](https://www.e-redes.pt/pt-pt/faqs): piloto de telemetria quase em tempo real,
com receção na API do participante. Elegibilidade, compatibilidade efetiva do
contador e acesso desta instalação ainda não confirmados. Não foi encontrada
prova de que esta via forneça Excel ou backfill histórico. Requer receptor HTTPS
contínuo, pelo que um job agendado não basta para receber streaming.

[Projeto MiguelTVMS](https://github.com/MiguelTVMS/e-redes-smart-metering-plus-hass)
é receptor webhook Home Assistant; não extrai histórico nem ativa o serviço. Não
foi instalado, executado ou ligado à casa.

### ha-eredes

[Fonte auditada](https://github.com/mrfyda/ha-eredes/tree/13e50149089144913d4ffde4d61b72be3d38dc10),
client.py e ADRs 0001/0003. O autor documenta JWT de 5460 s e ausência de renovação
no ensaio dele. O client envia JWT no cabeçalho `Authorization-Request`, embora
esse seja o campo de reCAPTCHA. Não executar essa técnica: incompatível com a
instrução do proprietário de respeitar os mecanismos anti-abuso. Timeout também
é tratado como credencial aceite no probe desse projeto; não usar isso como
evidência de autenticação real. Nenhum código externo recebeu credenciais.

### eredesscraper

[Fonte auditada](https://github.com/rf-santos/eredes-scraper/tree/1d249f77e1efe8cad71f1bb53288db331ba8d7a3),
agent.py/api.py/pyproject.toml: Playwright com playwright-stealth, seletores de uma
versão anterior do portal, deteção de CAPTCHA que interrompe o fluxo. Não prova
login não interativo sustentável. Não instalado/executado com dados reais.

### Portal atual

HTML público referenciou `main-2EZXKSYB.js`, SHA-256
`8d5a78aad1c7e915b3a9b45a84cb7534338dd56b63771bce893fd80ca6542af8`.
Análise estática confirmou:

- Interceptor executa reCAPTCHA v3 por pedido; 403 com cabeçalho recaptcha abre v2.
- `signInV2` usa `/ms/auth/auth/signin`; `resolve` consulta `/session` e user/get.
  Nos módulos de autenticação revistos não foi identificado refresh token.
  A ausência de uma string no bundle não prova inexistência de API privada.
- A app atual tem uma opção de guardar credenciais nativas e novo login. Logo,
  não se deve repetir como facto atual a afirmação antiga de que toda a app
  móvel é apenas um redirect. Não foi testado o fluxo nativo nem lhe atribuída
  capacidade de autenticação autónoma sem CAPTCHA.
- `edm/get` aparece no interceptor de dados; `request_type` possui variantes.
- Há exportação XLSX no browser e pedido de exportação por datas com notificação
  email. Notificações anunciam disponibilidade durante sete dias; a página usa
  validação de token de área reservada para obter um link. Isto não é refresh de
  sessão. Nenhuma recorrência oficial foi demonstrada por essa análise.

## Compatibilidade e cuidados com o modelo existente

SHA-256 UNIQUE e linhas brutas com posição suportam idempotência binária e revisões
por ficheiro. Mesmos dados em XLSX com bytes diferentes ainda requerem dedup lógica
pela PIF; não remover o original só por parecer igual. Metadados/JSON adicionais
não cabem automaticamente nos três valores permitidos de import_files.file_type.

`v_load_profile_latest` escolhe o ficheiro mais recente independentemente de
qualidade; pode apresentar uma estimativa ou missing depois de um real. Preserva
histórico, mas a ingestão precisa de comparação e alerta explícito de downgrade
para cumprir o requisito do proprietário. Não alterar esta view sem contrato real
revisto. `monthly_power` é provisório. Nenhum ajuste de schema foi aplicado.

Intervalos são END no modelo. Unidade e semântica de cada endpoint ainda precisam
de comparação com XLSX real: kW médio por 15 min × 0,25 = kWh; kVA não é kW.
Totalizadores não são consumos de intervalo. Não inferir qualidade de flags 0/1/2,
nem UTC de Z, nem ausência=zero. Dias de 92/96/100 pontos, reinício/substituição de
contador, saldo/medido/registado e revisões devem ser tratados separadamente.

## Decisões cloud/OneDrive ainda condicionais

[Microsoft Graph app folder](https://learn.microsoft.com/en-us/graph/onedrive-sharepoint-appfolder)
permite avaliar Files.ReadWrite.AppFolder. A pasta efetiva fica sob Apps/<app>,
não numa pasta arbitrária da raiz. Destino consentido e confirmado: Apps/Eredes, com categorias diretamente sob essa pasta.

[Rclone](https://rclone.org/onedrive/) reutiliza Graph mas os scopes padrão são
amplos e limitar root_folder_id não é uma fronteira IAM. Se for escolhido, usar
config dedicada e scopes mínimos; não exportar a config global cifrada para CI.
É preciso persistir as atualizações de credenciais entre runners efémeros.

[Refresh Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/refresh-tokens):
renovação existe, mas pode haver revogação/invalid_grant e diferenças SPA/servidor.
Não declarar credenciais permanentes nem autonomia pós-expiração sem ensaio.

GitHub Actions continua primeira opção para batches pequenos depois da prova de
autenticação. Sem runner local, sem Postgres exposto, sem dados energéticos em artifacts/cache (apenas credenciais cifradas).
Planeamento inicial: daily 30 dias, mensal 90 dias e reconciliação mais antiga
periódica, pois a E-REDES documenta publicação D+1/M+1/M+3/M+6 para agentes de
mercado. Estes marcos não são um SLA do portal residencial. Custo esperado baixo,
potencialmente zero dentro da quota disponível; quota da conta ainda não verificada.
Não criado recurso pago nem agendamento operacional.

## Próximas provas necessárias

Exportação real e contratos observados; datas desde 26/10/2026; autenticação após
expiração natural; consentimento/API oficial se faltar refresh; upload/download
OneDrive com SHA-256; execução real cloud; repetição e correção histórica; PIF
inventory/plan/run autorizados e verificação privada em PG. Não estão concluídas
por existirem código de diagnóstico, fixtures ou uma issue.

## Recibos cloud

[Evidência sanitizada](cloud-acceptance-2026-12-11.json): três runners OneDrive
passaram, incluindo cache cifrado entre runners e renovação após expiry natural.
O login E-REDES foi desafiado. O gateway privado de login pelo telemóvel passou
num ensaio sintético (48899250667); faltam OIDC Tailscale e login humano real.
[Pedido de via oficial](official-access-request.md) preparado, ainda não enviado.

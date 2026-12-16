# Consumidores por caso de uso — proposta de 16/12/2026

Orientação do proprietário: separar a arquitetura de dados em consumidores na
organização criada para Airflow, um repositório por caso de uso. O restante
projeto Casa, serviços e coletor cloud permanecem no repositório atual. Esta
análise original não criou repositórios ou alterou deployments. A continuação
autorizada criou os cinco privados e portou fontes para air-dev; consultar
docs/migration/use-case-consumers-2026-12-16.md na raiz. Não há deployment ou
paridade real comprovada por essa criação. O mapa original é preservado abaixo.

## Divisão recomendada

Cinco repositórios, quatro domínios de consumo e um produto de dados comum:

| Repositório em PedroMglo-Labs | DAGs permanentes | Responsabilidade |
| --- | ---: | --- |
| home-telemetry | 6 | Recorder, reconciliação, catálogo, snapshots Matter, histórico Tapo e base canónica |
| home-electricity | 3 | Originais OneDrive, arquivo E-REDES existente e consumo elétrico IoT |
| home-climate | 1 | Temperatura, humidade, ponto de orvalho, humidade absoluta e desumidificação |
| home-water | 1 | Eventos de fuga de água já desenvolvidos |
| home-device-health | 1 | Disponibilidade/fiabilidade dos dispositivos domésticos |

Total: 12 DAGs permanentes. Acrescentar um DAG temporário de migração do arquivo
histórico em home-telemetry: 13 durante a transição. Validação/qualidade são tasks
nos workflows correspondentes; não acrescentar um DAG por modelo, dispositivo
ou teste. A referência sintética é fixture de conformidade, não outro caso de uso.

Matter/Tapo são origens de dados de vários casos de uso. Os adaptadores existem,
mas o wiring de dois DAGs novos precisa das interfaces reais aprovadas. A contagem
é uma proposta alvo, não uma afirmação de implementação ou deployment atual.

Água cobre fugas; não foi encontrado um processo de medição de consumo. E-REDES
mantém apenas o que já existe, sem criar novas funcionalidades de faturação,
potência ou semântica energética. O coletor continua cloud no repositório atual.
Disponibilidade significa dispositivos, não duplicação da monitorização Airflow.

## Modelos e fronteiras

Foram classificados 124 ficheiros SQL de modelos: 84 na base comum, 15 em
Eletricidade, 18 em Clima, dois em Água, dois em Disponibilidade e três na
referência sintética. Os números incluem variantes históricas de paridade;
não significam igual quantidade de materializações finais. O mapa por ficheiro
está em use-case-repositories.proposed.json.

A análise de ref() literais mostra uma dependência de cada domínio na base de
telemetria e nenhuma dependência circular entre os quatro consumidores. A base
publica identidades/catálogo/história temporal, observações canónicas, agregados,
qualidade e evidência de reinícios/conectividade. As médias históricas Tapo são
transversais: há temperatura/humidade e potência, não apenas eletricidade.

A migração é por propriedade dos dados/modelos, não por copiar diretórios:

- Cada modelo de produção tem um único owner/writer.
- Ref() continua a resolver modelos internos do projeto dbt; fontes publicadas
  por outro consumidor usam source() e contratos de dados versionados.
- Publicar views/tabelas estáveis e acessos de leitura proporcionais a cada
  domínio; um filtro WHERE no modelo não substitui menor privilégio PostgreSQL.
- Assets e freshness ligam os fluxos; uma falha impede publicar dados validados.
  Não criar um DAG controlador que dispare todos os outros repositórios.
- Preferir uma base de dados de aplicação por ambiente, com schemas por projeto
  e camada e roles separadas, reutilizando o PostgreSQL existente. Isso permite
  joins SQL entre produtos publicados sem cópias ou cross-database queries.
  A topologia final depende da autorização PostgreSQL/manager. Se exigir bases
  separadas, planear explicitamente a transferência dos dados; ref()/source()
  não criam joins PostgreSQL entre bases diferentes.

A independência é de código, release, testes, runtime, credenciais, estado e
operação. Os contratos de dados upstream mantêm dependências de freshness reais.
Os workflows downstream podem conservar a última versão válida, mas não declarar
novos dados frescos quando a publicação upstream falhou.

Cada repo contém apenas airflow/, CI/CD e metadados do consumidor. dlt está
ativo em Telemetria/Eletricidade; os restantes podem usar só Airflow/dbt/lineage.
Sem imports Python do monorepo, caminhos locais da máquina, forks operacionais
ou uma framework comum para substituir a PIF. Home Assistant/VM, blueprints,
ferramentas domésticas, aplicações, coletor cloud e dados privados ficam onde estão.

## Fluxo confirmado do manager

Revisão consultada: e4558a8c077fe7e5a30a840131d4ad55c5646286.

- airflow-manager init/validate/update é o CLI local de scaffolding/conformidade.
  Não cria repositórios remotos, registos, grants ou deployments.
- A Action Bootstrap Consumer cria repositórios privados independentes e prepara
  main/air-dev com commits verificados e proteções. apply=false produz um plano;
  apply=true cria o consumidor. O ID de projeto tem de ser novo.
- O registo administrativo DEV/PRD, recursos, credenciais, aprovações, qualificação
  por SHA e promoção continuam fases independentes. As autorizações Casa não se
  transferem automaticamente para os cinco novos project_ids.

## Acesso e configuração verificados

A organização chama-se PedroMglo-Labs; está vazia, no plano Free. A conta já
usada pelo CLI, PedroMglo, é administrador ativo da organização. O acesso humano
CLI não é o bloqueio atual. O conector GitHub desta sessão não listou organizações;
a via CLI permanece disponível para o fluxo autorizado.

O environment consumer-bootstrap do manager já tem CONSUMER_APP_CLIENT_ID e
CONSUMER_APP_PRIVATE_KEY configurados. Na análise inicial faltava CONSUMER_ORG;
na continuação autorizada foi definido e verificado como PedroMglo-Labs nesse
environment. A App airflow-consumer-bootstrap foi confirmada na organização,
ativa, com Contents/Workflows/Administration write e acesso a todos os repos.
O proprietário escolheu repositórios privados; o bootstrap já impõe private=true.

Antes de aplicar bootstrap:

1. Manter a instalação da App e CONSUMER_ORG=PedroMglo-Labs já verificados.
   Reutilizar a credencial da App existente; não transportar private keys para
   consumidores nem partilhar tokens no chat. O manager fica fora da instalação
   da organização, pois pertence à conta pessoal.
2. Resolver o plano: o workflow atual obriga privado e rulesets ativos.
   GitHub Free não disponibiliza rulesets para repos privados da organização.
   Privados exigem Team/plano compatível; públicos requerem adaptação explícita
   do bootstrap, que hoje não expõe essa opção. O pedido atual é manter privado;
   não foi contratado um plano pago nem foram reduzidas as proteções.
3. Os cinco Bootstrap Consumer com apply=false passaram, com destino à organização:
   [Telemetria](https://github.com/PedroMglo/Airflow-Management/actions/runs/49789672754),
   [Eletricidade](https://github.com/PedroMglo/Airflow-Management/actions/runs/49789725846),
   [Clima](https://github.com/PedroMglo/Airflow-Management/actions/runs/49789730636),
   [Água](https://github.com/PedroMglo/Airflow-Management/actions/runs/49789735810),
   [Disponibilidade](https://github.com/PedroMglo/Airflow-Management/actions/runs/49789740745).
   São planos do template, não testes de emissão de token da App, criação ou
   rulesets privados. A organização continuava sem repos após os planos.
   apply=true não foi executado devido à incompatibilidade conhecida do plano.

Fontes: docs/CONSUMER-CLI.md, .github/workflows/bootstrap-consumer.yml e
scripts/consumer_workflow.py do manager; verificações GitHub read-only.
Documentação GitHub consultada:
- https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app
- https://docs.github.com/en/rest/repos/repos#create-an-organization-repository
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets

## Sequência após decisão da proposta

Bootstrap nativo → registo de cada consumidor DEV/PRD → divisão dos modelos e
contratos/Assets → recursos independentes → qualificação DEV e paridade por caso
→ promoção PRD controlada → consumidores/cutover → retirada dos bindings/codepaths
antigos e do DAG de arquivo temporário. Preservar dados, histórico Git, checkpoints,
permissões e rollback durante toda a transição; não apagar o projeto atual.

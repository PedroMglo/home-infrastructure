# Clima e Disponibilidade — escopo PostgreSQL para revisão

Estado: proposta de escopo, sem aprovação, pedido descobrível ou operação.
Owner das fontes: Casa / PedroMglo-Labs. Autoridade, capacidade, catálogo,
roles, grants e PKI: operador PostgreSQL Manager. Deployment: Airflow-Management.
Esta nota não substitui os contratos oficiais nem concede acesso.

## Fontes revistas

| Consumidor | Source air-dev | Base canónica | Connection/login pedido |
|---|---|---|---|
| home-climate | fab50ff19d56fa298e9d54406b3010708357caee | home_climate | home_climate_postgres_dbt |
| home-device-health | 39a79f3765ef30682eaec9e6d27bffabd0f8965d | home_device_health | home_device_health_postgres_dbt |

Foram lidos project.yml, contratos Connections/rede, dbt_project.yml,
profiles.example.yml, sources.yml e configurações SQL dos modelos. Os dados
reais, endpoints, secrets e catálogos privados não foram copiados.

DEV e PRD são instâncias independentes, com os mesmos nomes de bases. A proposta
começa em DEV; não concede permissões PRD nem permite herdar identidades Casa.
O contrato atual fixa host lógico postgres e verify-full; qualquer binding
divergente exige revisão/contrato pelos hashes corretos, sem presumir DNS/TLS.

## Fundação e separação de permissões

Preparar nos formatos nativos PG, após confirmação da autoridade:

1. Owner NOLOGIN por domínio, nome exato a confirmar pelo operador. Não usar
   a role de workload como owner da base nem conceder membership privilegiada.
2. Role LOGIN de transformação com o nome já pedido na Connection.
3. Base canónica com dependência explícita da role owner.
4. CONNECT da role de transformação à sua própria base; os hashes dependem
   dos pedidos role/base efetivos. CONNECT não implica USAGE, SELECT ou CREATE.
5. Schemas e grants como pedidos próprios: USAGE/SELECT nas projeções refs
   autorizadas e USAGE/CREATE em intermediate para os modelos que o dbt gere.
   A role dbt não deve publicar/alterar as projeções refs de outro domínio.

Os dois projetos não usam dlt e não precisam de role raw, estado incremental
dlt ou grants raw por simples simetria com Telemetry. O perfil dbt atual tem
threads=1, schema intermediate e target migration. A macro generate_schema_name
devolve o schema explícito ou target.schema, sem concatenar nomes. Os modelos
atuais são views em intermediate; as tabelas refs são inputs locais propostos.
Não conceder CREATE na base ou escrita em todos os schemas por conveniência.
Se uma operação nativa do adapter exigir privilégio adicional, demonstrar a
necessidade e pedir só esse escopo pelo contrato.

Os limites de ligações por role/base, IDs administrativos de catálogo,
aliases de projeto, bindings físicos e forma de autenticação efetiva ficam
pendentes da revisão PG. Não usar valores fictícios ou copiar os limites de
Telemetry. Nomes de aliases sugeridos para revisão: homeclimate e
homedevicehealth; não estão registados por esta nota.

## Projeções locais observadas no código

Estas relações são necessidades das sources dbt atuais, não interfaces upstream
já autorizadas. O operador reconcilia-as com os produtos dp_* aprovados no #27
e transporte do #29; o publisher controla versão, refresh e permissões mínimas.
Não consultar schemas internos da Telemetry através de SQL entre bases.

Clima, schema refs:

- iot_canonical_observations e legacy_iot_canonical_observations.
- stg_catalog_iot_channel_sources e stg_legacy_iot_channel_sources.
- stg_catalog_iot_device_location_history e stg_legacy_iot_device_location_history.
- stg_catalog_iot_devices e stg_legacy_iot_devices.
- stg_catalog_iot_locations e stg_legacy_iot_locations.

Disponibilidade, schema refs:

- iot_device_current_state e legacy_iot_device_current_state.
- stg_catalog_iot_devices e stg_legacy_iot_devices.

Os modelos iot_composition estão desativados por defeito. A mera declaração
de source não autoriza materializar todos os inputs; minimizar as relações e
colunas ao seletor/modelos efetivamente aprovados. Clima source PR#3 e
Disponibilidade source PR#3 propõem qualificações adicionais e não foram
integrados por esta revisão. Não prometer produtos condicionados, cobertura
real ou publicações dp_* ainda ausentes da candidata selecionada.

## Origem dos pedidos e ordem de revisão

Usar a origem nativa airflow_deployment de cada consumidor, ligada ao manifesto
DEV efetivamente selecionado e SHA exato. No snapshot d522777, Clima/Disponibilidade
ainda aguardam a integração humana dos manifestos #700/#698; não publicar contratos
ou selecionar outra revisão só para antecipar a descoberta. Os ficheiros reais
requests/<alias>/ só serão preparados no respetivo consumidor após revisão dos
campos nativos e da capacidade, sem lógica de negócio no manager.

Antes de alterar a política PG DEV, respeitar a janela do lote Home Core #66:
o hash da autoridade integra os envelopes já em revisão. O operador PG coordena
a atualização do registo/leitor, discovery, decisões, preflight e execução.
Não repetir o lote Telemetry de seis pedidos VERIFIED nem abrir issues genéricos
para substituir contratos. PKI tem um lifecycle próprio e não é concedida por
um CONNECT ou por esta proposta.

## Capacidade e validação necessárias

Readback do operador no #27: 97 ligações regulares disponíveis, 68 atribuídas,
Core +12, Água +12 e Eletricidade +20; total112, excesso15 antes destes projetos.
São máximos contratuais, não carga medida. Rever reservas/limites e capacidade
com o operador antes de novos pedidos; threads=1 ou um worker não demonstra
sozinho o consumo total de sessões. Não aumentar max_connections nesta revisão.

A admissão deve verificar os schemas oficiais, grafo de hashes, origem/branch/SHA,
catálogo, instância e capacidade. Após autorização/provisão, testar CONNECT e TLS
pelo worker, negação de acesso a outras bases, ausência de escrita em refs e
schemas não autorizados, gestão dbt apenas em intermediate e recusa de secrets
ou privilégios autoatribuídos pelo manifesto. Qualificar dbt, dados/projeções,
falhas de qualidade, lineage e rollback no SHA final antes de promover PRD.

Reversão desta preparação: retirar/rever apenas a proposta documental. Não há
roles, bases, dados, certificados ou recursos operacionais criados para desfazer.

## Concorrência observada no código para a revisão de capacidade

Leitura estática, sem carga real ou ensaio de replay neste trabalho:

| Consumidor/fase | Limites declarados | Sessões/processos observados e limites da evidência |
|---|---|---|
| Telemetry | Profile dbt threads=1; workers/pools pedem1task; DAGs max_active_tasks/runs=1; dlt load.workers=1 em config.toml | Sources SQLAlchemy para legacy/Recorder/catalog sem pool_size/max_overflow explícitos, dispose em finally. Loader1 não demonstra pico total1; coordenação e origem/destino carecem de medida |
| Electricity ingestão | Mesmos limites por DAG/pool/worker; LOAD__WORKERS=1 forçado, cwd e DLT_PROJECT_DIR em dlt/ | Um subprocess dlt por task; rclone é subprocess fonte. Contar sessões raw/coordenador e outros clientes no ensaio, sem inferir pelo número de tasks |
| Electricity projeção Core | Duas get_conn em contexto simultâneo | Uma leitura Core e uma escrita no domínio, fechadas no fim do contexto; são bases/roles distintas |
| Electricity publicação mesh | Destination e federation abertas em simultâneo durante callback | Callback dbt compile usa no-introspect/no-populate-cache; eventual sessão adicional do adapter não foi medida |
| Electricity build dbt | threads=1, um subprocess build | dbt gere as próprias conexões; threads1 não certifica uma única sessão na base |
| Water projeção Core | Duas get_conn em contexto simultâneo | Reader Core + projector Water; fecham antes da fase de aplicação da review |
| Water faturação | Writer aberto durante callback dbt compile | Compile sem introspection/cache; não assumir sessão adicional nula ou pico1. Replay sintético existente tem admin/observer e writer separados; distinguir observação/admin do consumo do workload |
| Water leakage, Climate, Health | dbt threads=1, um subprocess build por task, max_active_tasks/runs=1 | Nenhuma medição de pico real nesta revisão. max_active_tasks é por DAG; isolamento de worker/fila/pool depende da configuração central entregue |

As configurações revistas são Telemetry073, Electricityaed (draft11 muda só
required_by), Water77e, Climatefab e Health39a. O total das reservas PostgreSQL
não pode ser reduzido com a regra falsa de uma task = uma ligação. O operador
pode propor tetos menores com isolamento e ensaio de carga ou rever a capacidade
do cluster pelo fluxo próprio. Não foram alterados limites, introduzido um
scheduler/fila própria, executado replay ou contado tráfego de produção.

## Ensaio nativo conjunto de 18/12 e propostas concretas

[Relatório](derived-dbt-connection-limit-fixture-2026-12-18.json): Clima e
Disponibilidade executados em paralelo na imagem oficial b5 e PostgreSQL18
sintético, rede interna sem portas, dados em tmpfs e sources RO. Foram impostos
limites2 na role LOGIN e na base de cada fixture. Os testes nativos dos projetos
passaram: dois builds/replay por projeto,18modelos/6unit em Clima e2modelos/2unit
em Disponibilidade,4escritas proibidas e2CONNECT cruzados negados por projeto,
qualidade negativa rejeitada com exit dbt não zero. Outputs equivalentes por
EXCEPT ALL: nove pares Clima e um par Disponibilidade. Nenhum dado real foi usado.

47amostras em25,633s observaram no máximo uma sessão por fixture/role. A
amostragem não demonstra pico absoluto1; o resultado útil é execução bem-sucedida
com o teto2 imposto para estes inputs/versões. As árvores dos commits locais
testados foram comparadas com fab/39 e são idênticas. Isso não substitui prova
Airflow no SHA literal da promoção. Não há evidência TLS ou de capacidade global.

Com a aceitação do operador para preparar apenas drafts, foram publicados:

- [Clima source#6](https://github.com/PedroMglo-Labs/home-climate/pull/6),61240bda,
  requests/homeclimate: owner_role, dbt_role, database e dbt_connect.
- [Disponibilidade source#6](https://github.com/PedroMglo-Labs/home-device-health/pull/6),
  6586a662, requests/homedevicehealth, mesmos quatro tipos.

Ambos sourceCI SUCCESS. Schema/request/plan c599 PASS, quatro nós/três
dependências por proposta e dependência owner em falta rejeitada. O scope usado
na validação é candidato em memória, não autorização. Owners NOLOGIN e logins
separados, limite2 apenas candidato; nenhum schema/ref/grant/Pki foi criado.
Air-dev/main e os manifestos selecionados permanecem nas versões anteriores.

Com Core, Água12 + estes dois domínios2+2 deixariam só uma vaga nominal DEV;
acrescentar Eletricidade20 elevaria as reservas a116,19 acima do orçamento97.
Portanto, os drafts mantêm-se retidos até decisão conjunta sobre capacidade,
margem e fases. Não apresentar a fixture como aprovação para executar os cinco.
Os containers e a rede novos deste ensaio foram removidos pelo lifecycle do
próprio teste, com labels de ownership conferidos. Serviços existentes ficaram
intactos. Artefactos oficiais e diagnósticos ficam privados T2 com revisão14dias,
sem eliminação automática.

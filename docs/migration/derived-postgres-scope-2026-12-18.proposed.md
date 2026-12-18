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

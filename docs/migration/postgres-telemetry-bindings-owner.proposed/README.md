# Correção da proposta Telemetry DEV — owner explícito

Esta proposta substitui os cinco documentos de
postgres-telemetry-bindings.proposed para o caminho new-only. A revisão anterior
validou schema, request() e plan() com o scope proposto, mas não testou o compilador
de catálogo. O compilador exige owner explícito da base e a respetiva role;
por isso os cinco hashes anteriores não bastam para provisionar o catálogo.
Não considerar a publicação/merge do PR #6 uma prova de provisionamento.

## Seis pedidos e âmbito preservado

- Novo telemetry_owner: home_telemetry_owner, LOGIN false, sem grants/membership.
- telemetry_database: owner home_telemetry_owner e dependência do seu digest.
- raw_connect e dbt_connect: nova dependência da Database e da role própria,
  ordenadas conforme compile_project().
- raw_role e dbt_role: conteúdo e hashes preservados, quatro ligações por role.
- Base home_telemetry: limite inicial de vinte ligações, sem mudança desse valor.

Os limites continuam sujeitos a teste de carga. Alias PG hometelemetry, projeto
administrativo home-telemetry-dev e Airflow project_id home-telemetry. #422/#425
legadas continuam excluídas até binding ou snapshot DEV autorizado. A role owner
não tem login e não substitui workloads, não recebe permissões administrativas
de instância. Não houve alteração de dados, DAGs, pipelines, CA ou grants efetivos.

## Prova de compilação oficial

Usou a revisão pública PostgreSQL Manager
baf3029ebe1828bc650883c80da5d3af719e5d5a54: Catalog, compile_project() e plan().
Uma fixture derivada de templates/mesh.catalog.example.json usa apenas uma
instância sintética dev/2001, os IDs combinados e adoption_policy=new-only.
Essa identidade é teste, nunca um binding ou prova da instância real.

O compilador produziu os mesmos seis documentos e hashes dos ficheiros do
consumidor, incluindo a ordem das dependências. O teste reproduziu a divergência
dos cinco documentos antigos e rejeitou catálogo sem owner e owner LOGIN. As
roles raw/dbt foram comparadas com a proposta anterior e são idênticas.
validation.json contém os hashes, ordem e limites da evidência.

O catálogo privado não foi lido, modificado ou validado por esta prova. Aprovação,
recibos, CA/CSR/ledger, leases, entrega, grants operacionais e testes de ligação
continuam a cargo da autoridade. Schema/compile PASS não autoriza operações reais.

## Publicação coordenada

A correção foi preparada sobre air-dev/244e71d, sem alterar essa branch. A sessão
do manager prepara a ampliação exata do scope/pin da autoridade com a role owner.
Manter o PR consumidor em rascunho até revisão coordenada; não servir a fila dos
hashes anteriores ou lançar descoberta/DDL/apply fora da janela combinada.

Não apagar pedidos/decisões antigas nem afirmar supersession antes da reconciliação
nativa. A autoridade deve registar o lifecycle dos hashes alterados; as duas roles
raw/dbt mantêm a identidade. Grants de schema para dlt/dbt e bindings de leitura
legada continuam separados deste conjunto mínimo de CONNECT.

Cache público T2 interno: .state/pg-contract-proposal-baf3029e, owner Casa,
revisão após 14 dias sem eliminação automática. Nenhuma alteração ao host.


## Replay no novo pin 7035fe3

A prova foi repetida com a revisão pública
7035fe32fdb37efeaf0e0d403a6c4394e0b4a5c3, após o merge do PostgreSQL Manager #55.
Os seis documentos e hashes continuam idênticos ao consumidor #7/be8a344 e ao
ensaio anterior. Catalog(new-only), compile_project e plan passaram. O guard de
authorize_provisioning passou com decisões exclusivamente sintéticas do ensaio;
identidade física sintética errada foi rejeitada, assim como owner ausente/LOGIN.
Isto não valida decisões, instâncias, certificados ou catálogos reais.

Relatório em validation-7035fe3.json. A sessão do manager prepara o scope #39 e
o pin #40 na autoridade privada; source e PR consumidor continuam inalterados e
em rascunho até revisão/janela. A execução antiga 49942325291 foi cancelada sem
runner ou steps, conforme readback dessa sessão. Não houve novo dispatch da Casa.

## Merge do consumidor e verificação posterior

O owner integrou #7 em 07358c0, CI49945530497 SUCCESS. O merge publica os seis
pedidos corrigidos; não os aprova nem entrega recursos. O pin público 05564a12
foi comparado com7035fe3 e tem src/scripts/contracts idênticos (git diff exit0).
A autoridade#39 e a janela Knowledge continuam separadas, sem novo dispatch da Casa.
Ver também ../telemetry-source-offline-07358c0-2026-12-17.md para parsing, mocks e
dois builds SQL sintéticos da source atual, com limitações explícitas de paridade.

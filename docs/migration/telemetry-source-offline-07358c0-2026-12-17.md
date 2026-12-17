# Source Telemetry 07358c0 — verificação isolada

O proprietário integrou o PR #7 em 07358c0e17a30083ca66a0ff36b48671d5c32306,
source CI 49945530497 SUCCESS. A árvore testada be8a344 é idêntica, confirmada
por git diff com exit zero. O merge altera só os quatro JSON da correção owner;
o código de DAGs/dbt/energy feed já integrado pelo PR #2 fica preservado.

## Resultados executados

- Cinco DAGs passaram parsing nativo Airflow no runtime imutável 079967d. O guard
  rejeitou aprovações ausentes; falhas dbt, mudança de binding e casos Recorder/
  Assets foram simulados pelo teste oficial do consumidor. Política pública de
  fixture d4f0a8, não uma verificação de admissão na plataforma atual. Zero DAGs
  reais executados e zero eventos físicos de Asset publicados.
- dbt parse passou com 110 modelos, 183 testes declarados, 12 sources e 26 relações
  candidatas nos mesmos dois DPs. Desativar a publicação mantém zero modelos dp_*
  habilitados. Não houve acesso a bases de dados no parsing.
- CLI oficial local 1.1.2 PASS, seis regras; remote/runtime NOT_RUN e onboarding
  UNVERIFIED. Não comprova recursos ou política da instância real.
- Dois dbt build em PostgreSQL 18.4 sintético passaram, cada um com 110 modelos,
  183 data tests e um unit test, todos os resultados pass/success. O ensaio leu
  as 26 relações e confirmou os 23 censos históricos e 15 de catálogo vazios.
  A regressão de visibilidade de cargas incompletas continuou rejeitada e os
  registos committed foram restaurados pelo teste descartável.

Os outputs de negócio são vazios; o unit test inclui casos povoados. Não comprova
paridade de dados reais, precisão do histórico povoado, capacidade/limites de
ligações, transporte, publicações estáveis sob falha ou recuperação operacional.
O dbt usou uma role de fixture NOSUPERUSER, com leitura raw e ownership dos seus
schemas de transformação. O teste administrativo de visibilidade é sintético.
Nenhum certificado, secret ou dado real foi usado.

Runtime079 e PostgreSQL18.4 foram reutilizados por digest, com source readonly,
limites de CPU/memória, nenhuma porta publicada e rede interna só para a fixture.
Os testes de parsing usaram network none. Os containers/rede próprios do ensaio
SQL foram removidos pelos IDs e labels conferidos; logs e artefactos nativos
ficam T2 privados no projeto home-telemetry, revisão após 14 dias sem eliminação
automática. Hashes e resultados em telemetry-source-offline-07358c0-2026-12-17.json.

## Limites de deployment e próximos recursos

A candidata selecionada no Airflow-Management permanecia a65469b no último
readback. Source073 CI/parse/build não alteram essa seleção nem concedem grants.
Os seis pedidos PostgreSQL de destino com owner NOLOGIN coincidem com o compilador
7035fe3; o pin público 05564a12 tem src/scripts/contracts idênticos por git diff.
A autoridade #39 e a janela Knowledge continuam coordenadas pela sessão do manager.
Não foi feito merge, dispatch ou apply de plataforma pela Casa.

A source atual acrescentou a Connection home_telemetry_energy_feed para publicação,
com referências ainda por vincular pelo seu lifecycle nativo. O lote de seis
pedidos PG só cobre a base e duas roles de destino. Leitura de catálogo/Recorder
continua a requerer casa_tapo pelas Connections #422/#425; continuam excluídas do
registo DEV até binding ou snapshot autorizado. Não inventar endpoints, catálogos
live ou atribuir acessos ao completar a migração. Emissão mTLS, grants, recursos,
integração, segurança, lineage/alertas, paridade, rollback e PRD permanecem gates.

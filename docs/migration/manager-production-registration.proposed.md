# [Production onboarding] Registar os consumidores Casa para promoção faseada por contratos

## Objetivo

Preparar o registo administrativo PRD dos consumidores privados da Casa, começando
por Telemetry e depois Electricity, Water, Climate e Device Health. O pedido
habilita o onboarding e a leitura da origem pelo fluxo existente; não ativa
manifestações, DAGs, acessos, recursos ou exceções. Não altera serviços legados.

| Ordem | Project ID | Repositório | Branch PRD |
|---|---|---|---|
| 1 | home-telemetry | PedroMglo-Labs/home-telemetry | main |
| 2 | home-electricity | PedroMglo-Labs/home-electricity | main |
| 3 | home-water | PedroMglo-Labs/home-water | main |
| 4 | home-climate | PedroMglo-Labs/home-climate | main |
| 5 | home-device-health | PedroMglo-Labs/home-device-health | main |

## Contexto e prioridade

O proprietário confirmou a infraestrutura PRD pronta e priorizou a passagem a
produção. A API confirmou pedrolabs-prd-airflow online, label
`airflow-production-vps`. Isso não é recibo de deployment de consumidores.
Na política observada em 3976fab, os cinco projetos só têm registo DEV;
projects/prd contém apenas Casa antiga e conformance-files. Não foi encontrado
pedido PRD equivalente; o #355 é estritamente DEV.

Telemetry tem a candidata congelada 07358c0, CI49945530497 e qualificação
isolada: cinco DAGs, dbt parse e dois builds PostgreSQL sintéticos de 110 modelos,
183 data tests e um unit test. PR consumidor #8 prepara main em rascunho:
https://github.com/PedroMglo-Labs/home-telemetry/pull/8 . DEV efetivo do consumidor
ainda está retido em PRE-03/POST pendente; não é qualificação para PRD.

## Abordagem administrativa

1. Reutilizar o registo e a instalação App read-only já revistos, com escopo de
   checkout por repositório, e verificar a referência de secret no environment
   production. Não copiar chaves/tokens para consumidores. A referência existente
   é AIRFLOW_CONSUMER_READER_PRIVATE_KEY; presença não prova checkout funcional.
2. Habilitar o âmbito administrativo production de forma faseada. Preparar primeiro
   Telemetry; registar os restantes quando a fase anterior e os seus próprios
   gates permitirem. Manter perfis, recursos e ativação sujeitos à autoridade;
   um manifesto consumidor não se autoatribui privilégios.
3. Completar metadados/perfil/bindings PRD de Telemetry pelo mecanismo existente.
   Reutilizar os contratos nativos da source, sem pedidos manuais redundantes.
   DEV e PRD têm estados, volumes, artefactos, secrets, Connections e recibos
   independentes; não herdar grants do antigo Casa ou DEV.
4. Confirmar a transferência main/air-dev com o mesmo SHA literal: source main é
   ancestral de 07358c0 e permite FF graficamente. Usar PR para revisão/CI e o
   procedimento suportado, sem force-push ou alteração de proteções. Se um merge
   gerar SHA M, publicar/qualificar M em DEV antes de pedir PRD. Igualdade de árvore
   não satisfaz o gate de promoção.
5. Só depois de registo, main correta e prova DEV válida, usar Request Deployment
   production normal. Reutilizar qualquer pedido nativo existente. Recursos,
   runtime, exceções, PRE/POST e operação mantêm os seus gates independentes.
6. Promover em sequência Telemetry → Electricity → restantes, conforme contratos
   de produtos e refs locais. Projetos/produtos condicionados mantêm-se inativos
   até cobertura e qualidade reais. Não ativar os outros por antecipação.

## Dependências de runtime e PostgreSQL

A imagem 079967d está atestada para DEV e mantém production_allowed=false.
Aprovação DEV #492/#493/#494 não é autorização PRD. Qualificar a imagem/lock e a
necessidade de exceção PRD pelos mecanismos existentes, conservando os findings
e o adiamento de remediação decidido pelo proprietário. A proposta exata em
production-admission-2026-12-17/ é apenas para revisão; não concede aceitação de
risco ou elegibilidade da imagem. Não reabrir remediação #163 nesta migração.

A autoridade PG PRD tem apenas metadados Airflow/Marquez no último readback.
O operador deve registar a base canónica home_telemetry, owner NOLOGIN e duas
roles de workload, scopes/bindings/leases/PKI próprios, pelo catálogo PRD e pelos
seis requests nativos de main. Mesmos nomes SQL não autorizam reutilizar
certificados, decisões ou recibos DEV. Instância e ambiente devem ser provados.
Não criar/recriar bases ou DDL como efeito deste issue administrativo.

Leitura legacy/Recorder (#422/#425) continua fora do registo DEV até binding ou
snapshot autorizado. A Connection home_telemetry_energy_feed introduzida no PR#2
precisa de decisão própria; o lote PG de destino não cobre essa publicação.

## Riscos e controlos

Evitar SHA de merge diferente da prova DEV, source scaffold em main, imagem ainda
não elegível, recursos só aprovados mas não entregues, ou promoção durante uma
janela APPLYING/RESUMING. Coordenar a main do manager e a janela Knowledge; não
repetir dispatches concorrentes. Preservar dados, histórico e rollback; não apagar
estado nem reativar PIF/legacy. Manter o coletor E-REDES cloud no repo original.

## Testes e critérios de aceitação

- Registo PRD apenas nos IDs/repos/branches revistos, checkout read-only efetivo e
  recusas de origem/ambiente não autorizado. CI e revisão humanos nativos verdes.
- Promoção recusa outro SHA, prova DEV incompleta, imagem não elegível, exceção
  expirada/ausente ou recursos não entregues; mantém gates PRE/POST.
- Perfis/bindings PRD separados e provados; isolamento PostgreSQL e de secrets
  testado negativamente. Código/DAGs de autores de confiança não são uma sandbox.
- Primeiro rollout/execução PRD só após validação DEV E2E e autorização nativa;
  reconciliar dados, qualidade, Assets após commit, lineage/alertas e rollback.
- Registar recibos e evidências por fase. Fechar este issue apenas pelo registo
  administrativo concluído; deployment, dados e retirada têm critérios próprios.

Este pedido não altera código da plataforma nem concede recursos, decisão de
risco, deployment ou execução de DAGs. A integração administrativa usa o PR e a
identidade humana exigidos pelo AGENTS.md do manager.

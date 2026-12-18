# Telemetry — prioridade PRD em 18/12/2026

O proprietário renovou a prioridade de passagem a produção. Este pacote dá
continuidade ao pedido administrativo #512 já autorizado; não abre outro issue,
não aceita risco nem autoriza deployment. A Casa não modifica a plataforma.

## Estado e sequência verificáveis

| Ordem | Evidência necessária | Estado observado / próximo responsável |
|---|---|---|
| 1 | Destino PostgreSQL DEV | Concluído no run 50038207759: seis pedidos VERIFIED; dois CONNECT conferidos nativamente pela Casa em 17/12. Recibos são temporários e devem ser revalidados no consumo. |
| 2 | CA e política PKI DEV | Não há custódio/operador nomeado ou recuperação ativa confirmados pelo manager. Faltam histórico/índice/seriais/CRLs ou decisão sobre substituição controlada; alias hometelemetrypki por integrar. Informação solicitada ao proprietário. |
| 3 | Certificados, bindings e teste no worker | Dependem da fase 2 e das decisões nativas. CONNECT não prova TCP/TLS, schema grants ou funcionamento do DAG. Não inferir o método de autenticação Telemetry pela decisão exclusiva do PDKP. |
| 4 | Origens e feed | Legacy/Recorder precisam de snapshot/binding explicitamente autorizado; raw/dbt não concedem esses acessos. energy_feed requer schema/publisher/grants e prova próprios. |
| 5 | Qualificação DEV real | #509 para 07358c0 continua PRE-03 FAIL; POST pendente. Fixtures anteriores não são prova operacional. |
| 6 | Runtime PRD e exceção exata | Imagem 079 mantém production_allowed=false em manager 5ebcea1. Preparar revisão/qualificação com o tuplo abaixo, em paralelo com CA. |
| 7 | Prova DEV na VPS | A sessão do manager confirma que promotion_checks.dev_proofs continua a exigir prova local do host DEV; transporte suportado entre hosts sem implementação/PR confirmado. Preservar gate do mesmo SHA. |
| 8 | Source e recursos PRD | #8 OPEN/DRAFT, main ainda f299983 scaffold. #556 é um pedido automático desse scaffold, não uma release qualificada. Metadados/perfil/PG/bindings/leases PRD próprios continuam necessários. |
| 9 | Execução, reconciliação e cutover | Só depois dos gates anteriores: backfill/incremental, qualidade, Assets, lineage/alertas, isolamento, desempenho e recuperação/rollback; retirar legacy apenas após paridade autorizada. |

A App de leitura PRD foi instalada e testada para PDKP no run 50300315334,
segundo o manager. Telemetry requer teste da sua própria origem/SHA. O PR #652
trata suporte cert-only na plataforma e continua separado; não preencher uma
password fictícia para satisfazer um gate.

## Pedido exato de qualificação do runtime PRD, pelo #512

- Consumidor: PedroMglo-Labs/home-telemetry; project_id home-telemetry.
- Candidata: 07358c0e17a30083ca66a0ff36b48671d5c32306; preservar source e lock.
- Contrato nativo: airflow/contracts/runtimes/home-telemetry-py312-v2.yml nessa source.
- Runtime: home-telemetry-py312-v2, tipo docker.
- Imagem: sha256:079967d254a38c8a5de88fec2fd677eda552d6b57e6b1ca81f698f2482aaf7a7.
- Lock: 2a1fcdda7d493114f521f1079dadd409e6439cc8e5e78d6fef139c940ac02e65.
- Relatório: 09fee5294d0039968ec89ec2e1b37b1e876fd332fad19b57d2518a5e194f2ee2.
- Evidência: docs/evidence/DEPENDENCY-AUDIT-HOME-TELEMETRY-DEV-SUCCESSOR.json.
- Findings conservados: orjson 3.13.0, PYSEC-2026-4403/4404/4405/4406.
- Exceção PRD proposta, ainda não decidida: home-telemetry-py312-v2-prd-deps,
  DEPS-SECURITY, validade proposta até 15/01/2027 23:59 UTC.
- required_by: home-telemetry.iot.ingest_recorder, reconcile_recorder,
  ingest_catalog, build_canonical_telemetry e migrate_historical_baseline
  (todos com o mesmo prefixo home-telemetry.iot.).

Objetivo: o manager revê o tuplo já preparado e indica os testes/evidências
necessários para a qualificação PRD pelos mecanismos existentes, preparando
uma proposta administrativa própria quando existir evidência suficiente.
Reutilizar os relatórios existentes conforme os gates; conservar findings e o
adiamento da remediação. Não alterar políticas, trocar imagem/lock ou reabrir
remediação #163 nesta migração. Não copiar decisões DEV ou exceções Casa.

Aceitação: digest/lock/distribuição dlt oficial comprovados; runtime e recursos
reproduzíveis no worker PRD; relatórios ligados ao artefacto exato; testes reais
isolados proporcionais à qualificação; decisões nativas de risco/runtime no
ambiente correto e dentro da validade; rejeição de outra imagem/lock/SHA ou
exceção ausente/expirada. Atestação, aceitação de risco, concessão de recurso e
qualificação DEV/PRD são evidências independentes. Nenhuma está concedida por
este pedido. Qualificação estática ou aprovação não equivale a deployment.

## Portabilidade avaliada, sem mudar a source

Os contratos legacy/Recorder fixam host postgres e schema casa_tapo. Os três
leitores também verificam esse nome de base. Um snapshot com outro nome exige
revisão dos contratos, guards e testes; novos hashes e nova seleção DEV. O
manager confirmou que não há outra sessão a alterar esses ficheiros. Ainda
assim, não foi aplicado um mapping presumido: aguardar a origem aprovada e
usar os bindings nativos por ambiente. A avaliação não concedeu acesso legado.

## Fontes da verificação

- Manager observado: 5ebcea1e6c676fa4391f80208640124303e9e776,
  policies/project-bindings.json e policies/runtime-images.json.
- DEV: https://github.com/PedroMglo/Airflow-Management/issues/509#issuecomment-7846500713
- PRD scaffold: https://github.com/PedroMglo/Airflow-Management/issues/556#issuecomment-7845502623
- Release: https://github.com/PedroMglo-Labs/home-telemetry/pull/8
- Registo: https://github.com/PedroMglo/Airflow-Management/issues/512
- PKI preparada: telemetry-pki-dev.proposed/README.md.

# Decisão necessária para o runtime de produção — 14/12/2026

O proprietário pediu avançar para produção e retirar o legacy. O runtime Casa v2
continua autorizado apenas em conformance. Esta proposta não altera uma policy,
não aprova um runtime e não concede acesso a dados.

## Factos verificados

- PyPI e releases oficiais consultados: orjson 3.13.0 e dlt 1.33.0 são as versões
  estáveis atuais. O dlt oficial exige orjson em CPython/Linux, mesmo quando se
  seleciona o seu backend oficial simplejson.
- Os quatro advisories PYSEC-2026-4403/4404/4405/4406 continuam sem versão
  corrigida indicada na auditoria do v2. O gate mantém `production_allowed: false`.
  A exceção atual não autoriza produção nem carga real.
- Os runtimes oficiais já aprovados para produção no manager são core e dbt;
  não incluem dlt. Não satisfazem, sozinhos, os componentes ativos da Casa.
- O manager tem um candidato downstream não aprovado para produção:
  `sha256:72157a7f5c68c8968b8febe12de4ec9d350d22b682550dfa8f3dfee6e8fa3815`.
  Contém `dlt==1.33.0+platform.simplejson.1`, sem orjson instalado.
- Esse wheel altera apenas metadata de empacotamento: elimina três requisitos
  orjson e identifica uma versão local. Os 621 ficheiros de biblioteca foram
  comparados byte a byte com o wheel oficial. O backend executado é o simplejson
  oficial. Trata-se de uma distribuição downstream, não de uma release oficial.
- Proveniência publicada no manager: upstream wheel SHA256
  `9eaca253a17af574e108abfc64cb2a5f1eccae765723f2e13c9a7e0c0a77dc7a`,
  wheel downstream SHA256
  `8bcc68fba803641860b677b35923e2a539a18f4d0462d03ac407f8756507f1ac`.
  A auditoria mapeia o código dlt para a versão upstream verificada; não omite
  esse pacote nem ignora advisories para fazer passar o relatório.

## Escolha

1. **Manter exclusivamente distribuições oficiais:** aguardar uma release dlt
   que dispense orjson ou uma versão orjson corrigida. Preparar os restantes
   gates sem promover o v2 vulnerável ou alargar informalmente a exceção.
2. **Avaliar o candidato downstream já preparado no manager:** construir no
   projeto um runtime candidato com essa proveniência explícita e as ferramentas
   oficiais necessárias à Casa. Fixar lock/imagem, auditar todos os ambientes e
   filesystem ativo, testar incrementalidade, replay, precisão, estado, dbt,
   lineage e rollback. Publicar o Runtime Contract nativo com os hashes reais.
   A plataforma decide a aprovação e registo de produção pelos mecanismos
   vigentes; esta escolha não muda `production_allowed` nem autoriza deployment.

Na segunda opção, não alterar código de biblioteca dlt, inventar um fork funcional
ou esconder dependências. Exigir `DLT_USE_JSON=simplejson` antes de importar dlt;
testar ausência de orjson. Preservar os runtimes anteriores para rollback.
Documentar manutenção: voltar à distribuição oficial quando existir uma solução
compatível e aprovada. A compatibilidade com os formatos/checkpoints existentes
tem de ser demonstrada, não inferida apenas da igualdade dos ficheiros.

## Gates independentes ainda necessários

- Rede Microsoft funcional e renovação real no worker: pedido nativo manager #46.
- Registo administrativo Casa/production ausente; a autorização conformance não
  se propaga. Connections, Pools, volumes, rede e runtime de PRD exigem decisões
  do respetivo ambiente, sem copiar secrets DEV/conformance.
- O contrato de produção usa branch `main`; preparar sucessão e aprovação por PR,
  sem alterar a main operacional antes dos testes de paridade e recuperação.
- Baseline real, backup restaurado, reconciliação, continuidade, desempenho,
  lineage, alertas, rollback e aceite dos consumidores antes do cutover.
- Inventário concreto de remoção e decisão antes de eliminar dados, software,
  credenciais ou branches. Preservar a VM, serviços domésticos e coletor cloud.

Referências: [releases orjson](https://github.com/ijl/orjson/releases),
[advisory 4404](https://osv.dev/vulnerability/PYSEC-2026-4404),
[packaging do manager](https://github.com/PedroMglo/Airflow-Management/blob/eafe97b63350a9298c10a50b80a7e2701a91b755/infrastructure/runtime/dlt-packaging.json),
[proveniência e auditoria](https://github.com/PedroMglo/Airflow-Management/blob/eafe97b63350a9298c10a50b80a7e2701a91b755/docs/evidence/CLEAN-RUNTIME-DEPENDENCIES.json),
[runtime endurecido](https://github.com/PedroMglo/Airflow-Management/blob/eafe97b63350a9298c10a50b80a7e2701a91b755/docs/evidence/HARDENED-RUNTIME-IMAGE.json).

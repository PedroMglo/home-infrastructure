# Qualificação DEV da Casa — proposta de execução

Estado: preparação do consumidor. Não é uma autorização, manifesto aplicado ou
prova de promoção. O registo publicado do manager em `be979df` permite apenas
`production` para a Casa; o pedido nativo `development` é rejeitado como
`Unregistered project or environment`. O manifesto DEV atual é a referência
conformance desativada, não uma qualificação development da revisão candidata.

## Origem e sequência

1. O owner do manager regista Casa/development pelo contrato existente e revê a
   substituição administrativa do alias conformance desativado. Mantém-se o
   histórico/volumes anteriores. O perfil DEV não recebe credenciais PRD.
2. A Casa adapta os destinos e fixtures DEV, desenvolvendo apenas em `airflow`.
   O Project Contract publicado já admite `environment: null`; campos físicos
   nullable das Connections podem ser resolvidos pelo registo administrativo,
   mantendo os IDs lógicos. A adoção gera os novos pedidos/hashes aplicáveis;
   nenhuma autorização existente é presumida para uma configuração alterada.
3. Uma promoção revista publica o mesmo commit candidato em `main` e `air-dev`,
   sem alterar `dev` do coletor E-REDES. O SHA usado em DEV e PRD tem de coincidir;
   um merge posterior cria outro SHA e exige qualificação correspondente.
4. Executar Request Deployment para development e descoberta dos contratos
   nativos. Aprovações, backend, mTLS, Pools, runtime, volumes e rede são
   independentes dos recursos PRD. Não construir issues manuais de recursos.
5. Executar os módulos reais em Airflow DEV, com entradas sintéticas controladas
   e outputs DEV. Qualificar carga, incremental/replay, reconciliação, recuperação,
   builds e testes dbt. A referência energética genérica permanece um teste de
   plataforma; não substitui estas verificações do código Casa.
6. O manager lê API Airflow, SHA/worker/runtime e artefactos nativos da tentativa
   observada. Só então recuperar a transação PRD e repetir PRE/POST pelo fluxo
   revisto. Não copiar artefactos de ensaios offline para simular runs DEV.

## Recursos a vincular administrativamente

Usar os mesmos IDs lógicos por ambiente e os contratos v1 existentes. O registo
DEV tem de vincular explicitamente bases de dados e roles próprias de teste;
nomes físicos finais pertencem ao owner PostgreSQL/manager. Nenhum destino DEV
pode resolver para `casa_tapo` ou `acounting` reais.

| Grupo | Recursos necessários | Isolamento e prova |
| --- | --- | --- |
| PostgreSQL IoT | Source Recorder, source arquivo/catálogo, raw loader, dbt | Base DEV com projeções sintéticas; roles e certificados DEV; escrita cruzada/produção negada |
| PostgreSQL E-REDES | Raw loader e dbt | Base DEV exclusiva; originais e manifests sintéticos, sem leitura/escrita no OneDrive real |
| Execução | Runtime v2/lock auditado, worker, Pools tasks/dlt | Capacidade DEV autorizada; um writer dlt; nenhuma credencial PRD no worker |
| Estado | Volume dlt DEV | `state_dir/<pipeline_name>/state.json`; recuperação nativa do destino |
| Artefactos | Volume de artefactos DEV | Tentativas isoladas, ficheiros privados e retenção administrativa |
| Origem Git | Identidade de leitura e SHA aprovado | Branch `air-dev`, bundle completo `airflow/`, key read-only |
| Observabilidade | Logs/notificadores/lineage nativos | Identidade física DEV, sem consumidores ou assets PRD |

A preparação de fixtures pertence ao ambiente DEV autorizado. Acesso de
administração usado nos testes locais não pode ser transportado para um worker.
Os testes devem reutilizar sources/pipelines dlt e modelos dbt da revisão real;
fixtures alteram entradas, não substituem o comportamento a qualificar.

## Produtores e artefactos da Casa

A tabela é informação de integração para o owner do manager. Não constitui um
novo formato de contrato nem substitui o mapa administrativo autorizado.

| DAG (`casa-inteligente.`) | Task produtora | Componente | Comportamento nativo |
| --- | --- | --- | --- |
| `iot.ingest_recorder` | `ingestion.load_recorder` | dlt | Cursor incremental `state_id`; demonstrar progresso, replay e estado recuperado |
| `iot.reconcile_recorder` | `ingestion.load_recorder` | dlt | Reconciliação do intervalo retido, sem cursor incremental nesta extração |
| `iot.archive_legacy` | `ingestion.load_archive` | dlt | Baseline integral/census e merge insert-only por geração |
| `iot.ingest_catalog` | `ingestion.load_catalog` | dlt | Captura integral, revisões e replace transacional da projeção atual |
| `energy.ingest_originals` | `ingestion.load_originals` | dlt | Originais/manifests e deduplicação insert-only por identidade/conteúdo |
| `iot.build_models` | `transformation.build_models` | dbt | Modelos e testes Recorder |
| `iot.build_legacy_models` | `transformation.build_models` | dbt | Arquivo, census, relações e semântica histórica |
| `iot.build_native_models` | `transformation.build_models` | dbt | Catálogo/projeções/composição e testes nativos |
| `energy.build_archive` | `transformation.build_models` | dbt | Modelos e testes dos originais existentes |

Não inventar um cursor para uma baseline integral, catálogo sem update cursor
fiável ou reconciliação. O manager precisa de verificar sucesso/pacotes/identidade
para todos os produtores, e exigir progresso incremental onde o pipeline o usa.
A prova de incrementalidade do projeto vem do Recorder; não deve obrigar a alterar
a semântica dos outros carregamentos. A adaptação local do manager ainda exige
incremental em cada produtor dlt: esse ponto continua por alinhar/publicar.

Layout de tentativa preparado na Casa:

```text
artifact_root/
  <str(UUIDv5(NAMESPACE_URL, dag_id + run_id))>/
    <task_id>/
      <try_number>/
        dlt/load_info.json
        # ou dbt/{manifest.json,run_results.json,...}
```

`LoadInfo.asdict()` é serializado pelo JSON oficial dlt, depois da verificação
de jobs falhados. O ficheiro é privado e publicado por rename atómico. Não é um
resumo PASS, transporte de dados ou checkpoint. Os pipelines mantêm identidade
estável e `restore_from_destination=True`. Os DAGs passam a raiz de estado do
ambiente diretamente ao dlt, evitando um nível redundante por tipo de fonte.
Não remover/mover working directories antigos; antes de promover, verificar
packages pendentes e recuperação nativa. Não houve execução de negócio PRD.

## Aceitação antes de recuperar produção

- Registo DEV e recursos aprovados/efetivamente verificados, sem acesso PRD.
- Publicação do suporte do manager aos produtores/tentativas e modalidades de
  carga; código local ou commit ainda não publicado não é uma capacidade ativa.
- Runs reais DEV da revisão candidata, incluindo duas cargas incrementais,
  replay sem duplicação, reconciliação tardia e recuperação de estado dlt.
- LoadInfo nativo sem jobs falhados/pendentes e artefactos dbt correspondentes,
  com testes reais aprovados. Uma tentativa anterior não preenche a atual.
- API/worker/SHA/runtime e política coincidentes; falhas e skips não mascarados.
- PRE-08/09/10 preenchidos por observações administrativas; nenhum recibo ou
  documento do consumidor pode conceder PASS.
- Recuperação PRD, POST, OAuth funcional e validação de dados/lineage/alertas
  mantêm as provas próprias. Preservar PostgreSQL, VM e o coletor cloud.

# Casa Inteligente — integração Airflow

Branch órfã `airflow`, independente das branches da aplicação. Apenas esqueleto;
sem modelos ou integrações de negócio. O DAG manual
`casa_inteligente_deployment_smoke` testa apenas o runtime e deployment.

O repositório privado PedroMglo/Airflow-Management fixa o commit desta branch no
catálogo central e usa o GitDagBundle oficial com `subdir: airflow`. O bundle
inteiro chega ao DAG processor e aos workers; não usar apenas `airflow/dags`.
DAGs futuros vivem em dags/ e podem localizar scripts/ e dbt/ relativamente ao
seu próprio `__file__` (raiz = `Path(__file__).resolve().parents[1]`).

O runtime dbt isolado está em `/opt/airflow/runtimes/casa-inteligente/bin/dbt`.
Os perfis e credenciais são fornecidos pelo gestor, fora deste Git. Artefactos
(dbts target/logs) devem ir para diretórios de execução graváveis, fora do bundle.
`requirements.txt` declara apenas dependências adicionais do projeto; alterações
exigem novo lock/imagem pelo gestor antes de promover o commit.

Validação: estrutura, ausência de imports inválidos, obtenção do bundle por SHA,
acesso dos workers e `dbt parse` do projeto vazio. Nenhuma transformação é executada.
Para promover: publicar commit nesta branch, validar no gestor e atualizar o SHA
no catálogo por revisão. Rollback: reverter o catálogo para o SHA anterior,
conservando a imagem/runtime compatível. Não reescrever histórico nem modificar
as branches existentes. Extração/ingestão futura segue a PIF autorizada.

A stack oficial é Airflow (orquestração), dlt OSS (ingestão futura na camada raw),
dbt (transformações futuras) e PostgreSQL. Ver dlt/README.md para descoberta de
configuração, persistência de estado, isolamento e recuperação. O smoke é manual,
sem schedule e sem carga de dados; a sua task chama scripts/runtime_smoke.py.

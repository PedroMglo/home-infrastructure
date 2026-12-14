# Destinos físicos e profiles dbt — 14/12/2026

As nove pipelines de migração continuam manuais, pausadas por defeito, opt-in e
sujeitas ao gate do manager. Este incremento prepara a execução de produção;
não concede recursos, muda o ambiente ou ativa qualquer DAG.

## Identidade dos datasets

Os Assets atuais nomeiam PostgreSQL `postgres:5432`, bases `casa_tapo` para IoT
e `acounting` para E-REDES, com os schemas shadow revistos nos contratos.
As cinco tasks de ingestão e quatro builds dbt confirmam tipo, host, porta e base
da Connection antes de iniciar os processos. Uma divergência falha sem chamar o
loader ou dbt. A verificação preserva a correspondência dos Assets declarados;
a autorização e a verificação de acessos continuam a pertencer ao manager.

Não tratar aliases DNS como equivalentes nem substituir estes destinos para
ensaiar DEV. A evolução para outro ambiente exige bindings, identidades de
datasets e contratos coerentes, mantendo o isolamento. Os guards de produção
continuam ativos enquanto esse percurso não estiver autorizado.

## dbt nativo, uma Connection por destino

Os builds de migração copiam `dbt/profiles.example.yml`, sem alteração, para
`<artifact_root>/<run>/<task>/<tentativa>/profiles/profiles.yml`. A pasta usa
modo 0700 e o ficheiro 0600. A configuração usa exclusivamente campos da
Connection aprovada e variáveis de ambiente nativas do dbt; o template não tem
credenciais. A password passa por `DBT_ENV_SECRET_CASA_PASSWORD`, sem argv,
ficheiro de perfil com valores privados ou XCom.

Host, porta, base, utilizador, certificado, chave e CA vêm da mesma Connection.
É obrigatório `verify-full`, paths absolutos para o material mTLS e timeout de
ligação inteiro entre 1 e 60 segundos. O dbt valida o perfil pelo adapter oficial;
negociação TLS e permissões SQL reais continuam a precisar de teste operacional.

O target local do profile chama-se `migration`, com uma thread. A macro existente
de schema mantém os schemas explícitos dos modelos; o schema default é
`casa_migration_marts`. Não há prefixos novos ou alteração de modelos SQL.
`--profiles-dir` aponta sempre ao perfil da tentativa, incluindo o processamento
OpenLineage dos artefactos dbt. Um profile externo ou `DBT_PROFILES_DIR` herdado
não escolhe outro destino. A referência sintética conserva o seu perfil central.

## Validação

- Dez DAGs passaram parsing com as policies existentes; todos os recursos
  ausentes continuaram bloqueados. Nenhum DAG ganhou schedule ou novo ID.
- Dez testes dos corpos das tasks passaram. Incluem opt-out, ambiente de
  conformidade, erro dbt, timeout de lineage, perfis distintos por tentativa,
  destinos errados, TLS degradado e casos positivos de ingestão. São testes
  com SDK real e I/O simulado, não DagRuns operacionais.
- `check_dbt_profiles.py` executa `dbt parse` real com os profiles gerados pelas
  tasks, em container sem rede nem secrets. Verifica as bases no manifest e
  ausência da password sintética nos ficheiros. Não executa `dbt build` ou SQL.
- A suite normal de 126 testes, Ruff e os hooks continuam a ser obrigatórios.

Fixtures são T2, exclusivamente sintéticas, em tmpfs descartável. Logs privados
do projeto são T1 e conservados até revisão; nenhuma eliminação de recursos
anteriores é autorizada. Código e template pertencem à Casa, dentro do bundle.

Referências oficiais: [profiles PostgreSQL](https://docs.getdbt.com/docs/core/connect-data-platform/postgres-setup),
[variáveis secretas](https://docs.getdbt.com/reference/dbt-jinja-functions/env_var).

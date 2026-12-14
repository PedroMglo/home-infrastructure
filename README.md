# Casa Inteligente

Esta branch `airflow` prepara o sucessor completo do projeto: aplicação da casa,
configuração pública, testes e arquitetura de dados. A consolidação ainda não
promove a branch para `main`, não instala serviços nem migra dados reais.

| Área | Conteúdo e responsabilidade |
|---|---|
| `seeds/`, `blueprints/` | Configuração inicial pública, dashboards e automações Home Assistant |
| `home.py`, `lab.py`, `deploy.py`, `home.json` | Ferramentas existentes do HA Container, preservadas para compatibilidade e recuperação histórica |
| `tests/`, `tools/`, `ci.py` | Regressão da aplicação e diagnóstico de desenvolvimento |
| [`airflow/`](airflow/README.md) | Orquestração Airflow 3, ingestão dlt, transformação dbt e contratos de recursos |
| [`docs/`](docs/succession.md) | Consolidação, operação, inventário das fontes e critérios de promoção |

A instalação Home Assistant em VM continua no seu ambiente atual. As ferramentas
de Container preservadas não gerem essa VM. `home.json` conserva o contrato público
da antiga instalação de produção; a sua presença não declara esse container ativo.
Não executar arranque, deployment ou restauro destas ferramentas na VM.

As automações domésticas pertencem ao Home Assistant; o Airflow orquestra a
arquitetura de dados. Host, serviços globais, rede e gestão da VM pertencem ao
sysworkspace. Airflow-Management autoriza recursos e deployments de dados pelo
contrato vigente, com `branch: airflow` e `bundle_path: airflow`.

## Desenvolvimento

```sh
python3 ci.py
ruff check home.py lab.py ci.py deploy.py tests tools airflow
```

Os testes da aplicação usam mocks e diretórios temporários. O comando de CI não
arranca containers, não consulta serviços nem lê dados privados. Os ensaios de
integração da arquitetura de dados têm requisitos e evidência próprios em
[`airflow/docs/runbook.md`](airflow/docs/runbook.md).

Dados ativos, configurações privadas, credenciais, backups, discos da VM,
ambientes virtuais e artefactos permanecem nos ambientes originais, fora do Git.
Os antigos schedulers e consumidores PIF não são ativados nesta branch. O código
de dados ainda por substituir está identificado no
[inventário de fontes](docs/migration/source-inventory.json), com referências
imutáveis e tarefas da [milestone de migração](https://github.com/PedroMglo/home-infrastructure/milestone/1).

Ver [operação](docs/operations.md), [contribuição](CONTRIBUTING.md) e
[plano de sucessão de main](docs/succession.md). E-REDES mantém exclusivamente
a funcionalidade já desenvolvida, sem novos endpoints, parsers ou modelos.

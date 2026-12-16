# Casa Inteligente

Este repositório conserva a aplicação da casa, configuração pública, testes,
ferramentas operacionais e coletor E-REDES cloud. A arquitetura de dados está a
ser separada em cinco consumidores privados na organização PedroMglo-Labs.
A branch `airflow` preserva a baseline até à qualificação e transição; a criação
dos novos repos não promove branches, instala serviços ou migra dados reais.

| Área | Conteúdo e responsabilidade |
|---|---|
| `seeds/`, `blueprints/` | Configuração inicial pública, dashboards e automações Home Assistant |
| `home.py`, `lab.py`, `deploy.py`, `home.json` | Ferramentas existentes do HA Container, preservadas para compatibilidade e recuperação histórica |
| `tests/`, `tools/`, `ci.py` | Regressão da aplicação e diagnóstico de desenvolvimento |
| [`airflow/`](airflow/README.md) | Baseline do consumidor Casa em retirada, preservada até ao cutover validado |
| [`docs/`](docs/succession.md) | Consolidação, operação, inventário das fontes e critérios de promoção |

A instalação Home Assistant em VM continua no seu ambiente atual. As ferramentas
de Container preservadas não gerem essa VM. `home.json` conserva o contrato público
da antiga instalação de produção; a sua presença não declara esse container ativo.
Não executar arranque, deployment ou restauro destas ferramentas na VM.

As automações domésticas pertencem ao Home Assistant; o Airflow orquestra a
arquitetura de dados. Host, serviços globais, rede e gestão da VM pertencem ao
sysworkspace. Airflow-Management autoriza recursos e deployments de dados pelo
contrato vigente. Os novos consumidores usam `air-dev`/development e
`main`/production, sem herdar grants do consumidor Casa.

| Consumidor | Código candidato |
| --- | --- |
| Telemetria | [home-telemetry](https://github.com/PedroMglo-Labs/home-telemetry/tree/air-dev) |
| Eletricidade | [home-electricity](https://github.com/PedroMglo-Labs/home-electricity/tree/air-dev) |
| Ambiente interior | [home-climate](https://github.com/PedroMglo-Labs/home-climate/tree/air-dev) |
| Fugas de água | [home-water](https://github.com/PedroMglo-Labs/home-water/tree/air-dev) |
| Disponibilidade | [home-device-health](https://github.com/PedroMglo-Labs/home-device-health/tree/air-dev) |

O [registo da separação](docs/migration/use-case-consumers-2026-12-16.md) distingue
código portado, testes offline e gates pendentes. A componente Airflow deste repo
será removida após paridade, recuperação e retirada administrativa comprovadas.
O coletor e o runner E-REDES continuam aqui.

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

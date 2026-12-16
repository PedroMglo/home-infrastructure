# Consumidores por caso de uso — execução de 16/12/2026

Cinco repositórios privados criados na organização PedroMglo-Labs, plano Free.
A App dedicada foi verificada e CONSUMER_ORG definido no consumer-bootstrap.
Os cinco planos do workflow passaram. O proprietário recusou plano pago e
autorizou explicitamente privados sem os rulesets indisponíveis. Usou-se a
alternativa de onboarding manual privado documentada no manager, com CLI oficial
1.1.2 do commit e4558a8c077fe7e5a30a840131d4ad55c5646286. Não se alterou o manager,
a faturação, a visibilidade do repo antigo ou qualquer serviço.

## Código publicado

main contém a estrutura oficial inicial; air-dev contém a portabilidade candidata.

| Repo | SHA air-dev | Modelos | DAGs candidatos |
| --- | --- | ---: | ---: |
| [PedroMglo-Labs/home-telemetry](https://github.com/PedroMglo-Labs/home-telemetry/tree/air-dev) | `99f6cd6f4178d34be3e4439e2394d6a592f13857` | 84 | 5 |
| [PedroMglo-Labs/home-electricity](https://github.com/PedroMglo-Labs/home-electricity/tree/air-dev) | `ad7c6a19e6b4656a7123ee77afacc85e64b1762d` | 15 | 3 |
| [PedroMglo-Labs/home-climate](https://github.com/PedroMglo-Labs/home-climate/tree/air-dev) | `db4fba35a427b3b9c3184bb50d48a791d8d357df` | 18 | 1 |
| [PedroMglo-Labs/home-water](https://github.com/PedroMglo-Labs/home-water/tree/air-dev) | `c47d856012a075b76042538cec57d0001de8388b` | 2 | 1 |
| [PedroMglo-Labs/home-device-health](https://github.com/PedroMglo-Labs/home-device-health/tree/air-dev) | `fc6b6d22cd109033341d701f1cea09ba5f98948b` | 2 | 1 |

Os 121 modelos incluem variantes históricas de paridade, não apenas os outputs
finais a manter. As três SQL fixtures do exemplo sintético permanecem recuperáveis
na baseline Git; não viraram um novo caso de uso ou modelos de negócio. Fontes
e testes de ingestão foram separados em Telemetria/Eletricidade; os restantes
consumidores usam Airflow/dbt/lineage, sem dependência dlt desnecessária.

Foram preservados os algoritmos SQL e contratos de admissão das fontes. As
alterações são propriedade/namespaces de projeto, schemas e source() para
dependências entre repos. Os novos pipelines dlt têm identidades próprias; não
se copiou estado ou presumiu migração automática de checkpoints.

Matter/Tapo: bibliotecas portadas, dois DAGs de aquisição ainda por ligar a
interfaces operacionais revistas e aprovadas. Há 10 DAGs permanentes candidatos
e um temporário de arquivo; o alvo continua 12 permanentes e um temporário.
Todos os candidatos têm schedule manual, pausa inicial, opt-in e guard oficial.
Os guards de produção da baseline permanecem; DEV e cutover não estão qualificados.

## Validação comprovada e limites

- CLI do manager: PASS nos cinco consumidores, incluindo 17 contratos nativos
  preparados (dez Connections e sete recursos worker/Pool), sem aprovações herdadas.
- Parsing dbt de todos os 121 modelos: PASS, dbt 1.12.8/postgres 1.11.0, container
  existente de validação, sem rede, secrets ou acesso à base de dados. Testes SQL
  foram analisados, não executados contra dados.
- Parsing Airflow 3.4.1 com as políticas oficiais: PASS nos 11 DAGs, com catálogo
  administrativo exclusivamente sintético no container; IDs globalmente distintos.
- Guard oficial rejeitou ausência de registo; mocks dos seis builds provaram
  opt-out sem credenciais, falha dbt propagada, artefactos por tentativa e ausência
  de password nos argumentos. Isso não constitui execução end-to-end.
- Testes unitários: 32 Telemetria e 49 Eletricidade PASS; lint/scanner de secrets PASS.
- Source CI no GitHub: PASS nas main e air-dev dos cinco repos. Os runs e SHAs
  estão registados no JSON e no histórico dos consumidores.

Nenhum dado real foi migrado, nenhum secret/checkpoint copiado e nenhum deployment
foi ativado. Novos project_ids exigem registo e identidade read-only de origem,
runtimes compatíveis, recursos, credenciais e gates por ambiente. A topologia
proposta usa casa_tapo com schemas próprios; o arquivo antigo E-REDES em acounting
permanece intacto e precisa de reconciliação/transferência validada antes do cutover.
Clima/Água/Disponibilidade têm lacunas de data tests próprias a resolver; parsing
não prova granularidade, resultados ou qualidade.

## Retirada autorizada do consumidor antigo

Inventário concreto: [airflow-consumer-retirement.json](airflow-consumer-retirement.json).
Não foi executada a remoção: falta demonstrar paridade funcional/de segurança,
recuperação, qualificação DEV e promoção controlada dos substitutos e retirar os
bindings antigos através da governação do manager. A criação dos repos não basta.

Depois desses gates, remover airflow/ e o workflow exclusivo de consumidor,
ajustar CI/hooks/README e retirar o registo Casa. Manter evidência de migração
em docs/migration/. Não apagar dados, secrets, estado, histórico, branches ou
worktrees. O coletor, runner e workflows E-REDES cloud e os serviços operacionais
continuam no repositório atual. Nenhuma intervenção do host foi efetuada.

## Armazenamento e assinatura

Checkouts novos em /home/pmglo/Projects/<repo>, owner do respetivo projeto, T1
interno até conclusão revista/cutover e janela de rollback. Os containers foram
descartáveis, sem rede, volumes de produção ou Docker socket no container.
Locks foram resolvidos offline com constraints da baseline, sem atualização de
versões ou instalação global. Commits locais usaram a dispensa expressa de
assinatura por comando; hooks/configuração global não foram desativados e esses
commits não são apresentados como assinados. Gates de release continuam próprios.

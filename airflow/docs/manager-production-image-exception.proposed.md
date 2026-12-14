# Proposta — exceção de auditoria da imagem Casa production

Estado: para revisão explícita; não implementada e sem alterações de políticas.
Owner: Airflow-Management. Não é remediação das vulnerabilidades; permite
formalizar um adiamento limitado e auditável, caso o proprietário aceite este
âmbito adicional ao contrato orjson já aprovado.

## Bloqueio reproduzido

O manifesto #235 passou origem/estrutura/contratos e gerou o PR #236. O preview
oficial index-only seleciona 16 contratos para Casa production e o controlo
nativo checked_runtime devolve `Production requires both profile and runtime approval`.
O perfil Casa já autoriza production; a imagem tem production_allowed=false e
image_audit_matches=31. A exceção publicada a54a88b6… só cobre os quatro advisories
orjson e preserva explicitamente o gate independente da imagem.

Imagem exata: `sha256:e873bf1173b10742ac88dce714282566af49cc740daaad1b3e280661e7447965`.
Lock dlt: `c5c4b68adad785a33ef8dba06bdae081bea00c0666f87a4dc7498bbb74bfdb4c`.
Relatório Grype original: `781dafd8ae6dc74713d3c9037eb884dbc37094139892910b61505a62705810ea`.
Auditoria observada de 14/12/2026: 31 matches, 1 Critical, 8 High, 13 Medium, 9 Unknown.
Há duplicação de advisories em localizações distintas; não confundir matches
com CVEs únicos. Não se verificou independentemente a exploração de cada finding.

## Abordagem proposta, usando contratos existentes

- Preservar a distribuição oficial dlt, simplejson, o runtime e todas as
  evidências de auditoria. Nenhuma remediação, repack ou novo runtime nesta proposta.
- Estender minimamente Security Exception Contract v1 para os IDs oficiais GO
  presentes na auditoria, além dos prefixos já admitidos; manter o mesmo fluxo
  de descoberta, hash imutável, issue, aprovação e PR administrativo.
- Introduzir um pedido IMAGE-SECURITY para a imagem literal acima, Casa/production
  e runtime v2, com os advisories reportados e validade até 20/12/2026 23:59:59 UTC.
  O manager vincula também o SHA do relatório e a lista completa dos 31 matches
  (artefacto, versão, advisory e localização); não aceitar uma lista resumida
  que permita omitir findings novos ou diferentes.
- Só uma decisão nativa aprovada para esse fingerprint permite avaliar o risco
  como exceção aceite. Não alterar contagens para zero ou declarar audit limpo.
  A exceção orjson continua obrigatória e independente.
- checked_runtime, resource gate e provisionadores reutilizam a mesma política,
  sem três implementações divergentes. Não transferir a exceção para control
  plane, outros projetos, ambientes, imagens ou versões.
- Aprovações, expiração, alteração de hash e rejeição continuam bloqueantes.
  Rede, secrets, single-writer, isolamento, dados, parsing e POST não são dispensados.

## Testes e critérios de aceitação

1. Caso exato aprovado e dentro da validade aceite; ausência/rejeição/expiração
   bloqueiam. Alterar imagem, lock, relatório, lista de matches, projeto ou
   ambiente bloqueia. Um finding novo ou desconhecido não fica implicitamente aceite.
2. A decisão não cobre control plane ou outro consumidor; a exceção orjson não
   concede a exceção de imagem e vice-versa. Nenhum privilégio autoatribuído pelo consumidor.
3. Contagens e finding IDs preservados em relatórios. Testes negativos para
   redução de lista, hash adulterado, outro runtime e controlos sem aprovação.
4. Executar suites/CI do manager, produzir pedido nativo e PRs revisíveis.
   Depois reexecutar preflight de produção e os restantes gates, sem ativar DAGs
   apenas por existir uma exceção aceite.

## Decisão requerida

Aprovar o adiamento destes 31 matches desta imagem, limitado ao âmbito e à
validade acima, e a abertura do issue de implementação no manager. Esta decisão
não aprova vulnerabilidades futuras, findings omitidos, novos serviços ou a
remoção de dados/legacy. A remediação permanece na milestone futura do proprietário.
A execução/rollback/credenciais e os testes reais de produção mantêm os seus gates.

## Inventário do relatório existente

| Artefacto | Versão | Advisory | Severidade reportada |
| --- | --- | --- | --- |
| github.com/andybalholm/brotli | v1.2.2 | GO-2026-6888 | Critical |
| jackson-databind | 2.18.8 | GHSA-q4xh-88c3-wmh7 | High |
| jackson-core | 2.18.8 | GHSA-p6pp-m3f8-5c89 | High |
| github.com/klauspost/compress | v1.19.2 | GHSA-fpmh-frq8-7rj8 | High |
| rsa | 0.9.10 | GHSA-c38w-74pg-36hr | Medium |
| rsa | 0.9.10 | GHSA-c38w-74pg-36hr | Medium |
| jackson-core | 2.18.8 | GHSA-7hhh-6rmp-j9qf | High |
| jackson-databind | 2.18.8 | GHSA-gx83-3vf8-gh7j | Medium |
| jackson-databind | 2.18.8 | GHSA-cxp5-3px4-pw24 | High |
| jackson-databind | 2.18.8 | GHSA-wv8q-qhhj-9h54 | High |
| golang.org/x/net | v0.60.0 | GO-2026-6860 | High |
| guava | 32.0.1-jre | GHSA-xxph-c9ww-hj94 | High |
| log4j-api | 2.25.4 | GHSA-qv9r-c865-cp47 | Medium |
| jackson-databind | 2.18.8 | GHSA-wjgm-6hv5-3cvf | Medium |
| stdlib | go1.26.9 | GO-2026-6809 | Medium |
| go.opentelemetry.io/otel/trace | v1.45.0 | GHSA-q7gw-24fr-5p69 | Medium |
| stdlib | go1.26.9 | GO-2026-6859 | Medium |
| golang.org/x/net | v0.60.0 | GO-2026-7051 | Unknown |
| golang.org/x/net | v0.60.0 | GO-2026-7052 | Unknown |
| golang.org/x/net | v0.62.0 | GO-2026-7051 | Unknown |
| stdlib | go1.26.9 | GO-2026-7051 | Unknown |
| stdlib | go1.26.9 | GO-2026-7052 | Unknown |
| jackson-databind | 2.18.8 | GHSA-5gvw-p9qm-jgwh | Medium |
| jackson-databind | 2.18.8 | GHSA-5jmj-h7xm-6q6v | Medium |
| stdlib | go1.26.9 | GO-2026-7037 | Unknown |
| stdlib | go1.26.9 | GO-2026-7039 | Unknown |
| stdlib | go1.26.9 | GO-2026-7049 | Unknown |
| jackson-databind | 2.18.8 | GHSA-vvgp-rfg2-7rr6 | Medium |
| github.com/docker/distribution | v2.8.3+incompatible | GHSA-685w-q87j-wqw3 | Medium |
| jackson-databind | 2.18.8 | GHSA-mhm7-754m-9p8w | Medium |
| github.com/pkg/sftp | v1.13.11 | GO-2026-7077 | Unknown |

Fonte: [auditoria existente no manager](https://github.com/PedroMglo/Airflow-Management/blob/6e804e486df90ee96d2778582a711677eeca34f8/docs/evidence/CASA-CANDIDATE-READINESS.json).

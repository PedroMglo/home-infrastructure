# Revisão da milestone e entregas externas — 14/12/2026

Observação em leitura: 30 issues abertos, zero fechados na milestone
`Migration — Airflow 3 + dlt + dbt`. Esta revisão não fecha issues, aprova
recursos, altera critérios ou autoriza deployment/remoção.

## Estado efetivo

- Casa: HEAD `794c82ce6e2687b80590085186bc2f6d3d9f8af5`; código funcional proposto
  `0f1420ab283a5e4e3d3ec611a4e6dd53e005b9aa`, CI aprovada, 126 testes normais,
  dez testes de corpos de task e três parsings com dbt real isolado.
- Manager: main e registo administrativo em
  `ea7498539dbc0debe477eb0f17a0432744e60c12`. O deployment continua com a
  referência sintética `23d4475`, runtime v1/conformance e duas Connections de teste.
- O PR #108 foi integrado. Substituiu #84 e autorizou o pedido de recurso #53;
  o merge não promoveu a migração de negócio nem entregou as credenciais.
- O validador nativo exportado desse SHA protegido passou **43 verificações de
  estrutura** no checkout atual. Com a autorização efetiva, a admissão tem
  **três FAIL**: Connections, runtime binding e hash do lock. A descoberta nativa
  encontra 16 contratos; só dois coincidem com recursos VERIFIED para o hash pedido.
- A VM foi ligada por autorização do proprietário; frontend HA HTTP 200 na porta
  existente e API sem autenticação 401. Isto não prova acesso às fontes pelo worker.

## Entregas externas que desbloqueiam a Casa

| Owner | Entrega concreta | Evidência necessária para aceitar |
| --- | --- | --- |
| Plataforma / segurança | Resolver o pedido runtime #56: imagem v2, lock e binding imutável; auditoria aplicável ao ambiente escolhido | Recibos nativos com imagem/lock/SHA/ambiente coerentes e gates aprovados. A exceção v1/conformance não habilita v2/produção |
| Plataforma | Reconciliar e provisionar os contratos já existentes, incluindo os aprovados; não pedir nova aprovação do mesmo hash sem mudança | Catálogo efetivo e leitura pelo worker VERIFIED para o hash atual; testes positivos e negativos, volumes e egress reais |
| Operação HA/Matter/Tapo + DBA | Interfaces restritas de leitura, catálogo de identidades/generações, exports SQL, logins/roles/grants e mTLS | Leitura atual da origem comprovada, endpoints físicos coerentes, escrita e acesso cruzado indevidos recusados |
| Titular OneDrive + plataforma | Credencial OAuth pessoal renovável dedicada à ingestão, referência no backend, volume e egress aprovados | Renovação e persistência reais sem invalidar o coletor cloud; nenhum token em Git/chat/log/XCom |
| DBA / owner dos dados | Baseline real e backup/restauro de casa_tapo, acounting e estado/identidades necessários | Reconciliação, restore isolado e RPO/RTO/retencão aceites; a recuperação sintética da plataforma não substitui esta prova |
| Owner, após testes | Aceitação de paridade, janela de cutover e lista exata de retirada/revogação | Primeiros ciclos, recovery/rollback e consumidores aceites; nova validação das dependências Git e dos fingerprints antes de remover |

As seis Connections de negócio ainda ausentes do índice observado são
`casa_inteligente_recorder_read`, `casa_inteligente_legacy_iot_read`,
`casa_inteligente_postgres_raw`, `casa_inteligente_postgres_dbt`,
`casa_inteligente_eredes_raw` e `casa_inteligente_eredes_dbt`.
Os pedidos também abrangem state/artifacts, capacidade/Pools e OAuth/Graph/Microsoft.
Recursos antigos com o mesmo ID mas hash diferente não são a concessão pedida.

O bloqueio orjson continua documentado no pedido #56; a correção oficial proposta
em dlt-hub/dlt#4763 permanece aberta na observação. A plataforma deve escolher
uma solução oficial compatível e auditada, com testes de estado/recuperação.
Não retirar dependências dos metadados, esconder findings ou ampliar a exceção
de conformidade para tratar um runtime de produção como aprovado.

O fecho de manager #21 é de engenharia/testes isolados no draft #103. Não
significa que HTTP/SSH/Tapo/Matter estejam habilitados na instalação. A entrega
deve nomear as capacidades efetivamente autorizadas. Não é necessário transformar
todo o roadmap v2, CLI, bootstrap ou harness de agentes em bloqueios da Casa;
o caminho crítico são runtime, isolamento, contratos, fontes e deployment seguros.

## Mensagem para a sessão responsável pelo manager

> Consumidor Casa Inteligente, branch airflow, código candidato 0f1420a e proposta
> nativa em airflow/docs/deployment-contract-v1.proposed.json. O schema v1 passa,
> mas a admissão efetiva falha em Connections, runtime e lock. O PR #108 já foi
> integrado; concluir reconciliação/provisionamento dos pedidos existentes e
> devolver os recibos nativos e interfaces entregues, sem publicar secrets.
> Resolver a auditoria/binding do runtime v2 #56 sem reutilizar a exceção v1.
> Definir o percurso autorizado de ensaio isolado e promoção para produção,
> com imagem/lock/bundle por SHA, backups, grants/mTLS e egress. Preservar a
> referência enquanto a migração não estiver admitida. Não basta mudar uma
> Variable para production ou copiar autorizações de conformance.

O projeto ainda tem trabalho próprio: compatibilizar o ensaio DEV com identidades
de datasets/recursos aprovadas, terminar wiring Matter/Tapo segundo a interface
entregue e executar shadow, reconciliação, recovery, desempenho, lineage/alertas,
cutover e retirada. Não declarar dependência exclusivamente de aprovações.

## Revisão issue a issue

| Issue | Parecer de fecho | O que falta / motivo |
| --- | --- | --- |
| #8 | Manter aberto | É o plano global; precisa da aceitação operacional e da retirada final |
| #9 | Parcial | Inventário de código/local existe; falta matriz completa dos dados/consumidores reais e baseline aceite |
| #10 | Corrigir âmbito e formalizar decisão | O corpo ainda rejeita o runner cloud; a exceção E-REDES já foi decidida. Formalizar ADR/owners/custos e separar teste de recuperação downstream |
| #11 | Bloqueado externamente, com preparação feita | Integração positiva do runtime/catálogo da migração, além da rejeição negativa já demonstrada |
| #12 | Candidato a fecho técnico | Os quatro critérios de estrutura estão suportados; 43 checks atuais PASS. Reconciliar a dependência textual de #11 para manter deployment/admissão em #11/#30. Fechar estrutura não fecha rollout |
| #13 | Parcial | Políticas e testes sintéticos existem; faltam credenciais/permissões reais, testes negativos, rotação e revogação scoped |
| #14 | Desenho muito avançado; manter aberto | Chaves/raw/dlt documentados e testados; DDL/grants e retenção precisam de aceitação efetiva |
| #15 | Manter aberto | Backup/restauro real, reconciliação e RPO/RTO aceites |
| #16 | Código candidato; manter aberto | Fonte Recorder atual sem autoridade VM ampla, cadência, cobertura e replay reais |
| #17 | Adaptador candidato; manter aberto | Interface Matter restrita, wiring e paridade de captura real |
| #18 | Mecanismo novo preparado; manter aberto | Reconciliação das janelas/efeitos pendentes do diário antigo antes de o retirar |
| #19 | Adaptador candidato; manter aberto | Identidades, credenciais e leituras Tapo reais; conservar limitações P410M |
| #20 | Cloud preservada; manter aberto | Backlog/recovery real da ingestão e transição de branches comprovados; preservar assistência e comportamento perante desafios |
| #21 | Leitor/contratos prontos; manter aberto | OAuth dedicado, renovação durável e acesso real sem ampliar scopes |
| #22 | Parser/arquivo testados; manter aberto | Reconciliar originais, linhas, revisões e proveniência reais; falha/quarentena e entrega completa |
| #23 | Modelos e fixtures avançados; manter aberto | Confirmar grão, vínculos e histórico no baseline real e ownership efetivo dbt |
| #24 | Modelos e fixtures avançados; manter aberto | Paridade real das janelas, precedência e cobertura, sem fabricar valores |
| #25 | 23 vistas comparadas em fixtures; manter aberto | Compatibilidade de todos os leitores/consultas reais e comparação full/incremental |
| #26 | Corrigir âmbito; manter aberto | Preservar apenas curado/contratos existentes, incluindo o comportamento temporal já implementado. Retirar exigências de nova modelação/validação energética ou potência mensal |
| #27 | Manter aberto | Desempenho/capacidade/SLO/retencão reais incluindo lineage e serviços partilhados |
| #28 | Inventário concreto feito; manter aberto | Restore dos dados, retenção/owners e lista final aceite; Git comum e locks impedem remoção direta |
| #29 | Bridge e artefactos testados; manter aberto | Grafo real conectado/persistente no Marquez, privacidade e falha do backend comprovadas para a Casa |
| #30 | CI/local parcialmente concluídos; manter aberto | Integração, falhas/qualidade/Assets, correlação e entrega de alertas reais |
| #31 | Fixtures de recovery feitas; manter aberto | Recuperação de negócio, rollback de código/dados/state e RPO/RTO aceites |
| #32 | Manter aberto | Backfill/shadow real, diferenças reconciliadas e aceite funcional/temporal/de segurança |
| #33 | Corrigir exceção cloud; manter aberto | Cutover e primeiros ciclos aceites; não desativar a recolha E-REDES cloud |
| #34 | Paragem feita; manter aberto | Retirar integrações executáveis/acessos apenas após cutover e autorização concreta |
| #35 | Masks/commit do host concluídos; manter aberto | Limpeza física aprovada, recibos por item e reconciliação; nada foi eliminado |
| #36 | Manter aberto | Certificação final, zero dependências executáveis em operação/deploy/DR, dados/serviços preservados |
| #37 | Consolidação pública feita; manter aberto | Paridade de dados/VM, cutover/retirada e sucessão final de main aprovados |

## Correções de planeamento recomendadas

- #10 e #33 devem refletir a exceção expressa do proprietário: Airflow orquestra
  os restantes processos; GitHub Actions mantém exclusivamente a recolha E-REDES
  existente. A recuperação da ingestão OneDrive pertence ao Airflow/dlt.
- #26 não pode voltar a exigir desenvolvimento funcional E-REDES. Preservar
  consumidores/curado existentes e originais; novos contratos/semântica são externos.
- #12 pode encerrar o âmbito estrutural sem afirmar deployment. Manter a aceitação
  operacional nos issues próprios e rever o encadeamento excessivo #9/#11 → #12.
- #37 deve distinguir o commit assinado da consolidação histórica dos incrementos
  posteriores sem assinatura pela dispensa expressa da tarefa. Não declarar o
  HEAD atual assinado nem alterar os gates externos de produção.
- Marcar subtarefas de código/testes com os seus SHAs e limites. Não fechar
  issues de migração inteira com base apenas em CI ou dados sintéticos e não
  duplicar dezenas de issues para separar cada teste.

Sequência recomendada: runtime/segurança → recursos e interfaces/baseline →
integração da Casa em ambiente isolado → paridade/DR/desempenho/lineage/alertas →
cutover e sucessão controlada → retirada/revogação autorizadas → certificação.

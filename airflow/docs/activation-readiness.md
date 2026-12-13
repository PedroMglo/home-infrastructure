# Ativação após revisão dos recursos — 13/12/2026

A autorização administrativa e o estado efetivo foram revistos após os merges.
O recibo sanitizado está em [activation-readiness-2026-12-13.json](activation-readiness-2026-12-13.json).
É uma observação datada, não uma fonte de autorização nem uma nova policy.

## Resultado observado

- 13 dos 14 PRs de autorização integrados; [#84, raw IoT](https://github.com/PedroMglo/Airflow-Management/pull/84)
  ainda aberto com checks aprovados. Não foi feito merge nesta sessão.
- Worker e manifesto central ainda usam o SHA `23d4475e4f26db40749e95ad3b33c1c18ed72326`,
  ambiente `conformance`, runtime v1 e só duas Connections de teste.
- Apenas **2 dos 16 contratos pedidos** coincidem com recursos efetivamente
  VERIFIED. Quatro IDs têm verificações antigas de hashes diferentes; dez não
  constam do catálogo ativo com a identidade pedida. Aprovar não provisiona nem
  seleciona automaticamente um novo bundle.
- O validador nativo aceita as 43 verificações de estrutura/contrato. Com o índice
  efetivo do worker, bloqueia a admissão em três pontos: Connections autorizadas,
  binding do runtime e hash aprovado do lock. Não foi contornado qualquer gate.
- Runtime v2 não consta do catálogo central de imagens auditadas. O perfil atual
  continua sem habilitação de produção. A matriz de providers publicada continua
  limitada a PostgreSQL; [manager #21](https://github.com/PedroMglo/Airflow-Management/issues/21)
  é uma dependência externa, sem substituir o contrato por tipos inventados.

## Segurança do runtime

A dependência `orjson` 3.13.0 continua obrigatória nos metadados de dlt 1.33.0.
A investigação não encontrou uma versão corrigida: ver [OSV](https://osv.dev/vulnerability/PYSEC-2026-4403)
e [divulgação](https://www.openwall.com/lists/oss-security/2026/12/11/1).
A configuração oficial [DLT_USE_JSON=simplejson](https://dlthub.com/docs/reference/performance)
é exigida agora pelos seis loaders da Casa antes de importar dlt ou aceder às fontes.
Se `orjson` já tiver sido importado, a execução falha. Não se alteram dependências,
metadados de packages, imagem, contratos ou exceções para esconder o finding.

Passaram seis novos testes, incluindo rejeição dos seis entry points antes de
qualquer I/O. Total: 116 testes de aplicação/dados/cloud. Um processo novo do
runtime real fez roundtrip de zero, false, Unicode e inteiro superior a 64 bits,
sem importar `orjson`. Isto prova a configuração da biblioteca, **não** elimina
a vulnerabilidade instalada nem permite produção. A exceção v1/conformance tem
scope e validade próprios; não se aplica automaticamente ao runtime v2.

## Entregas necessárias para continuar em ambiente real

1. Owner: integrar o PR #84 pendente. Os outros pedidos conservam o âmbito do hash
   aprovado; não são pedidos de novas permissões implícitas.
2. Plataforma: rever o candidato pelo Deployment Contract v1, selecionar o SHA
   imutável, associar runtime/lock e conjuntos de Connections, e resolver a auditoria
   da imagem e o âmbito de segurança antes de promover. Não trocar o projeto ativo
   nem usar o v1 como substituto silencioso do v2.
3. Plataforma/DBA/owners: entregar credenciais/roles/TLS e interfaces restritas,
   catálogo de identidades/generações, volume OAuth dedicado, egress real e prova
   de backup/restore. A configuração atual só tem as credenciais de teste registadas.
4. Executar reconciliação/provisionamento/deployment pelos workflows oficiais do
   manager. Aprovar um registo de recurso não atualiza os restantes catálogos
   administrativos nem concede acesso por si só. Não executar código da branch
   de trabalho concorrente do manager para contornar `main` protegida.
5. Após admissão efetiva: completar wiring conforme as interfaces entregues,
   executar shadow/backfill e paridade real, recuperação/desempenho/lineage/alertas,
   e só então decidir cutover e retirada física PIF.

Nenhuma destas observações é aprovação de produção. Não foram lidos dados reais,
alterados serviços/host, instalados packages globais ou reativada a PIF. O coletor
E-REDES mantém o GitHub Actions cloud existente; não depende do PC/Airflow.

A proposta de manifesto de deployment será fornecida no formato nativo de oito
campos após publicação do SHA do código. É uma proposta ao owner da plataforma,
sem aplicação, edição do manager ou novo issue fora dos contratos autorizados.

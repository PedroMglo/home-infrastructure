# Aceitação de risco para produção — contrato nativo preparado

O proprietário reiterou em 14/12/2026 que as vulnerabilidades conhecidas devem
ser aceites para continuar a migração e tratadas numa milestone separada que
irá criar. Não se pede nova decisão sobre o mesmo risco nem se cria essa
milestone daqui. Mantêm-se o runtime oficial v2 e simplejson, sem repack dlt.

O ficheiro [casa_orjson_production_v2.yml](casa_orjson_production_v2.yml) utiliza
exatamente o Security Exception Contract v1. A validação oficial do manager
`eafe97b` passou, incluindo schema fechado, âmbito, DAG IDs e expiração.
[Recibo e bindings](validation.json): hash canónico
`a54a88b6c48f84873da0c59eded8d67c51eeea719a76821ab74f26340bd2fab9`,
imagem `sha256:e873bf1173b10742ac88dce714282566af49cc740daaad1b3e280661e7447965`,
lock `c5c4b68adad785a33ef8dba06bdae081bea00c0666f87a4dc7498bbb74bfdb4c`.

## Publicação e execução pertencem ao manager

Esta pasta contém uma proposta para a autoridade administrativa; não é uma
exceção autoatribuída pelo consumidor. A origem nativa requerida é
`policies/security-exceptions/casa_orjson_production_v2.yml` no manager. Depois
da publicação na main protegida e inscrição Casa/production, o reconciliador
descobre o pedido, produz o issue/PR nativos e vincula a decisão ao hash. Não
criar manualmente um issue com um marcador de autorização fabricado.

A validade preparada conserva a janela limitada existente, até
20/12/2026 às 23:59:59 UTC; não transforma a instrução numa waiver perpétua.
Qualquer prazo posterior requer a decisão administrativa correspondente.

O schema já aceita `environment: production`, mas a implementação observada de
`runtime_policy.checked_runtime` só cobre findings com exceções conformance e a
imagem continua `production_allowed: false`. A aceitação do proprietário precisa
de ser refletida pelo owner do manager nessa aplicação do contrato e no perfil
de produção. Não alterar estes estados/policies a partir da Casa. Acompanhar
nos issues existentes manager #163 e #20; não se abriu um issue genérico novo.

O manager deve testar a exceção exata aceite e rejeitar runtime/lock/ambiente
errados, expiração, falta de aprovação, findings não cobertos e ausência de
inscrição. Manter auditorias originais e os matches conhecidos da imagem visíveis,
sem substituir o relatório por zero findings ou ignorar pacotes no scanner.

Rede, credenciais, isolamento, dados, testes, lineage, paridade, rollback e
aprovação de deployment permanecem gates independentes. A publicação desta
proposta não ativa produção nem executa DAGs.

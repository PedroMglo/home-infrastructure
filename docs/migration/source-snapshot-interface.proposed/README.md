# Origem DEV — proposta de interface e exportação isolada

Preparada para a qualificação de Telemetry e a promoção posterior PRD. O owner
Casa deve autorizar o modo e âmbito de captura antes de qualquer exportação,
snapshot, cópia, grant ou ligação real. Esta especificação não é um pedido de
recursos aceito pelo PostgreSQL Manager. A autoridade usa os contratos nativos
aplicáveis, fingerprints/recibos e PKI depois da decisão sobre a origem.

## Três interfaces necessárias

| Reader proposto | Vista | Colunas |
|---|---|---|
| home_telemetry_legacy_iot_read (#422) | iot_raw.migration_legacy_iot | collection, record_kind, record_key, payload_text |
| home_telemetry_recorder_read (#425) | iot_raw.recorder_states | state_id, entity_id, observed_at, payload |
| mesmo reader Recorder | iot_raw.recorder_statistics | kind, id, statistic_id, event_at, payload |

Tipos PostgreSQL, 23 collections históricas, subset de 15 para catálogo, campos
JSON consumidos e campos opacos estão enumerados em interface.json, extraídos
da source07358c0 e dos modelos tipados. O reader de catálogo/histórico precisa
no máximo dessas 23 coleções; o DAG de catálogo lê apenas as 15 já delimitadas.
Os seletores reais de entidades e estatísticas permanecem por autorizar e provar.
Não inventar identidades de dispositivos ou snapshots existentes.

A referência do export histórico v2 está em
airflow/scripts/sql/002_legacy_iot_export.proposed.sql no baseline Casa.
Usou-se apenas a definição da vista para o ensaio sintético, sem os roles/grants
históricos. Esse ficheiro é uma proposta, nunca prova da definição live. Não
aplicar os SQL antigos/roles Casa ao ambiente para satisfazer nomes.

## Versão, hash e minimização

A compatibilidade v2 exige `recorder_runs.created` explícito, preservando o valor
existente ou o fallback null documentado se a coluna física não existe.
contract.sha256 é SHA-256 do JSON de interface canónico (chaves ordenadas,
ASCII, sem espaços), sem o campo do próprio digest. Os hashes da definição
proposta e do ficheiro SQL também constam da especificação. São hashes de código/
contrato, não hashes de um dataset real; não foi gerado manifesto de dados real.

Exportar só as colunas/coleções aprovadas e preservar IDs, tipos, JSON textual,
precisão, revisões e histórico retido. Censos distinguem vazio de extração parcial.
O consumidor valida limites de payload de 2MiB e chave de2KiB por linha; catálogo
admite até100000 linhas e32MiB segundo a contagem nativa. Não dividir uma captura
inconsistente para contornar os limites ou aceitar falso sucesso.

Os campos JSON opacos (payload, record, original_payload, provenance, details,
source_clock, value) e texto de erro/detalhe podem conter informação privada.
Precisam da revisão do owner antes de copiar para DEV. Não emitir payloads em
logs/lineage, publicar raw ou expor campos extra no produto final. Redação que
altere evidência/paridade precisa de contrato/geração revistos; não a aplicar
silenciosamente. O original continua preservado na sua origem autorizada.

## Caminho preferido e binding ainda por decidir

Preferir exportação só das três interfaces para uma fonte DEV isolada e autorizada,
com captura consistente, em vez de copiar toda a base e campos alheios ao âmbito.
Usar sessão UTC/UTF8, transação de leitura consistente e manifesto privado de
contagens, intervalos, PKs, checksums, DDL, versão, origem e geração. Fechar por
reconciliação; dataset vazio é aceite apenas com censo explícito.

Não existe decisão sobre endpoint, base, instância ou armazenamento do snapshot.
Os valores atuais dos contratos apontam logicamente a casa_tapo/postgres, mas
não demonstram qual servidor é autorizado em DEV. Não criar uma base no Mesh DEV
apenas para satisfazer o nome, nem atribuir o legado ao ambiente DEV por rótulo.
Se endpoint/base/escopo mudar, gerar o novo pedido com os hashes e decisão corretos;
alterar também a validação de código se o seu contrato de base exigir isso.

Leitura direta do legado exige decisão expressa do owner e prova de isolamento e
menor privilégio; a autorização deste documento não é implícita. PostgreSQL Manager
valida a instância/fingerprint/catálogo, CONNECT/USAGE/SELECT mínimo por vista e
coluna e emite recibos/mTLS. Airflow valida depois a Connection/provider real.
Não copiar checkpoints DEV para PRD; qualificar ambas as instâncias separadamente.

## Teste sintético executado

PostgreSQL18.4 imutável, container local isolado, network none, sem portas, limites
de1CPU/512MiB e dados exclusivamente inventados. Nenhuma query, DDL ou grant em
servidor real. A fixture executou a definição proposta da vista histórica sobre
23 relações sintéticas tipadas, com uma coluna privada extra em cada origem, e
vistas Recorder mínimas com entidades permitida/excluída fictícias.

- 46 linhas históricas (23 censos+23 registos) e30 de catálogo passaram a admissão
  nativa. Campos externos desconhecidos foram excluídos; não prova sanitização
  dos JSON opacos ou aprovação dos seletores reais.
- Oito operações de leitura cruzada/base ou CREATE schema/temporário foram
  rejeitadas pelos privilégios. As duas roles não tinham escrita nas vistas.
- Numeric de alta precisão e bigint acima de2^53 preservados. Testados created
  presente e fallback null por ausência da coluna física.
- Catálogo parcial, collection alheia e created silenciosamente omitido foram
  rejeitados pelos admission helpers existentes. Não é teste de pipeline live.

O primeiro arranque da fixture encontrou a fase transitória do initdb; o teste
foi corrigido para aguardar a prontidão TCP interna, repetido e passou. Ambos os
containers próprios foram removidos; os artefactos falhados/sucesso e o helper
ficam T2 privados em home-telemetry/.private/source-interface-2026-12-17, revisão
após14dias sem eliminação automática. validation.json tem resultados e hashes.
TLS, autenticação do provider, source live, aprovações, cópia de snapshot e
privilégios reais não foram testados. Permanecem gates operacionais.

Referências oficiais da semântica usada na fixture:
https://www.postgresql.org/docs/18/sql-createview.html e
https://www.postgresql.org/docs/18/ddl-priv.html . Os privilégios do owner da vista
e os do reader são distintos; readonly de sessão complementa ACL, não a substitui.


## Portabilidade confirmada, sem alteração da source

A sessão do manager confirmou que o provider schema nativo admite host/port/schema
null com secret_ref; public_connection preenche apenas campos null do
credential_refs aprovado, do ambiente atual e com project_id/conn_id iguais.
O gate PostgreSQL valida depois os campos resolvidos, fingerprint, ambiente e
recibo. Egress e TLS verify-full continuam obrigatórios; um null não concede acesso.

É possível preparar bindings de endpoints por ambiente sem os expor no Git.
Alterar as Connections #422/#425 fixas muda os hashes e exige novas decisões.
A source073 continua inalterada enquanto os seis pedidos destino são descobertos.
Se a base escolhida para o snapshot diferir de casa_tapo, rever também a guarda
atual do código; não presumir que a mudança de metadados basta.

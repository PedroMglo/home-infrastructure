# Originais E-REDES → PIF

Preparação do consumidor `casa-inteligente`, no projeto da casa. O coletor cloud
entrega originais no **OneDrive → Apps → Eredes**, sem precisar do computador.
Esta pipeline usa o driver OneDrive e o destino de originais da PIF; o processor
da casa só aplica a política de admissão dos contratos observados. Não replica
parsers, conectores, registry ou normalização do framework.

**Estado em 12/12/2026: consumidor em revisão, sem ingestão energética.**
O responsável PIF confirmou a promoção operacional de core0.15.2/SDK0.3.11,
incluindo isolamento do secret Microsoft com renovação atómica. Confirmou também
a aplicação autorizada do DDL/grants e testes positivos/negativos com identidade
PostgreSQL dedicada e mTLS verify-full. As duas tabelas raw existentes foram
preservadas. O onboarding E-REDES continua suspenso até fechar os contratos
daily e aprovar os artefactos do consumidor. Promoção da plataforma e preparação
de credenciais não provam conexões ou perfis E-REDES ativos.

## Artefactos

- `pipelines/originals.v1.json`: `energy.eredes.originals`, revisão1, processor
  pinned `casa.eredes.original_contract@0.2.0`, dois destinos append por record_type.
- `processors/original_contract/`: wheel sem dependências nem capabilities,
  manifest com SHA real, fixture sintética e contrato de admissão.
- `connections/onedrive.template.json`: ligação **inativa**, placeholders de
  drive/AppRoot/host. Schemas explícitos landing1/2, contrato legacy XLSX sujeito
  a aprovação, `objects`/`runs` auxiliares. A lista pública de aliases está vazia.
- `connections/postgres.proposed.json`: ligação **inativa** por referência
  `env:PIF_EREDES_PG_DSN`; nenhum DSN incorporado.
- `sql/002_originals.proposed.sql` e `sql/grants.proposed.sql`: propostas para o
  DBA, nunca executadas pelo coletor ou pelo processor.
- `evidence/acceptance.json`: testes e gates, sem originais, IDs privados ou tokens.

A versão 0.2.0 admite sete contratos comprovados: os cinco já conhecidos de
diagramas/metadados e dois de leituras (JSON EDM e Excel). **Potência mensal e
landing3 ficam excluídos**, pois os ensaios não capturaram um original dessa
família. Um original desconhecido faz falhar a descoberta/admissão; não se
filtram ficheiros únicos para fazer passar o snapshot. O coletor pode continuar
a detetar novos formatos, mas estes exigem revisão e nova versão antes de entrar.

O catálogo existente foi revalidado antes da aplicação pelo responsável DBA.
As seis tabelas raw e os grants foram confirmados com SELECT/INSERT permitidos
e UPDATE/DELETE/CREATE/acesso ao schema curado negados. A identidade usa certificado
clientAuth próprio; não reutiliza identidades Recorder/Tapo. O coletor não aplica
SQL. O registo histórico de preparação em `evidence/acceptance.json` antecede
esta aplicação e deve ser lido com esta atualização.

## Bindings e grants propostos

| Dataset | Ficheiros | Linhas | Recibos |
|---|---|---|---|
| energy.eredes.xlsx | eredes_raw.import_files | eredes_raw.import_rows | eredes_raw.originals_xlsx_receipts (novo) |
| energy.eredes.json | eredes_raw.json_originals (novo) | eredes_raw.json_originals_rows (novo) | eredes_raw.originals_json_receipts (novo) |

Colunas de ficheiro: `file_id bigint identity`, `file_name text`, `file_type text`,
`file_content bytea`, `sha256 text generated stored unique`, `captured_at
timestamptz`, `metadata jsonb`; `ingested_at` tem default. Linhas posicionais:
`file_id bigint`, `sheet_name text`, `row_number integer`, `raw_values jsonb`
com CHECK de array e PK nos três primeiros campos. O binding declara
**raw_values_format=jsonb**, preservando o tipo existente. O parser JSON atual
não produz linhas; o binding genérico continua a exigir a tabela correspondente.

`import_files.file_type` mantém readings/load_profile/monthly_power. Metadados
JSON têm destino próprio, sem converter o tipo para passar esse CHECK. Os novos
recibos têm namespace/delivery_id text, generation bigint e payload_sha256 text,
com PK(namespace,delivery_id). Não há alterações ao schema curado `eredes`.

Os grants são CONNECT apenas em acounting, USAGE em eredes_raw, SELECT nas seis
tabelas exatas, INSERT nas colunas escritas pelo contrato e USAGE nas duas
sequences de identidade. Sem CREATE, UPDATE, DELETE, grants PUBLIC ou acesso
Tapo. A role LOGIN e o DSN são fornecidos pelo owner, fora do Git. Validar também
memberships e privilégios herdados; a proposta não revoga permissões de terceiros.

## Handoff privado e renovação OAuth

`prepare_private_handoff.py` é um bootstrap administrativo de credenciais já
consentidas. Usa exclusivamente o config AppFolder dedicado indicado pelo
operador; não descobre configurações globais, não lê ficheiros energéticos,
não chama a PIF, não aplica SQL e não ativa a connection.

O operador fornece `--config`, `--client-id`, `--legacy-alias` (path relativo a
manifests) e `--output` novo, diretamente sob `.private/`. O script verifica o
alias e o manifesto canónico determinístico com o mesmo SHA/remote_path/contrato;
verifica o AppRoot pelo Graph; consulta apenas o redirect de um original para
propor **um hostname exato**, sem seguir nem guardar a URL assinada. O owner
revê esse host antes de aprovar a ligação. Nenhum wildcard de download é instalado.

Resultado: diretórios 0700 e ficheiros 0600 em `.private/`, ignorados por Git:

- `onedrive.proposed.json`: drive/root/host reais, **active=false**;
- `alias-proof.json`: prova da equivalência e gates ainda pendentes;
- `secrets/energy.eredes.onedrive.v1`: apenas client_id/refresh_token/scope.

Alias previsto: `file:energy.eredes.onedrive.v1`. O owner importa-o pelo mecanismo
de secrets da PIF e vincula ao projeto/hash aprovado. **A PIF é a única writer do
ficheiro OAuth operacional**, usando o seu lock e rotação atómica. O coletor
cloud mantém outro config OAuth cifrado; nunca sobrescreve o ficheiro PIF.
Este bootstrap recusa reutilizar o diretório de saída: depois da primeira
rotação, não restaurar a credencial inicial por cima da credencial operacional.

É o mesmo consentimento pessoal restrito a Files.ReadWrite.AppFolder e
offline_access, sem client secret; não se pede Files.Read.All. O driver PIF faz
GET, embora a permissão Microsoft da pasta inclua escrita. Revogação ou alteração
do consentimento pode exigir autenticação pessoal de novo. A Microsoft devolve
um novo refresh token em cada renovação e não revoga automaticamente o anterior
por essa utilização ([documentação oficial](https://learn.microsoft.com/en-us/entra/identity-platform/refresh-tokens)).

## Aceitação operacional pendente

1. Owner entrega recibo/hash/endpoint e perfis
   scoped `casa-inteligente.author`/`casa-inteligente.originals_runner`, sem
   herdar conexões de outros consumidores.
2. Owner revê AppRoot/host, schemas legacy e aliases exatos; provisiona as refs
   `ref:energy.eredes.onedrive.v1` e `ref:energy.eredes.postgres.v1` e seus secrets.
3. Consumidor recebe a referência scoped do perfil PostgreSQL já provisionado
   pelo DBA. Não repetir o DDL/grants nem executar SQL durante uma recolha.
4. Com a identidade entregue: inventory e plan autenticados, publicação e
   aprovação do processor, run real, recibos em ambos os destinos, replay sem
   novas linhas, revisão binária preservando a anterior e negativas de âmbito.
5. Validação energética privada na PIF: unidades, qualidade, semântica temporal,
   DST e confronto Excel/JSON antes de produzir factos/consumos.

Os journals eredes.collection/1 são controlo de transporte e não são originais
nem prova de cobertura. Originais iguais têm dedup binária na PIF; a revisão
com bytes diferentes mantém outro SHA. Dedup lógica e prioridade real/estimado
continuam pendentes da normalização. Não se afirma que o replay recuperou já
uma correção energética real. A falta de 26/10–02/11 não representa zero consumo.

## Execução periódica após onboarding

O coletor e o OneDrive funcionam na cloud. A PIF/PostgreSQL desta instalação
precisam do seu anfitrião disponível para ingerir; se estiver desligado, os
originais continuam arquivados no OneDrive. O mecanismo PIF existente é
`trigger tick`, com journal durável e chave idempotente. Não há timer E-REDES
instalado neste estado de preparação. Exemplo para o operador, depois de receber
URL, token scoped e referência da pipeline aprovada:

```sh
PIF_URL="$EREDES_PIF_URL" PIF_TOKEN_FILE="$EREDES_RUNNER_TOKEN_FILE" \
  pif trigger tick --project casa-inteligente \
  --pipeline "$EREDES_PIPELINE_REF" --state "$EREDES_TRIGGER_STATE" \
  --interval-seconds 86400 --deferred-policy pause
```

O token fica num ficheiro privado relido em cada tick, nunca no runner GitHub.
Uma execução ativa não gera outra; um POST incerto conserva a chave. Falha ou
entrega parcial pausa o trigger para revisão e retoma oficial. Depois de o
anfitrião voltar, um tick ingere o snapshot atual, sem acumular um job por dia
perdido. Os recibos deduplicam os originais. A instalação de um timer exige o
procedimento owner/sysworkspace; não usar cron concorrente, expor a API ou
PostgreSQL à internet, nem instalar um extrator local substituto.

A fonte atual faz snapshot bounded: limites explícitos na pipeline (512
ficheiros, 128MiB de downloads, 200000 linhas, 900s). Inclui manifestos/auxiliares
na descoberta. Rever crescimento antes de os exceder; não truncar silenciosamente
o histórico nem aumentar limites globais. Sem SQL genérico, acesso PG pela internet
ou novos recursos cloud pagos.

## Builds, manutenção e armazenamento

Os testes normais da casa incluem a política pura:
`python3 -m unittest discover -s energy/eredes/tests -q` e `ruff check energy/eredes`.
Para o sandbox oficial, usar o CLI PIF já aprovado, remover variáveis PIF herdadas,
definir PIF_HOME temporário e PIF_MODE=development e executar
`pif processor test processors/original_contract`. O teste cria apenas uma
instância local descartável com fixture sintética; não usar o control de produção.

Build através de `pif.registry.build_project`, com SOURCE_DATE_EPOCH=1797033600,
setuptools84.2.1 e o SDK do worker ==0.3.11. Não instalar globalmente dependências
ou criar outro deployment PIF. Wheel/dist são artefactos internos T1 deste
consumidor, retidos para aprovação/publicação e rollback; temporários do teste
são T2 descartáveis. Owner: casa-inteligente; dependência: toolchain de authoring
PIF já aprovado, sem o alterar. Rever retenção após a publicação; nenhuma limpeza
de dados privados ou worktrees foi autorizada por este procedimento.

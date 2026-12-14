# Reconciliação dos manifestos E-REDES existentes

## Resultado de 14/12/2026

A verificação em leitura do mês de captura `2026/12` reconciliou **25 versões de
manifesto e 24 originais distintos**, nos sete contratos já inventariados.
Foram verificados tamanho, SHA-256, container JSON/XLSX, metadados, mês UTC e
caminho físico de cada manifesto. Ver
[recibo da origem real](eredes-source-reconciliation-2026-12-14.json).
É uma análise pontual de paridade, sem execução de DAG ou carga de dados reais.

A entrada com sufixo `-november.json` é o primeiro Excel de novembro registado
na [investigação histórica](../../energy/eredes/docs/investigation.md). O seu
prefixo é o hash do **binário**, enquanto os manifestos canónicos usam o hash
dos metadados limpos. A comparação real confirmou o mesmo binário e os mesmos
campos comuns na publicação canónica; o histórico acrescenta apenas
`transport: official_browser_export`.

## Admissão e preservação

- Nomes canónicos conservam a prova pelo hash dos metadados do publisher.
- O nome histórico exige hash do binário, contrato observado unparsed-v1,
  transporte `official_browser_export`, landing/1 e a janela de novembro de
  2026 já documentada. Não é uma autorização genérica para sufixos arbitrários.
- O campo histórico de transporte só é permitido nesse contrato observado.
  Nenhum metadado é eliminado, corrigido ou relabelado.
- O caminho de captura usa o mês **UTC**, como o publisher existente, incluindo
  datas com offset na passagem de mês.
- A origem entrega `(manifesto, bytes, source_manifest_path)` à fonte dlt;
  fixtures/importações sem OneDrive conservam o formato de dois elementos e
  caminho nulo. O leitor prova os metadados/caminho antes de descarregar bytes.
- `captures.source_manifest_path` guarda a proveniência observada e é exposta
  por staging/intermediate dbt. `manifest_id` continua a ser o hash dos metadados
  completos; uma revisão de envelope permanece distinguível. Os bytes em
  `originals` continuam deduplicados pelo seu SHA-256.
- Dois caminhos com metadados rigorosamente idênticos causam conflito explícito
  antes da carga, evitando perder um caminho numa operação insert-only. Não
  se resolve a ambiguidade escolhendo silenciosamente uma cópia.

Os 25 registos são versões de proveniência, não 25 originais diferentes ou
eventos de consumo. O inventário não atribui semântica energética nem cobertura.
O coletor e o arquivo OneDrive não foram modificados. Não se adicionam contratos
de potência, landing3, novos endpoints ou modelos de consumo.

## Validação executada

- **136 testes normais**; incluem casos positivos/negativos do formato histórico,
  hash, janela, transporte, metadata inalterada, UTC e rejeição antes do download.
- **43 verificações de estrutura** pelo validador nativo do manager.
- Integração no runtime fixo existente, sem rede e com PostgreSQL sintético em
  tmpfs: full load, replay, revisão binária, nova captura, recuperação pelo destino,
  precisão/posições XLSX, caminhos e conflito de alias. Resultado: três binários
  e seis versões de manifesto, sem duplicação após replay/recuperação.
- dbt contra essa fixture: **5 modelos e 20 testes PASS**, com artefactos nativos
  manifest/run_results preservados no estado privado do projeto.
- Leitor lexical existente contra os **9 XLSX reais distintos**: **13.527 linhas**
  lidas como strings/null, sem interpretação energética ou avaliação de fórmulas.
  Ver [recibo XLSX](eredes-xlsx-source-validation-2026-12-14.json).

Ver [recibo de integração](eredes-manifest-integration-2026-12-14.json).
As fixtures usam bytes sintéticos; os dados reais foram apenas lidos/validados.
Não foi testado restauro de dados reais, executado DAG ou publicado Asset.

## Download nativo em lote

O percurso normal usa `rclone copy` com origem fixa `eredes_app:` e destino
exclusivamente num diretório temporário local privado. São dois lotes: metadados
dos caminhos explicitamente pedidos e binários deduplicados. Não há escrita
remota, sync, daemon, cache persistente ou checkpoint adicional.

`--files-from`, `--no-traverse`, `--immutable`, dois transfers e limite total
HARD são mecanismos nativos. Nesta versão, `--files-from` é incompatível com
`--max-size`: o leitor verifica tamanho individual e presença de **cada** ficheiro
antes da admissão, além do limite nativo total. Um retorno zero do rclone com
ficheiro omitido continua a ser falha. Os limites de 512 capturas, 16 MiB por
original e 128 MiB por lote permanecem; os retries continuam no Airflow.

A amostra real terminou em **23,983 segundos**, com paridade exata das 25 versões
de manifesto e 24 binários anteriormente verificados individualmente. É uma
medição de extração, não uma garantia de SLO ou duração end-to-end. Ver
[recibo do lote](eredes-onedrive-batch-validation-2026-12-14.json).
Os testes normais passaram agora a **143**, incluindo falhas de transferência,
ficheiros ausentes/oversized, orçamento e caminhos não admitidos.

O [inventário de meses](eredes-capture-months-2026-12-14.json) encontrou apenas
`2026/12` nos diretórios de captura atuais. Os dois diretórios de controlo do
coletor foram preservados; não são usados como checkpoints da ingestão dlt.

## Estado dos recursos e transição

O proprietário autorizou a integração do PR nativo
[#112](https://github.com/PedroMglo/Airflow-Management/pull/112), concluída em
`330b73bb77673a1f86106678ac06184c72d80926`. O pedido OAuth
[#111](https://github.com/PedroMglo/Airflow-Management/issues/111) continua no
lifecycle nativo até provisionamento/verificação. Esta correção mantém intactos
os **16 hashes de contratos de recursos anteriores**, o lock e a imagem do runtime.

A descoberta do destino real de download acrescenta um pedido nativo access
separado: `casa_inteligente_onedrive_download`, apenas
`my.microsoftpersonalcontent.com:443`. Três amostras de metadados Graph apontaram
para esse host; não se guardaram tokens ou URLs assinadas. Ver
[recibo de egress](eredes-onedrive-egress-2026-12-14.json) e o contrato em
`airflow/contracts/access/`. A [API oficial Microsoft](https://learn.microsoft.com/en-us/graph/api/driveitem-get-content?view=graph-rest-1.0)
documenta o redirecionamento para downloads pré-autenticados. O pedido não
autoriza wildcard nem resolve automaticamente outros redirects. Este recurso
adicional passa pelo mesmo lifecycle nativo e não reabre aprovações dos outros 16.

O fluxo é exclusivamente pelos issues/PRs/contratos oficiais existentes. Não
existe uma etapa adicional de encaminhar documentos ou aprovar os mesmos hashes.
A admissão/deployment e o acesso efetivo no worker permanecem gates separados:
as provas locais de fonte e de fixture não os substituem. O perfil OAuth continua
privado no projeto, sem entrega unilateral à configuração da plataforma.

Rollback de código não deve remover a coluna nullable nem reescrever metadados,
originais ou estado dlt. A referência sintética, os serviços operacionais e as
branches main/dev permanecem preservados; esta alteração pertence à branch airflow.

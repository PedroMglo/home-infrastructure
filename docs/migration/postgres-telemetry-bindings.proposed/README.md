> Proposta histórica de cinco pedidos: o compilador new-only revelou a falta de
> owner explícito. Usar a correção em ../postgres-telemetry-bindings-owner.proposed/
> após a revisão coordenada da autoridade; não aprovar os hashes antigos por pressuposição.

# Proposta Telemetry — bindings PostgreSQL DEV

Preparada em 17/12/2026 a pedido da sessão responsável pelo mTLS DEV. É uma
proposta para revisão; os pedidos não foram submetidos ao fluxo PostgreSQL nem
integrados em air-dev.
Não contém instâncias/endpoints privados, recibos fictícios, secrets, certificados
ou SQL executável. Seleção Airflow preservada: a65469b.

## Identidades e âmbito

- Consumidor/Airflow: PedroMglo-Labs/home-telemetry, project_id home-telemetry.
- PostgreSQL request project: hometelemetry, conforme a gramática oficial.
- Projeto de catálogo proposto pela sessão do manager: home-telemetry-dev.
- Instância física: obter exclusivamente do catálogo Mesh DEV aprovado.
- Base canónica: home_telemetry; roles exatas dos pedidos Airflow #423 e #424.
- As leituras #422/#425 de casa_tapo ficam excluídas: exigem binding de origem ou
  snapshot DEV autorizado e âmbito read-only comprovado. Não criar casa_tapo no
  Mesh DEV para satisfazer nomes, nem inferir acesso legado ou PRD.

O mecanismo oficial catalog_scope permite os nomes físicos canónicos sem os
prefixos legados project__. A autoridade deve registar e aprovar esse âmbito;
a cópia em proposal.json não o concede. A gramática antiga de project e o
project_id Airflow são identidades distintas, ligadas pela política administrativa.

## Cinco documentos nativos propostos

Em requests/hometelemetry/ há uma Database, duas Roles LOGIN e dois Access
CONNECT. Cada depends_on contém os hashes canónicos reais dos documentos desta
proposta, calculados pelo digest() oficial. O plano nativo tem o grafo completo
para estes dois CONNECT. Não são hashes de aprovações já existentes.

Os limites de 20 ligações na base e quatro por role são valores propostos para
revisão de recursos; não foram aplicados ou qualificados sob carga. Não usar os
workloads para elevar privilégios. A role administrativa/executor mantém o owner
da base; as roles de workload não pedem SUPERUSER, CREATEDB ou CREATEROLE.

Antes de submeter, a autoridade deve conferir existência e ownership. Se recursos
já existirem, usar o fluxo de adoção/aprovação aplicável, preservando dados e
histórico. Não executar CREATE por pressuposição nem recriar a base. Uma mudança
aos documentos/limites altera os hashes e deve ser reconciliada no fluxo nativo.

Os caminhos aqui são candidatos a requests/hometelemetry/<id>.json no consumidor.
Ficam deliberadamente fora dessa localização efetiva até revisão da autoridade,
janela coordenada e publicação por PR. Não houve merge em air-dev ou dispatch.

## O que falta para um binding e para executar os dados

proposal.json liga cada Connection a role, base e hash do Access CONNECT. Não
é um binding.schema.json efetivo: faltam a instância, o recibo assinado e o scope
físico comprovados pela autoridade. Campos em falta estão null nos metadados de
proposta; não são contratos nativos com placeholders. Não foram gerados hashes
de recibos, system identifiers, CA, CSR ou certificados fictícios.

Após a decisão e operação nativas, emitir/verificar o recibo CONNECT contra
ambiente dev e identidade física, preencher binding v1 com as evidências reais e
emitir mTLS pelo contrato security-operation. A autoridade gere CA/ledger/CSR,
lease e distribuição privada; Airflow valida depois cada Connection efetiva.
Rever a validade curta dos recibos no momento da verificação, sem reutilizar
provas expiradas ou considerar a emissão como prova de conectividade.

O lote mínimo CONNECT não torna as pipelines funcionais. Continuam separados:

- Raw/dlt: escrita/DDL apenas em raw e nos schemas internos necessários à versão
  instalada. Confirmar o schema de staging usado por merge e insert-from-staging
  no dlt 1.33.0 antes de o autorizar; não conceder CREATE geral na base por defeito.
- dbt: leitura raw, incluindo _dlt_loads para excluir cargas incompletas; gestão
  de staging/intermediate e das duas publicações dp_* autorizadas. Rever objetos
  atuais e futuros pelo mecanismo nativo de grants/default privileges, sem
  blanket grants fora do domínio. Qualificar TEMPORARY se o adapter o necessitar.
- Isolamento negativo, carga inicial/incremental, recuperação, publicação estável,
  paridade, Assets/lineage, alertas, desempenho e rollback.
- Origem legada, restantes consumidores e PRD têm bindings/decisões separados.

## Validação offline executada

Usou schemas e contracts.py oficiais fixados na revisão
bbb371ad2c97bfd1b275e25f65d3af719e5d5a54 do PostgreSQL Manager, em cache público
isolado .state/pg-contract-proposal-bbb371ad do projeto. O módulo carregado foi
confirmado dentro desse cache; não foi alterado o checkout da outra sessão.

Cinco documentos passaram JSON Schema, regras semânticas com o catalog_scope
proposto e plan() nativo. Cinco negativos foram corretamente rejeitados: project
com hífen, base legada fora do scope, role alheia, nomes canónicos sem catalog_scope
e dependências físicas em falta. validation.json inclui ordem, hashes e limites
da evidência. Não validou autoridade real, aprovações, recibos, DDL, acesso TCP,
certificados ou execução de DAGs. Nenhuma query de dados foi executada.

Context7 não tinha documentação indexada específica de dlt 1.33.0; a consulta
atual sobre staging não basta para aprovar schemas/privilégios dessa versão. Esta
proposta deixa essa qualificação explícita e não altera configuração dlt.

Cache T2 interno: owner Casa, revisão após 14 dias, sem eliminação automática.
Proposta em Git preservada para revisão/rollback. Alterações do host: nenhuma.


## Publicação para revisão, sem ativação

Após o parecer técnico da sessão do manager, foi aberto o PR consumidor #6 em
rascunho, head 58a19d8, baseado em air-dev/9aa5baf. O proprietário tinha integrado
o PR #2 de interfaces/energy feed; esse trabalho é preservado e não é revalidado
por esta alteração. O diff do #6 contém apenas os cinco JSON, com os mesmos hashes
canónicos da proposta. Source CI 49937935023 PASS; validação oficial offline PASS.

Não foi feito merge, avanço de air-dev, submissão PostgreSQL ou dispatch de
admissão/descoberta. A candidata selecionada pelo Airflow-Management permanece
a65469b até ao seu fluxo próprio. O registo privado #4 da autoridade, a PKI e as
aprovações/entregas mantêm revisão e gates separados. A sessão do manager coordena
os runners; esta sessão não altera labels, tokens ou secrets.


## Integração pelo proprietário

O owner integrou o PR #6 em 244e71d687765d745b799f87e531723b30fb1e48, a
17/12/2026 às 00:19:34 UTC. A API confirmou apenas os cinco JSON no merge e
source CI 49940217974 SUCCESS; air-dev está nessa revisão. Isto publica pedidos,
não concede recursos ou prova descoberta/aprovação/recibos/entrega. As notas
anteriores de rascunho descrevem a fase de revisão, agora concluída pelo owner.
A sessão do manager recebeu o SHA e confirma os pré-requisitos da autoridade e
do leitor antes do próximo passo nativo. Nenhum dispatch/DDL/grant/secret ou
alteração de Airflow foi executado pela Casa.

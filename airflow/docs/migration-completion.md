# Candidato completo de migração — 13/12/2026

Este é código candidato na branch `airflow`, não um deployment autorizado. A
plataforma e os recursos continuam sob responsabilidade do Airflow-Management.
O manifesto conserva `conformance`; todos os dez DAGs são manuais, pausados,
opt-in e sujeitos ao `pre_execute`/gates oficiais. Não foram alterados dados,
serviços, branches operacionais ou autorizações de produção.

## Arquitetura e fronteiras

```mermaid
flowchart LR
  GH[GitHub Actions cloud existente] --> OD[OneDrive originais E-REDES]
  OD --> DL[dlt OSS]
  PG[PostgreSQL: export Recorder e catálogo] --> DL
  MR[Snapshot Matter com identidade revista] --> DL
  TP[Leituras Tapo suportadas] --> DL
  DL --> RAW[PostgreSQL raw shadow]
  RAW --> DBT[dbt staging/intermediate/marts]
  DBT --> A[Assets após sucesso e testes]
  AF[Airflow 3] -.orquestra ingestão e dbt.-> DL
  AF -.-> DBT
  DL --> OL[OpenLineage oficial]
  DBT --> OL
  OL --> M[Marquez central]
  AM[Airflow-Management: contratos, runtime e deployment] -.-> AF
```

A recolha cloud E-REDES é uma exceção expressa do proprietário à orquestração
única. Mantém autenticação normal/assistência móvel, scheduling e entrega OneDrive,
independentes deste PC. O Airflow só ingere os originais. A cópia canónica conserva
os defaults `main`/`dev`; a [transição cloud](../../energy/eredes/docs/cloud-branch-transition.md)
prepara gates selecionáveis e isolamento das credenciais. Não foi ativado qualquer
workflow cloud na branch `airflow`.
Não desenvolver potência mensal, landing3, novos endpoints ou semântica energética.

O runtime v2 acrescenta apenas `tapo==0.13.0` ao lock anterior: zero alterações
nas versões existentes. Acrescenta rclone 1.75.2 oficial, verificado por SHA,
para reutilizar OAuth/refresh pessoal sem implementar outro cliente de tokens.
`requirements.lock` é o único lock da ingestão. Os locks do coletor cloud são do
seu ambiente independente e preexistente. Airflow/dbt conservam os ambientes do
manager. A imagem candidata não substitui workers ativos.

## Processos e substituições da PIF

| Processo anterior | Substituição no consumidor |
| --- | --- |
| SDK/runtime/deployment PIF | GitDagBundle e runtime imutável, contratos nativos do manager |
| Scheduler, jobs, retries, filas e CLI de execução PIF | DAGs/TaskFlow/Pools/limites/retries oficiais Airflow |
| Checkpoints SQL/ficheiros PIF | Estado, incremental, merge, packages e recuperação oficiais dlt |
| Reconciliação Recorder | SQL source oficial dlt, cursor state_id e reconciliação do intervalo retido |
| JSON numérico via Python float | CAST SQL para texto raw, preservando precisão decimal; dbt converte em PostgreSQL |
| Inventário/catálogos e sessões | Capturas dlt imutáveis e `replace` com insert-from-staging para a tabela atual |
| Snapshots Matter | Admissão limitada/identidade física, raw nativo dlt e projeções dbt equivalentes |
| Histórico Tapo | Biblioteca SDK fixa, apenas métodos de leitura existentes; dlt guarda revisões/current |
| Original E-REDES e manifesto | Admissão dos sete contratos, SHA/bytes, revisões e proveniência dlt |
| Linhas XLSX raw | Leitor lexical OOXML limitado, sem avaliação Office/conversão numérica; arquivo dlt |
| Procedures de projeção e SQL analítico | `source()`/`ref()`, modelos incrementais, testes e contratos dbt |
| Identificadores históricos | IDs preservados; novos IDs por sequências PostgreSQL nativas, sem ledger próprio |
| Configuração/capacidades temporais | Eventos e intervalos SQL dbt, preservando lacunas, revisões e baseline |
| Logging/orquestração/health PIF | Logs e estados Airflow/dlt/dbt; health/alertas centrais da plataforma |
| Lineage PIF | Provider Airflow + cliente OpenLineage e processador oficial openlineage-dbt |

P410M continua sem novo coletor SDK: preservar o histórico horário existente e a
limitação anterior. Não inventar suporte. A captura Matter não usa Docker socket,
libvirt, internals privados do HA ou escrita na VM: o transporte limitado depende
da interface que o responsável operacional aprovar. Os adaptadores Tapo/Matter
estão preparados como bibliotecas/CLIs; o wiring dos DAGs depende desse contrato
real de Connection, identidade, egress e credenciais. Não inventar uma Connection
nem montar secrets para contornar a restrição Postgres atual do manager (#21).

## Evidência sintética desta revisão

| Ensaio executado | Resultado observado |
| --- | --- |
| Aplicação / unidade de dados / coletor cloud | 28 / 43 / 39 testes passaram |
| Parsing Airflow 3.4.1 e gate nativo | Dez DAGs; recursos sem aprovação rejeitados |
| Guards de corpos de task | Opt-out/ambiente/falha dbt/artefactos por tentativa; testes com mocks, não scheduler real |
| Segurança E-REDES | Proposta 003 testada em nova DB/roles sintéticas: dlt raw, dbt read/model; sete acessos indevidos recusados, sem superusers |
| Contrato vigente do manager | 43 verificações PASS; 16 contratos do consumidor válidos, publicados pelo CLI nativo; exceção administrativa existente também descoberta, sem aprovação daqui |
| Recorder | Fonte vazia cria quatro relações sem linhas falsas; incremental, replay, ID atrasado, revisão/reversão, restore, regressão e permissões negativas |
| Precisão Recorder | Valor com 30 casas decimais preservado na carga PostgreSQL real da fixture |
| Originais E-REDES | Três binários/quatro capturas; SHA bytea, replay, revisões, restore, manifesto original preservado |
| XLSX | Linhas posicionais/células vazias/zero/fórmula cache/precisão textual e replay sem duplicação |
| Catálogo/Tapo/Matter | Reexecução em três diretórios descartáveis com recuperação oficial do destino |
| Alterações de catálogo | Update/delete, capturas imutáveis, restore e census incompleto detetável; vista da fixture restaurada |
| Projeção Matter | 25 observações e três diagnósticos; zero diferenças face ao SQL de referência |
| Composição IoT | 70 modelos, 86 testes PASS; inclui semântica temporal com chegada fora de ordem, gap e reversão |
| SQL analítico composto | 23 vistas comparadas, zero diferenças semânticas; inclui objetos vazios explicitamente |
| Identidade e reexecução | IDs históricos exatos; snapshot de IDs novos igual após `--full-refresh` (bloqueado nativamente nas facts) |
| Lineage dlt | START/COMPLETE, dois outputs reais da carga, parent context e privacidade, FileTransport oficial; falha de transporte não repete carga |
| Lineage dbt | 248 eventos oficiais a partir de artefactos reais, parent context e ausência de facets SQL/source |

A comparação de facts canónicas elimina apenas ID/source_record_id/ingested_at
para comparar eventos NOVOS produzidos por sequências/relógios independentes.
A preservação dos IDs históricos é testada separadamente, sem essa exclusão.
O teste de lineage em ficheiro não prova receção pelo Marquez, coluna lineage,
callbacks/alertas reais ou grafo conectado de produção. O teste dlt não inventa
inputs cuja identidade física não está disponível. Falhas de cargas pertencem
ao estado do parent Airflow; os eventos filhos dlt descrevem apenas loads bem
sucedidos com timestamps reais. Não se promete atomicidade entre todas as tabelas.

Código de aceitação em `tests/integration/` e `tests/dags/`; artefactos, perfis,
credenciais sintéticas e logs permanecem privados em `.state/migration-completion`.
Fixtures PostgreSQL: tmpfs, network none, owner/purpose/ID conferidos, roles normais
nos workloads. SQL antigo é apenas oracle estático de teste; nenhum serviço,
SDK, ambiente Python ou scheduler PIF é executado.

## Dependências externas e sequência de desbloqueio

| Ordem | Entrega necessária / responsável | Gate de aceitação |
| --- | --- | --- |
| 1 | Manager: avaliar 16 pedidos canónicos no SHA publicado, incluindo runtime v2, oito Connections, volumes e egress | Aprovação/provisionamento/VERIFIED pelo lifecycle nativo; v1 não aprova automaticamente v2 |
| 2 | Manager #21 + operação HA/Matter/Tapo: Connection oficial suportada, interface restrita de leitura, TLS, IP/IDs/firmware/serials e registry revistos | Permissões negativas, identidade real, cobertura e wiring final conforme interface publicada |
| 3 | Owner OneDrive: credencial OAuth renovável dedicada e destinos CDN efetivamente usados | Secret privado 0600 em volume separado, menor privilégio, renovação e acesso real testados |
| 4 | DBA/owner dados: baseline real, backup/restore, vistas de export, roles/grants, gerações e perfis | Paridade integral real e isolamento; propostas SQL 001/002/003 não são DDL aplicado |
| 5 | Plataforma: runtime/bundle por SHA, workers, Marquez/transportes e perfis de alertas | Recursos da mesma versão nos workers, identidade PG canónica comum dlt/dbt/provider; alertas recebidos |
| 6 | Owner operação/dados: ensaio shadow real e janela de transição | Reconciliação, atrasos/correções, restart/recuperação, desempenho/retencão, falhas/qualidade e rollback demonstrados |
| 7 | Owner: paridade de consumidores e decisão de cutover | Publicar Assets apenas após validação; promover agendas e leitores de forma controlada |
| 8 | Owner/admin: inventário concreto da retirada Git/local e autorização | Só após recuperação/paridade: remover serviços/volumes/venvs/refs PIF obsoletos, revogar acessos específicos; preservar dados/histórico/VM/cloud |

Não há autorização implícita de deployment, acesso, assinatura exigida pelo
GitHub, mudança de branch por defeito ou eliminação física. Os commits desta
tarefa podem ser locais sem assinatura por dispensa expressa do proprietário;
hooks e políticas externas permanecem ativos. O manager não foi alterado.

## Recuperação e rollback

Conservar a baseline histórica e os artefactos dbt/lineage. Não apagar diretórios
dlt com packages pendentes. Recuperar pelo destino nativo; source reset exige nova
geração revista. Promover código/runtime juntos; usar drain/isolamento se não
houver compatibilidade simultânea. Voltar ao SHA aprovado anterior não recua os
dados, checkpoints, sequences ou schemas: restaurar estes requer plano DBA,
backup e reconciliação próprios. Não reativar a PIF como rollback automático.
A recolha E-REDES cloud mantém-se independente em qualquer rollback downstream.

Para reproduzir o lock mantendo os pins, exportar o lock anterior de `feb09df`
para `.state/migration-completion/baseline.lock` e executar o comando registado no
cabeçalho do lock. Validar o base image ID, o rclone oficial e hashes em
`scripts/runtime-tools.json` antes do build. Nunca instalar ferramentas globais.

## Publicação e pedidos

Código candidato [`fa5a03d`](https://github.com/PedroMglo/home-infrastructure/commit/fa5a03d992630d7f75443b52abe998e26cd4db14),
[CI PASS](https://github.com/PedroMglo/home-infrastructure/actions/runs/49078831823).
O CLI oficial criou/reutilizou 16 pedidos do consumidor e descobriu a exceção
administrativa existente do manager. Pedidos novos/atualizados: manager #44–56;
Connections de teste/Recorder reutilizadas em #6/#7/#19, exceção administrativa #31.
O [runtime v2 #56](https://github.com/PedroMglo/Airflow-Management/issues/56)
é só um pedido; aprovação/provisionamento/deployment não foram realizados daqui.
A milestone e os 30 issues Casa #8–37 refletem esta evidência e conservam os
critérios de produção abertos. O teste de segurança adicional e este recibo não
alteram os contratos nem o código de produção daquele SHA.

## Revisão posterior às aprovações

Ver [ativação e gates efetivos](activation-readiness.md). A integração dos PRs
não substitui a seleção do bundle/runtime, o provisionamento, a auditoria da
imagem ou os testes reais. O código de migração exige agora explicitamente o
backend oficial simplejson antes de qualquer carga; a auditoria de dependências
continua independente dessa mitigação.

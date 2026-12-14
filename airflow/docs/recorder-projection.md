# Projeção Recorder candidata

Código candidato na branch `airflow`: modelos/testes nativos dbt para converter
estados Recorder em observações tipadas. Não foi promovido nem lê dados reais.
O Airflow-Management é dependência externa e não foi alterado. Mantêm-se os onze
contratos existentes; manifesto conformance, DAGs manuais/pausados/opt-in.

## Revisão atual e histórico

O ensaio `0 → 7 → 0` demonstrou que escolher o maior `_dlt_load_id` do histórico
insert-only conserva incorretamente `7`: o hash original já existe e não volta
a ser inserido. Raw continua a preservar todas as revisões distintas.

Dois transformers oficiais dlt derivam da mesma extração SQL do histórico:

| Recurso raw | Chave do merge nativo | Conteúdo |
| --- | --- | --- |
| recorder_state_current | source_generation, state_id | payload_sha256 atual |
| recorder_statistics_current | source_generation, kind, id | payload_sha256 atual |

São projeções do último payload observado, uma linha por evento. Não são
checkpoints: cursores, packages, merge e recuperação pertencem ao dlt. As views
staging juntam a referência ao hash imutável. `recorder_current_integrity`
exige referência para cada evento arquivado e uma única revisão correspondente.

Estados mantêm cursor nativo; reconciliação cobre revisões/commits tardios.
Estatísticas reconciliam o intervalo retido. Uma correção abaixo do cursor só
fica visível quando essa linha volta a ser extraída. Purga na fonte não elimina
histórico nem marca automaticamente observações como apagadas. Regressão do
watermark continua a exigir revisão explícita da geração.

Instalações anteriores precisam de reconciliação completa inicial para preencher
as referências antes do build. Retomar packages pendentes pelos mecanismos dlt
antes de extrair novamente. Não há transação única garantida entre todas as
tabelas de um package; falha impede sucesso da task/publicação de Assets e exige
recuperação/validação antes de consumir. Rollback de código não deve regressar à
seleção por maior load_id, que tem o erro demonstrado, nem recuar dados/checkpoints.

Os Assets raw incluem as duas relações novas. A proposta SQL 001 apenas enumera
os SELECT adicionais para dbt; não foram aplicados grants em produção.

## Modelos opt-in

`enable_recorder_projection=false` é o default em todos os novos modelos/testes.
Os DAGs existentes não selecionam `tag:recorder_projection`. O ensaio usa apenas
`recorder_generation=fixture_v1`, `legacy_freeze_id=projection_v1` e perfil de teste.

| Modelo | Granularidade |
| --- | --- |
| int_recorder_observation_candidates | Um candidato por evento/binding temporal; diagnostica ausência, ambiguidade e inconsistência de catálogo |
| recorder_observations | Geração/state_id/binding, chave determinística e revisão de origem |
| recorder_observation_errors | Evento/binding/motivo, sem copiar payloads nem criar fila |

Associação por autoridade `ha-home`, chave técnica exata e range semiaberto,
preservando IDs do catálogo congelado. Mapping ambíguo nunca é escolhido
arbitrariamente. Unidade recebida, conversão, escala e limites vêm do catálogo.
Os valores transformados não passam por float: preservam-se numeric, zero,
false e texto vazio. unknown/unavailable/invalid têm valores NULL. A enumeração
startup e o relógio relativo de energia mantêm a semântica original; não se
inventam measured_at, períodos de energia ou timestamps absolutos.

O teste de configuração exige gerações explícitas e catálogo realmente presente;
isso não certifica identidade física ou continuidade HA. O catálogo congelado
não acompanha novas alterações. Antes de ativar faltam identidade/geração reais,
atualização autorizada do catálogo, outras origens/janelas, composição sem
sobreposição com o arquivo histórico, grants/constraints e paridade/capacidade
com dados reais. As views evitam um cursor de transformação próprio; eventual
materialização incremental/índices exige medição e testes de revisões reais.

## Evidência e reprodução

Ver [recibo sanitizado](recorder-projection-validation-2026-12-13.json).
O unit test dbt `recorder_projection_existing_semantics` usa fixtures SQL nativos:
36 inputs, incluindo geração diferente, limites, precisão, unidades, zero/false,
mudança temporal e erros estruturais. Os casos de catálogo impossíveis sob as
constraints originais usam mocks nativos dbt, não inserções no oráculo.

`tests/integration/check_recorder.py` executa full/incremental/replay/reconciliação,
revisões e retorno ao hash inicial de estados/agregados, recuperação dlt num
diretório descartável novo, regressão de IDs e permissões negativas. Requer
fixture vazia e container sintético exclusivo com ID/owner/rede verificados.

`tests/integration/check_recorder_projection.py --fixture-file <ficheiro privado>`
compara multiconjuntos exatos com o SQL congelado de dev `d3839d0`, usando auditor
read-only e socket da fixture. Resultado: 32 observações e 12 diagnósticos, zero
diferenças. SQL legacy é apenas oráculo de teste, nunca runtime de produção.

Os testes negativos rejeitaram geração ausente, catálogo inexistente e referência
raw inválida. Build final e integridade passaram após reposição. Seleções Recorder
e histórica passaram. Artefactos oficiais/logs ficam em `.state/`, fora do Git.
O recibo inclui hashes, sem credenciais. A fixture PostgreSQL não tem rede e
reutiliza runtime imutável já disponível; não houve build volumoso ou mudança do host.

Parsing/guards Airflow são ensaios isolados/mocks, não execuções do scheduler.
Lineage conectado, alertas reais, desempenho/DR de produção, cutover e eliminação
física legacy continuam pendentes.

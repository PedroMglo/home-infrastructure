# Correção da referência sintética

Esta revisão aplica apenas as correções de compatibilidade dbt à referência
sintética inicial: política de alteração de schema incremental explícita, tipos
numéricos dos contracts coerentes com os casts SQL e sensor_id convertido para
text como declarado no contract. Não altera pipelines, dados reais, dependências
ou pedidos administrativos de recursos.

A revisão é um backport baseado no commit 4b5c27304fafd74237c21a5949922ddc54c40549.
É publicada no histórico da branch órfã airflow, preservando as alterações
posteriores do projeto. O manager pode selecionar este SHA imutável sem promover
componentes de migração ainda sujeitos a aprovação. Os hashes dos pedidos e do
lockfile permanecem iguais; a aprovação de código é separada da de recursos.

Owner do worktree de manutenção: Casa Inteligente; tier T1, armazenamento interno.
O worktree está protegido por lock Git e é retido até revisão do deployment e
rollback. Nenhum dado, ambiente, cache ou worktree anterior é eliminado.

## Revisão B: recuperação de qualidade

O cenário exclusivamente sintético `quality_recover` atualiza a leitura de teste
13 através de uma nova revisão incremental 131 e valor 1,3 kWh. Repara o registo
inválido produzido por `quality_fail` sem apagar dados nem recuar checkpoints.
Permite validar promoção A→B e rollback de código para A, preservando a correção
nos dados. Dependências, runtime e contratos administrativos permanecem iguais.
O cenário continua manual, opt-in e limitado ao ambiente de conformidade.

# Caminho crítico para produção — 16/12/2026

Prioridade expressa do proprietário: concluir produção e depois retirar legacy.
Os cinco consumidores ainda não estão qualificados; um rollout do manager PASS
não certifica execução/paridade dos consumidores. Não ativar condicionados sem
cobertura real nem expandir o coletor cloud E-REDES.

| Passo | Estado/evidência | Próxima ação/owner |
| --- | --- | --- |
| Manifestos DEV | #416/#436/#438/#439/#440 integrados | Preservar os SHAs admitidos até nova candidata nativa |
| Metadados/perfil/volumes Telemetry | #441/#449/#463 integrados | Manager acompanha os runs existentes, sem dispatch duplicado |
| Volumes físicos | Decisões dos pedidos #477/#478 integradas no PR #480 / 6967695 | Aprovação concluída; manager verifica entrega/readback, sem a inferir do merge |
| PostgreSQL/mTLS | #422–#425 sem identidade registada/entrega comprovada | Operador PG comprova instâncias/bindings/leases e emite pela CA custodiada. Coordenação em PG #30 |
| Fontes SQL | Contratos pedem origem legada casa_tapo, export/views restritas; nenhum snapshot DEV comprovado | Casa/PG qualificam endpoint, seleção e grants live pelo binding, sem presumir réplica ou novos acessos |
| Runtime Telemetry | #428 PENDING_CONTROL; imagem local/lock conhecidos, quatro alertas, sem atestação central. Owner informa que a política não oferece admissão DEV deste resultado | Tarefa separada de compatibilidade #481 aprovada e comunicada ao manager; implementação/validação ainda por comprovar. Depois submeter contratos exatos. Findings visíveis e remediação adiada pelo proprietário. Não fabricar exceção, mudar política ou herdar #163 |
| Recursos dos quatro derivados | PRs nativos #448 Water, #476 Electricity, #469 Climate, #475 Device Health | Revisão/CI/decisão nativos; perfis/bindings e entrega separados |
| Correções do consumidor | PR Telemetry #4 / 3ea2294, CI verde, testes dlt/dbt reais em fixtures | Rever; coordenar nova candidata depois de existir runtime/binding elegíveis. Lock preservado |
| Interfaces/publicação/refs | Inventário de gaps já registado; projeções locais e testes sintéticos, sem transporte real | Completar interfaces históricas/recibos e publicação validada estável. Transporte sujeito ao PG #29; não inventar DDL/acessos |
| DEV real | Ainda não executado/qualificado nos cinco IDs | Paridade povoada/histórica, segurança, no-op/revisões/ACL, alertas, Assets pós-commit, Marquez, desempenho, recuperação e rollback |
| PRD | Requer admissão e recursos separados; nenhum consumidor qualificado | Promover SHA/runtime aprovados após DEV, executar validação PRD/cutover e rollback verificável |
| Retirada | Inventário concreto em airflow-consumer-retirement.json, dependências de catálogo/Recorder identificadas | Após paridade/cutover autorizado, retirar bindings antigos e Airflow do monorepo; retirar PIF/legacy Git/local por objeto. Preservar dados, HA/Recorder/VM, secrets/histórico e E-REDES cloud |

O PR #4 implementa no-op do catálogo e recuperação usando o estado/trace nativos
dlt; não constitui no-op de todas as fontes nem publicação SQL atómica. O filtro
`_dlt_loads` impede consumir catálogo incompleto, mas não retém por si só a versão
anterior de um DP. Estes limites continuam obrigatórios antes do cutover.

Links: [runtime #428](https://github.com/PedroMglo/Airflow-Management/issues/428),
[volumes #477](https://github.com/PedroMglo/Airflow-Management/issues/477) e
[#478](https://github.com/PedroMglo/Airflow-Management/issues/478),
[bloqueio mTLS no PG #30](https://github.com/PedroMglo/PostgresSQL-Manager/issues/30#issuecomment-7784100036),
[correções e evidências do consumidor](https://github.com/PedroMglo-Labs/home-telemetry/pull/4).

Mains/worktrees de outras sessões, serviços e dados reais não foram alterados.
Code commits sem assinatura usam só a dispensa por comando já autorizada; hooks,
configuração global e gates de assinatura administrativa continuam ativos.

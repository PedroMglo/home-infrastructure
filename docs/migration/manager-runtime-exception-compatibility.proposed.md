# Proposta para revisão — admissão por contratos de exceção de runtime

**Abertura aprovada pelo proprietário em 16/12/2026 e publicada como [Airflow-Management #481](https://github.com/PedroMglo/Airflow-Management/issues/481). A sessão do manager foi informada. Não concede exceções concretas, merge ou deployment.**

## Objetivo e prioridade

P0 para o caminho DEV → PRD dos consumidores: permitir que o manager processe
exceções de dependências aprovadas pelo contrato existente `security_exception`,
com âmbito exato e expiração, nos ambientes em que o proprietário as autorizar.
Manter o adiamento de remediação já decidido; não remediar nesta migração nem
apagar findings. Não solicitar um waiver geral ou herdar decisões Casa.

## Contexto verificável

O pedido nativo Telemetry #428 está BLOCKED, sem trabalho ativo de nova qualificação
confirmado. O candidato local tem lock `2a1fcdda7d493114f521f1079dadd409e6439cc8e5e78d6fef139c940ac02e65`,
imagem `sha256:49f5ad56a96880b50878ee47981d998fdcb8aa86c01e18d9687d8a17f954de55`,
zero matches de imagem e quatro alertas Python segundo o relatório agregado
publicado no issue. Não está atestado/catalogado. O lock inclui orjson 3.13.0;
a coincidência dos quatro IDs com qualquer exceção anterior não foi comprovada.

Na revisão protegida manager `69676959be2410746adb08c1cc169c4cfd30381e`, o JSON Schema
de security_exception aceita `development`, `conformance` e `production`, mas
`checked_runtime` (`scripts/runtime_policy.py:133`) só permite cobrir findings em
conformance ou production. DEV rejeita sempre um finding, mesmo quando o envelope
de exceção tem artifact/IDs/runtime/env/expiração coincidentes. O matcher adicional
de produção fixa `pkg:pypi/orjson@3.13.0`; generalização exige decisão central.
Isto é uma capacidade não disponível pela política atual, não um pedido para a
contornar do consumidor. A decisão de alargar esse âmbito tem de ser explícita.

Reprodução offline da função nativa, apenas fixtures sintéticas: DEV com exceção
coincidente rejeitado com `Uncovered runtime audit finding`; a mesma fixture em
conformance passou nessa função; DEV sem findings passou. Não testa a admissão
completa, aprovações efetivas, imagens reais ou permissões de execução. Nenhuma
alteração ao manager, credenciais, dados ou serviços.

## Abordagem técnica solicitada ao owner do manager

1. Reutilizar contrato v1, fingerprints, propostas administrativas por PR,
   catálogos, atestações e gates existentes. Não criar um novo formato ou serviço.
2. Definir e implementar o reconhecimento mínimo de exceções explicitamente
   aprovadas para DEV, e tornar a correspondência de produção guiada pelo contrato
   e pela evidência autorizada, sem nomes de projetos/pacotes codificados em lógica.
3. Ligar a decisão ao projeto, ambiente, runtime, artifact/pacote+versão, conjunto
   exato de advisory IDs, imagem imutável, lock e relatório verificável. Expiração
   obrigatória. Mudança de scope/hash/report exige nova revisão nativa.
4. A atestação central mantém os findings; exceção significa risco aceite no
   âmbito autorizado, não auditoria limpa. Não afeta o runtime do control plane,
   permissões, fontes, bindings, perfis, isolamento, aprovação de produção ou
   paridade. Recursos e execução permanecem gates independentes.
5. O operador disponibiliza os metadados não secretos/identificadores e a referência
   íntegra ao relatório existente, suficientes para o consumidor preparar o pedido
   exato. Não exportar detalhes privados ou segredos. A proposta não presume os IDs.
6. A Casa então submete os contratos novos pelo fluxo nativo e atualiza o contrato
   de runtime para o digest atestado quando o owner o disponibilizar. Sem dispatch
   ou promoção antecipada. Não reabrir remediação de vulnerabilidades neste trabalho.

## Dependências e riscos

- #428 e evidência existente; contrato security_exception v1; registo/perfil DEV
  Telemetry já integrado. Não depende de alterar permissões PostgreSQL.
- Decisão administrativa do proprietário sobre a extensão de âmbito do mecanismo;
  proposta/parecer do agente não equivale à aprovação humana nativa.
- Risco principal: exceção autorizar outras versões/ambientes/projetos ou aceitar
  relatório alterado. O matcher deve rejeitar qualquer deriva e falhar fechado.
- Compatibilidade das exceções antigas deve ser preservada com testes; não
  ampliar tacitamente #163 ou exceções Casa/produção anteriores.

## Testes e aceitação

- Reproduzir a restrição atual com fixtures e comprovar aceitação de um contrato
  DEV autorizado exato após a mudança; relatório conserva findings aceites.
- Rejeitar pedido não aprovado, expirado, ambiente/projeto/runtime diferente,
  artifact/versão/IDs diferentes, digest/lock/report alterado, binding ausente e
  aprovação inválida. Um manifesto nunca se autoautoriza.
- Confirmar que control plane e produção continuam com os seus gates próprios;
  exceção DEV não qualifica PRD ou concede recursos.
- Regressões de conformance/produção e reconstrução fria continuam verdes.
- Só declarar #428 elegível após atestação, contrato/digest correto, decisão
  administrativa nativa e readback; nenhum DAG real como parte do teste da regra.

## Governação da tarefa separada

A sessão atual do manager confirmou que o seu goal exclui remediação #163 e
ampliação de exceções. Esta proposta fica fora desse trabalho ativo e só pode
originar uma tarefa separada com decisão expressa do proprietário. Não instrui
a sessão a alterar a regra vigente. O relatório sanitizado da reprodução é
`manager-runtime-exception-scope-reproduction-2026-12-16.json`.

## Limites

Esta proposta pede desenvolvimento/decisão central, não provisão de um recurso;
por isso só será aberta como issue após revisão expressa do proprietário,
conforme AGENTS.md da Casa. Implementação pertence à sessão Airflow-Management.
Nenhum merge, alteração de política, exceção concreta ou deployment é autorizado
pela criação do issue.

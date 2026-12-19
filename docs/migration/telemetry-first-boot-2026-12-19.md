# Telemetry — prova de primeiro arranque

Foi publicado o [PR privado #13](https://github.com/PedroMglo-Labs/home-telemetry/pull/13),
revisão `3c90bd37a667f61a5c8ae6162b30c241cec80792`. O proprietário integrou-o
em `d51651f22483624f2ddc6fbf0b788b2d5a615208`; o CI de fonte passou e os sete
blobs correspondem à revisão testada. Corrige a
representação da password ausente nos três loaders dlt usados pelos DAGs e
inclui o runbook dlt → materialização → 12 SELECT → dbt/replay.

A base da prova é `c722c29c1eac8c4d2183eb6023bee1acc4cec237`, selecionada
pelo manifesto DEV #799 integrado pelo proprietário. O código de SELECT
adicional já integrado em `air-dev` não autoriza materialização ou grants.
O fix está integrado apenas no código de `air-dev`; a origem desejada do manager
continua em c722c29 até nova decisão nativa. Os 31 pedidos PostgreSQL, lock,
contratos e projeto mantiveram-se byte-idênticos no merge. Não se alteraram a
autoridade PostgreSQL ou serviços vivos.

## Resultados observados

- 41 testes unitários, Ruff, compileall e Gitleaks passaram.
- O runtime exato `079967d…` com dlt 1.33.0 recusou a configuração atual
  `password=null` antes da carga.
- A função candidata, usando string vazia apenas com configuração mTLS completa
  e `verify-full`, carregou pelo dlt nativo 15 censos de catálogo sintéticos.
  As roles de fixture não tinham password e mantiveram os privilégios T19 exatos.
- As duas identidades cert-only passaram. Certificado ausente, identidade
  incompatível, plaintext, hostname errado e outra base foram rejeitados.
- O adapter dbt criou um modelo incremental sintético, mas o replay falhou por
  ausência de `TEMPORARY`. O grafo consumidor completo não foi executado.

O PostgreSQL Manager pediu o menor caso de TEMP para revisão offline. O pedido
nativo candidato `dbt_temporary`, apenas para `home_telemetry_postgres_dbt` na
base `home_telemetry`, passou no plano de 20 nós (19 anteriores intactos).
Digest: `d6c6672df19b8317ad66111b8ed535d29defc838cd19f1c37d73974caa8d2984`.
O mesmo pedido e plano passaram tanto no código c38e0206 como no pin atual
c599b7dd; este privilégio já é suportado pelo contrato nativo.

Numa segunda fixture, esse único grant permitiu o primeiro arranque e replay
nativos do modelo sintético. Duas sessões dbt simultâneas mantiveram tabelas
temporárias com o mesmo nome isoladas; raw continuou sem TEMP (`42501`), CREATE
global e CONNECT à outra base permaneceram negados e o limite por role ficou 4.
Isto não comprova capacidade operacional ou concorrência dos DAGs. A proposta
não foi publicada, aprovada ou aplicada a uma instância real.

As fixtures usaram PostgreSQL 18.4 e imagens locais por digest, sem portas,
sem rede externa e só com certificados/dados sintéticos. Os containers foram
removidos por ID e label próprios. Artefactos privados T2 ficam no projeto,
retidos 14 dias para revisão; não há remoção automática.

## Entrega ao operador

O coordenador PostgreSQL/Airflow recebeu o PR, runbook, hashes e a revisão
privada do caso TEMP. O relatório privado mantém uma anotação sobre um campo
legado incorreto do harness: o probe positivo concedeu um TEMP **só na fixture**,
conforme SQL e campo exterior do relatório; nenhum grant live ocorreu.

Permanecem gates distintos: revisão do fix e qualificação do seu SHA, entrega
das permissões T13, pedido/decisão de TEMP, bindings das cinco Connections,
instalação/verificação dos certificados e mounts, origens autorizadas,
materialização das 12 relações, SELECT individuais, build/replay completo e
lineage. Só depois seguem a admissão e promoção do mesmo SHA para PRD.
Nenhum destes resultados equivale a consumidor em produção.

## Pedido DEV da revisão integrada

A única descoberta forward normal `50425716736` terminou SUCCESS na revisão
manager `6dd918a119637df11efc5234a0f3dfbc23062fde`, sem SHA de rollback ou
reativação. O bot abriu o issue #818 e o
[manifesto DEV #819](https://github.com/PedroMglo/Airflow-Management/pull/819).
HEAD `dd5c9a9d0644ddda5861d95da3c9f940a3cc9480`, assinatura verificada e
checks deployment/platform-required SUCCESS. Só muda commit_sha de c722c29
para d51651f em `projects/dev/home-telemetry.json`.

A integração permanece coordenada pelo operador. A candidata inclui os 12
SELECT já integrados pelo proprietário; o pin PostgreSQL deve suportar
`_dlt_loads`, e a materialização e os grants continuam gates separados. O pedido
não entrega recursos nem altera o selector antes do ato administrativo nativo.

## Merge do manifesto e bloqueio de entrega

O proprietário integrou #819 em `2f8147f9242209253c3ee9a12711c533369188f7`
a 19/12/2026, 01:38:27 UTC. O manifesto desejado aponta agora para d51651f.
O CI de push 50426537513 estava em checkout na observação; não se declarou
rollout, recuperação ou execução concluída.

A política desta revisão tem o perfil `dev-home-telemetry`, mas não regista
nenhuma das cinco referências de Connections de Telemetry. É uma leitura de
metadados, sem ler credenciais. A entrega dos dois certificados em staging não
resolve o registo/instalação, e as outras três referências requerem origens e
escopos próprios. O operador consolidado confirmou ownership da recuperação
única Knowledge DEV; a sessão Casa mantém apenas leitura nesta janela e pediu
prioridade à entrega operacional de Telemetry em seguida.

# Operação da Casa durante a consolidação

## Serviços e fronteiras

A VM Home Assistant e o PostgreSQL operacional devem ser preservados. A plataforma
nova Airflow/Marquez tem o seu deployment e autorizações no Airflow-Management.
PIF e automatismos legacy retirados não devem ser reativados automaticamente.
Esta consolidação é de fontes; não consulta nem altera a configuração ativa.

A gestão persistente do anfitrião, incluindo integração de serviços e VM, pertence
ao sysworkspace. Código, dependências e dados da Casa pertencem ao projeto. Não
duplicar no repositório discos de VM, units globais ou configurações pessoais.

## Home Assistant

`seeds/` conserva os ficheiros públicos iniciais e `blueprints/` conserva a
automação do desumidificador desenvolvida em dev. As automações, cenas e scripts
privados criados na UI permanecem no Home Assistant. Copiar fontes não os instala,
substitui ou exporta. O blueprint não foi testado em hardware nesta consolidação.

As ferramentas `home.py`, `lab.py` e `deploy.py` continuam disponíveis para o
modelo histórico HA Container. Os seus backups incluem estado privado e não são
backups da VM atual. `home.json`, `release.json` e `releases/` descrevem a entrega
Container anterior, não uma nova release global desta branch.

Uma recuperação atual exige identificar a VM e os seus backups compatíveis,
comprovar restauro isolado e preservar configurações/dispositivos. Não executar
`home.py start`, `deploy.py --execute`, um rollback Container ou os antigos
procedimentos de arranque para tentar recuperar a VM.

## Dados

O bundle de dados contém exclusivamente `airflow/`. A raiz do repositório não é
um DAG folder. Recursos, Connections, Pools, secrets, runtime e ambiente dependem
do fluxo de contratos do manager. A referência sintética não autoriza acesso a
dados reais. Cargas reais, backfill, lineage, reconciliação e cutover mantêm os
gates documentados na milestone.

## Preservação e recuperação

Os worktrees originais e os seus dados não foram movidos, apagados ou copiados
para Git. Os snapshots públicos e referências de origem permitem comparar as
fontes; não substituem backups dos dados, secrets, PostgreSQL ou VM. A limpeza
local continua a exigir inventário concreto, paridade, recuperação e autorização.

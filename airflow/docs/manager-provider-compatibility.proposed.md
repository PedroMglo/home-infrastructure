# Proposta aprovada — https://github.com/PedroMglo/Airflow-Management/issues/21

## Objetivo

Generalizar a gestão de Connections do Airflow-Management para os providers
oficiais autorizados do Airflow. PostgreSQL deve ser um tipo suportado entre
outros, sem estar fixado no validador ou provisionador. A alteração serve todos
os projetos consumidores; as necessidades da Casa são casos de validação.

## Contexto

O Airflow já possui Connections, registo de providers, Hooks e testes de ligação.
O manager atual rejeita tipos diferentes de postgres e usa PostgresHook diretamente
no provisionamento/verificação. Esta restrição do manager não deve transformar a
adição de cada tecnologia numa nova implementação própria.

O proprietário aprovou a abertura deste issue e pediu expressamente o seu âmbito
geral, não limitado a PostgreSQL ou às integrações atuais da Casa. Não autoriza
instalações, recursos, secrets, acessos, grants ou deployments por si só.

## Abordagem técnica

1. Utilizar a descoberta e resolução nativas dos providers/Connections do Airflow,
   através de APIs públicas suportadas pela versão aprovada. Usar get_hook e
   test_connection quando efetivamente disponíveis e adequados. Não criar um
   registo de drivers, uma fábrica de conectores ou um motor de testes paralelo.
2. Separar a capacidade instalada da autorização administrativa: o tipo tem de
   existir no runtime imutável aprovado e estar permitido pela política central.
   Um contrato nunca instala packages, importa classes arbitrárias ou se concede
   privilégios. Não instalar providers durante parsing ou execução normal.
3. Generalizar o Connection Request Contract v1 e o lifecycle atual sem criar
   outro sistema de pedidos. Campos nativos mantêm os seus significados; extras
   seguem o provider. Aplicar restrições administrativas a extras/hosts/scopes
   quando necessárias, sem exigir um provisionador próprio por tecnologia.
4. Provisionar Connections pelo mecanismo oficial existente, preservando
   secret_ref/Secrets Backend, hash imutável, aprovação por PR, TLS/host keys,
   autorização de rede, auditoria, expiração, revogação e rollback.
5. Executar a verificação no worker/runtime efetivo pelo Hook oficial. Um teste
   genérico de conectividade não comprova todos os privilégios, a semântica da
   autenticação ou o isolamento: validar os requisitos de segurança aplicáveis.
   Hooks sem teste adequado ficam num estado explícito pendente/unsupported ou
   seguem exceção aprovada; ausência de teste nunca equivale a VERIFIED.
6. Documentar onboarding de um provider e de uma Connection: verificar suporte,
   dependências/locks e runtime; autorizar tipo e política; publicar contrato;
   aprovar, provisionar e testar. Para tipos já habilitados, uma nova Connection
   deve exigir sobretudo configuração e autorização, sem alterar código do manager.
7. Tratar incompatibilidades reais de autenticação ou API com evidência, recorrendo
   primeiro às funcionalidades oficiais. Só admitir uma adaptação mínima quando
   não existir mecanismo suficiente, com revisão explícita; não antecipar adapters
   à medida nem regressar a uma framework equivalente à PIF.

## Casos de validação

- PostgreSQL continua a funcionar pelo lifecycle atual, sem regressões.
- Pelo menos um tipo não PostgreSQL comprova o caminho geral de ponta a ponta,
  usando provider oficial compatível e fixture isolado.
- Exemplos de onboarding: uma fonte MySQL/MariaDB com driver compatível, HTTP,
  SSH/SFTP e Microsoft Graph quando necessários; não instalar todos por antecipação.
- Casa: OneDrive pessoal/AppFolder, incluindo compatibilidade OAuth delegada e
  renovação; leitura restrita HA/Matter; acesso Tapo via biblioteca cliente quando
  nenhum provider/API oficial resolver. São requisitos do consumidor, não lógica
  de negócio a alojar no manager. Não aumentar scopes nem permitir controlo genérico
  da VM, Docker socket ou libvirt pelo worker.

## Dependências

Contratos, gatekeeper, Secrets Backend, runtime e controlo de rede da plataforma.
Apenas depois de habilitado um tipo se publicam os seus pedidos individuais pelo
comando nativo. A ingestão Recorder e o arquivo IoT já usam o contrato PostgreSQL
existente e não precisam desta generalização para apresentar os seus pedidos.

## Riscos

Aceitar um tipo apenas pelo nome sem provider aprovado; execução/importação de
código indicado pelo consumidor; extras com paths/comandos ou egress não revistos;
credenciais excessivas; testes num container diferente do worker; fuga de tokens
em redirects/logs/lineage; confundir conectividade com autorização funcional.
Manter os gates e o isolamento, sem criar um sistema próprio de conexões.

## Testes e critérios de aceitação

- [ ] Descoberta/resolução de Hook usa mecanismos oficiais suportados.
- [ ] Validador/provisionador/verificador não estão fixados em postgres/PostgresHook.
- [ ] Tipos já habilitados aceitam novas Connections por contrato sem novo código.
- [ ] Provider ausente, tipo não autorizado, extras proibidos ou runtime incompatível
      são rejeitados; não existe fallback permissivo ou instalação automática.
- [ ] PostgreSQL e pelo menos um provider distinto têm teste real positivo e negativo.
- [ ] Hook sem teste adequado não recebe estado VERIFIED por omissão.
- [ ] Secrets, permissões negativas, egress, expiração/revogação e worker efetivo
      continuam verificados pelo lifecycle nativo existente.
- [ ] Documentação distingue adicionar provider/runtime de pedir nova Connection.
- [ ] Nenhum registo de drivers, conector, scheduler, runner ou framework paralelos.
- [ ] Nenhum secret/dado privado publicado; nenhum acesso/deployment implicitamente aprovado.

## Referências

- https://airflow.apache.org/docs/apache-airflow-providers/core-extensions/connections.html
- https://airflow.apache.org/docs/apache-airflow/stable/howto/connection.html
- https://airflow.apache.org/docs/apache-airflow-providers-mysql/stable/connections/mysql.html
- https://airflow.apache.org/docs/apache-airflow-providers-microsoft-azure/stable/connections/msgraph.html
- https://airflow.apache.org/docs/apache-airflow-providers-microsoft-azure/stable/filesystems/msgraph.html
- https://learn.microsoft.com/en-us/graph/onedrive-sharepoint-appfolder

Compatibilidade e APIs têm de ser confirmadas no runtime aprovado; documentação
stable/main não justifica upgrades automáticos. A abertura foi aprovada pelo
proprietário; recursos individuais continuam sujeitos aos respetivos contratos.

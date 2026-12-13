# Sucessão do projeto completo

O proprietário autorizou em 13-12-2026 preparar `airflow` com os componentes do
projeto completo, para poder vir a substituir o conteúdo de `main`. Não autorizou
nesta etapa promover/renomear branches, mudar a branch por defeito ou alterar os
serviços operacionais. A aprovação dos recursos da plataforma continua separada.

## Consolidação das fontes

| Origem | Tratamento |
|---|---|
| main e checkout operacional | Ferramentas HA Container, configuração pública, seeds, migração UI e releases preservados |
| dev | Testes operacionais, diagnóstico de rede e blueprint de desumidificador incorporados |
| airflow | Referência sintética e migração de dados existente preservadas sem alterar contratos |
| Fluxos de dados legacy de main/dev | Referências imutáveis e decisões por ficheiro no inventário; substituição funcional nas tarefas existentes |
| Worktree local de E-REDES | Revisão adicional de dispatch humano inventariada para preservar na migração, sem ativar os workflows antigos |
| Ambientes, builds, caches e investigação local | Permanecem no ambiente original; não são fontes de deployment |
| Configurações privadas, dados, credenciais, backups e VM | Preservados no local; incorporação em Git proibida |

As fontes operacionais compartilhadas de main/dev foram comparadas diretamente.
As diferenças de `home.json` são de ambiente: conserva-se a versão production de
main como contrato histórico, sem a aplicar. Não se transporta o perfil de rede
de dev para produção. O CI é adaptado para testar a árvore completa, permitindo
testes e documentação numa futura main, sem o antigo mecanismo de promoção que
copiava uma lista parcial de ficheiros de dev.

O inventário cobre todos os ficheiros Git das fontes revistas. Estado limpo dos
worktrees não significa que dados privados estejam no Git. A pesquisa local de
fontes fora do Git exclui cofres, .state, .private, backups, ambientes e downloads;
os builds encontrados são cópias geradas do processador já versionado. Não foi
encontrado código-fonte independente adicional nas áreas públicas revistas.

## Gates até à futura main

1. Validar a consolidação de fontes e a CI, mantendo os serviços atuais.
2. Concluir a substituição funcional de cada fluxo de dados inventariado, sem PIF,
   sem schedulers paralelos e sem ampliar o âmbito E-REDES. Issues #16–#26.
3. Consumir aprovações, provisionamento e deployment do manager pelos contratos
   vigentes; provar paridade real, segurança, lineage, desempenho e recuperação.
   Issues #11, #13, #15, #27, #29–#32.
4. Confirmar também a preservação e recuperação dos serviços domésticos, das
   automações privadas e da VM. A suite Container não comprova estas propriedades.
5. Fazer cutover por processo e completar o inventário e retirada legacy autorizada.
   Issues #28 e #33–#36. Não apagar worktrees ou histórico por terem sido copiados.
6. Preparar um PR de sucessão com comparação integral main→candidato, tratamento
   explícito dos históricos independentes, backups e rollback. O proprietário
   decide o merge e a mudança da branch por defeito.

O contrato atual do manager exige a origem `airflow`. Promover o conteúdo para
main não permite apagar/renomear essa origem de deployment: manter a referência
autorizada, ou obter antes uma evolução aprovada do contrato no manager. Não se
abre um issue genérico de compatibilidade nem se altera esse contrato daqui.

Rollback de código não recua dados, schemas, checkpoints nem estado da VM.
As evidências por fonte, o commit candidato e a release do manager têm de estar
fixados antes da promoção. Esta consolidação não conclui a migração de produção.

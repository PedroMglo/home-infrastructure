# Segurança

Não publicar configurações privadas, moradas, credenciais ou backups em issues,
PRs, releases ou logs. Reportar falhas em privado ao proprietário do repositório.
Se uma credencial for exposta, revogá-la no serviço de origem: apagar o ficheiro
do último commit não a remove do histórico. Nenhum segredo de produção é
necessário para CI. As releases contêm apenas fontes versionadas.

Atualizações são propostas por PR, validadas e publicadas por versão. O digest da
imagem exige revisão explícita. Não há atualização automática do runtime nem
suporte comprovado para equipamentos que ainda não foram adicionados e testados.

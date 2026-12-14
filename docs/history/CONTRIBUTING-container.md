> Documento histórico do commit d3839d0e4df3f7f56886d393c89bb02f0973969b, preservado para auditoria.
> Procedimentos atuais: ../../README.md e ../succession.md. Não executar como instrução de deployment atual.

# Desenvolvimento, promoção e entrega

O desenvolvimento vive na branch dev e no checkout separado. main contém a
aplicação de produção e os seus procedimentos; testes e probes ficam em dev.
Não fazer merge integral de dev: levaria a sua porta e rede para produção.

## Pipeline

1. Push em dev executa lint e testes offline, sem dados da casa.
2. Adicionar notas revistas em `releases/MAJOR.MINOR.PATCH.md` no dev.
3. Executar a pipeline **Validate, promote and release** na branch dev com
   `promote_version=MAJOR.MINOR.PATCH`:

   ```sh
   gh workflow run pipeline.yml --ref dev -f promote_version=0.1.1
   ```

4. A pipeline volta a validar, cria uma branch promote/vVERSÃO a partir da main,
   copia só os componentes de produção e abre uma PR. Mantém a rede/porta de
   produção e fixa o SHA dev usado para testar em release.json. O CI dessa branch
   é disparado explicitamente, pois pushes feitos com GITHUB_TOKEN não disparam
   todos os eventos habituais. Rever e fazer merge explicitamente; não há auto-merge.
5. O push resultante na main verifica que o código coincide com o candidato dev
   imutável e corre os testes desse SHA contra o código de produção.
6. Só depois, o job release cria a tag anotada vVERSÃO e a GitHub Release, com
   notas revistas, arquivo dos ficheiros versionados e checksum SHA-256. Não é
   preciso criar tags/releases à mão. Versões já publicadas não são substituídas.

Os commits feitos nesta estação mantêm hooks e assinatura YubiKey. Commits de
promoção e tags criados pela pipeline têm identidade/proveniência de GitHub
Actions; nenhuma chave YubiKey privada é enviada para runners. O token tem leitura
por omissão e escrita só nos jobs de promoção/release. As ações estão fixadas por
SHA. Dependabot pode propor atualizações de ações por PR. Não há runner
self-hosted nem credenciais SSH, VPN ou Home Assistant no GitHub.

## Deploy local no Fedora

Depois de a pipeline da release terminar com sucesso:

```sh
sysworkspace home service deploy --release v0.1.0
sysworkspace home service deploy --release v0.1.0 --execute
sysworkspace home service doctor
```

O primeiro comando mostra o efeito antes de parar serviços. A operação exige
checkout limpo, release publicada, CI concluída, tag pertencente à main e contrato
de rede/recursos inalterado. Executa só como utilizador normal. Antes da mudança,
obtém a imagem imutável necessária e verifica a rota VPN. Depois para apenas o
Home Assistant, faz backup, fixa o checkout no commit da release (HEAD destacado),
valida o YAML com o Home Assistant sem rede e inicia a unidade. Falhas previstas
fazem voltar ao commit, imagem e backup anteriores. Não usa reset ou force push.

O HEAD destacado é intencional: produção executa uma release imutável. Trabalhar
no checkout dev; a main no GitHub continua a linha de produção. Um deploy já
aplicado é idempotente. Alterações de portas, redes, perfil ou recursos são
recusadas e exigem revisão separada. Atualizações da imagem podem migrar a base
de dados, pelo que um rollback usa sempre o backup compatível com a imagem antiga.
O journal privado .state/deployment.json conserva a salvaguarda e o estado.
Se uma imagem nova falhar depois de tocar nos dados, a cópia desse estado fica
marcada como evidência não restaurável, associada à imagem tentada. O rollback
restaura apenas a salvaguarda original compatível; nunca classifica dados de
uma migração falhada como backup válido da imagem anterior.

Esta primeira versão não instala um poller nem permite ao GitHub iniciar ligações
à casa. O último passo é local, explícito e transacional; a publicação da release
é automática. Uma falha de energia/processo durante a transação pode exigir
recuperação manual: consultar o journal privado, manter a unidade parada, repor o
commit indicado e restaurar o backup compatível com `home.py restore --backup
CAMINHO --execute`, depois iniciar a unidade e executar doctor. Não apagar o journal
ou dados para contornar uma divergência. Não mudar para uma release anterior com
base de dados nova sem restaurar o respetivo backup.

CI valida código/contratos e recuperação simulada; só o deploy local valida YAML
real, e só os ensaios com equipamentos reais validam integrações e rádio/multicast.

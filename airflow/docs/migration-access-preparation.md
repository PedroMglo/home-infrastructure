# Preparação de acessos da Casa — 14/12/2026

As seis identidades novas e os schemas são definidos pelos scripts SQL
`001`/`002`/`003`. A preparação foi aplicada após ensaio com ROLLBACK; não altera
as identidades anteriores nem carrega dados de negócio. O
[recibo sanitizado](credential-preparation-2026-12-14.json) distingue os testes
isolados da entrega ainda pendente no worker.

## Autenticação e isolamento

1. Emitir certificados de cliente com CN igual à role, usando a CA já confiada
   pelo servidor. O emissor privado fica no armazenamento externo protegido pelo
   guard nativo de identidade/mount; nunca copiar a chave da CA para o projeto.
   Reutilizar os helpers publicados `bootstrap_secrets` do manager.
2. Gerar passwords privadas e configurar SCRAM através de `psql \password`, sem
   valores no SQL, argv, Git ou logs. Manter as novas roles NOLOGIN até estarem
   preparados os certificados e as regras de autenticação.
3. Instalar o fragmento [004](../scripts/sql/004_migration_access.conf) como
   `casa-migration-v2.conf` junto do HBA ativo. Preservar cópia privada do HBA
   anterior. Antes das regras anteriores, usar exatamente:

   ```text
   include "casa-migration-v2.conf"
   ```

   As aspas são **duplas**. O primeiro ensaio detetou que `include_if_exists`
   com aspas simples ignorava o ficheiro. As roles foram imediatamente repostas
   em NOLOGIN, sem publicar credenciais. O include obrigatório foi corrigido;
   confirmar três regras efetivamente presentes em `pg_hba_file_rules`, além da
   ausência de erros, antes de `pg_reload_conf()`. Não reiniciar o servidor.
4. Habilitar LOGIN apenas para verificar as seis identidades em clientes libpq
   isolados, com imagem PostgreSQL local imutável, `sslmode=verify-full` e apenas
   os ficheiros da identidade em teste. Testar destino permitido, escrita
   sintética com ROLLBACK ou SELECT LIMIT 0, acesso cruzado, ausência de
   certificado, certificado de outra role e permissões SQL proibidas.
   Uma falha deve repor NOLOGIN e impedir publicação. A rejeição do CN pode
   chegar ao cliente como erro SCRAM genérico; correlacionar com o motivo no
   log do servidor sem exportar mensagens de outras sessões.
5. Após toda a matriz passar, fundir atomicamente os seis refs no backend
   privado `connection-credentials.json`, preservando as entradas anteriores.
   Entregar os ficheiros `<login>.crt`/`<login>.key` nos destinos privados nativos,
   modo 0600. Não versionar passwords, certificados privados ou perfis OAuth.

As seis matrizes passaram. Mais 18 ligações reais às bases de metadados Airflow
DEV/PRD e Marquez foram rejeitadas pelo HBA. São provas de clientes isolados;
não substituem os Hooks no worker nem a verificação de rede e mounts nativos.

## Entrega seguinte

O deployment seleciona o SHA aprovado e o runtime v2 pelo fluxo GitOps do manager.
Depois, verificar Connections, Pools, estado, artefactos, rede e OAuth no worker.
Entregar apenas o perfil dedicado de ingestão OneDrive no volume autorizado,
preservando o coletor cloud. Não falsificar VERIFIED nem substituir o rollout
por alterações manuais ao worker.

A exceção v2 foi autorizada pelo PR manager #186: conformance até 20/12/2026,
simplejson, apenas preparação/verificação de recursos. Não autoriza DAGs de
negócio, carga real ou produção. Backups e ensaios de recuperação de dados,
schemas e checkpoints continuam gates separados da migração.

Rollback de acessos: parar novas utilizações, repor NOLOGIN nas seis roles novas
e preservar credenciais, schemas e histórico para diagnóstico. Não apagar dados,
roles, volumes ou grants existentes. Restaurar o HBA anterior só com revisão das
dependências; retirar o isolamento enquanto as roles têm LOGIN seria inseguro.

# Retirada local da Casa — inventário de 14/12/2026

Este inventário prepara #28 e a futura execução de #34–36. Não autoriza remoção,
revogação ou alteração de serviços. Dados reais, recuperação e cutover continuam
por validar. A [lista concreta](retirement-inventory-2026-12-14.json) distingue
recursos ativos, dados preservados e itens sujeitos a revisão posterior.

## Dependência Git que impede apagar o diretório antigo

O checkout ativo `home-infrastructure-airflow` é um worktree ligado ao Git comum
em `/home/pmglo/home-infrastructure/.git`. Os sete worktrees registados partilham
essa base de objetos e refs. Eliminar o diretório antigo comprometeria também o
checkout novo, os históricos e os locks. Antes de retirar esse diretório, é
necessário um checkout/Git independente, recuperação verificada dos objetos e
refs necessários e revisão de todos os worktrees dependentes. Não mover ou
eliminar o Git comum durante a migração de dados.

Às 18:03 UTC foi validada uma cópia independente dos objetos Git: 13 refs de
origem e os HEADs dos sete worktrees, `git fsck --full` PASS, sem hardlinks ou
alternates. A cópia está no estado privado do projeto, T1 interno, retida até
revisão de recuperação/cutover. Ver
[recibo sanitizado](../../airflow/docs/git-recovery-validation-2026-12-14.json).
Nenhum HEAD/ref/lock original foi alterado. O checkout ativo continua ligado ao
Git comum antigo; o ensaio não muda essa dependência nem autoriza remoção.
A cópia está no mesmo disco, não contém alterações não commitadas, objetos
apenas em reflogs, ficheiros ignorados/privados, hooks ou credenciais. A captura
também não inclui os commits que vierem a ser criados depois do ensaio.

Três worktrees têm locks explícitos de retenção. O antigo worktree de migração
tem uma alteração em AGENTS.md: a política de pedidos do manager já consta do
AGENTS.md canónico. A alteração e os locks foram preservados. Os outros estados
Git limpos não provam ausência de ficheiros ignorados ou privados.

## Candidatos e proteções

- `.state/iot-runtime/` contém as cópias instaladas `run.py`,
  `matter_snapshot.py` e cache Python. Os imports foram analisados por AST,
  sem execução. Retirar só após substituir e validar os processos, rever
  referências indiretas e confirmar que o diretório não ganhou dados novos.
- `.state/tapo-recovery-runtime` é um symlink relativo para
  `tapo-recovery-runtime-0.15.0`. Link e alvo são itens distintos. O alvo contém
  ambiente e aplicação; o nome não certifica versões dos packages. A remoção
  do link nunca autoriza remover o alvo, caches globais ou dependências comuns.
- `.state/tapo-recovery`, `.private/iot` e `.private/recorder` são dados/estado
  preservados. Inventariados apenas por metadados; não houve leitura recursiva,
  cópia ou exportação dos seus conteúdos. Retenção, backup e restauro antecedem
  qualquer decisão por ficheiro.
- Os quatro volumes Podman PIF enumerados pertencem ao owner PIF/core, com
  possível utilização por outros consumidores. A Casa não os pode retirar
  unilateralmente. O nome scratch não prova que sejam descartáveis.
- As 19 units de retirada estão masked/inactive. As masks e as fontes históricas
  pertencem a sysworkspace; conservar a proteção contra retoma automática.
- O container Home Assistant de laboratório observado está parado e pertence
  ao âmbito de laboratório/sysworkspace, distinto da VM operacional.

Não foram medidos bytes de diretórios ou espaço recuperável. O recibo usa null,
sem somar extents partilhados ou inferir recuperabilidade pelo nome/tamanho.
Fingerprints de filesystem ficam na evidência privada do projeto e exigem nova
verificação imediatamente antes de uma ação futura autorizada.

## VM e operação preservada

A VM `home-assistant-os-ethernet` estava desligada. O proprietário ligou Ethernet
e autorizou o arranque da VM existente. Confirmados carrier, bridge UP e domínio
running. A CLI oficial indicou Home Assistant 2026.12.2 na porta 80; o frontend
devolveu HTTP 200 e a API sem autenticação devolveu 401. Endereços ficam na
evidência privada; não se presume que um lease DHCP seja permanente.

Não houve alteração de XML, autostart, rede, firewall ou VPN pelo assistente.
Foi usada a configuração existente. A consulta operacional pela CLI da VM não
é um transporte para a pipeline: Matter/Recorder continuam a exigir as
interfaces restritas e credenciais autorizadas pelo manager. Não se abriu a
autenticação nem se extraíram dados ou tokens pela VM.

PostgreSQL, Home Assistant/Recorder/Matter, Airflow/Marquez, recolha E-REDES cloud,
originais OneDrive, identidades, backups e estado dlt permanecem protegidos.
Eliminação das integrações do anfitrião, se necessária após aceitação, usa as
fontes e um commit focado em sysworkspace. Ambientes/dados continuam do projeto.

## Condições para fechar a retirada

Há agora um [restauro PostgreSQL histórico real PASS](../../airflow/docs/backup-restoration-2026-12-14.json):
19 bases recuperadas e dados/sequências comparados num cluster descartável sem
rede/portas. O arquivo das 04:54 antecede as novas identidades/configurações;
não inclui a VM nem a totalidade dos ficheiros privados. Estas provas reduzem
o risco de recuperação, mas não concluem as condições abaixo.

1. Baseline e backup/restauro independentes, paridade e consumidores aceites.
2. Cutover com um único writer, recovery e rollback demonstrados, sem retoma PIF.
3. Independência do Git comum e revisão de locks, diferenças e dados ignorados.
4. Inventário atualizado por identidade, dependências, retenção e owner.
5. Aprovação da lista exata de remoção e de cada revogação, seguida de execução
   delimitada, recibos e certificação de ausência de dependências executáveis.

Zero ficheiros/volumes/branches eliminados e zero acessos revogados nesta etapa.

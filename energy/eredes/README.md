# E-REDES → OneDrive → ingestão nativa

Coletor cloud do projeto privado `home-infrastructure`/`casa-inteligente`. A extração usa runners Ubuntu alojados no GitHub e entrega
originais na **cloud OneDrive pessoal → Apps → Eredes**. O computador pode estar
desligado durante a recolha. O telefone serve apenas para login/CAPTCHA/MFA
quando a E-REDES os exigir.

## Fronteira de migração (13/12/2026)

O coletor e o seu scheduling permanecem no GitHub Actions/runner cloud, por
instrução expressa do proprietário. A branch `airflow` conserva o código público
existente; os defaults continuam `main` para os controladores e `dev` para o
coletor, impedindo execução nesta branch sem seleção administrativa explícita.
As fontes cloud operacionais não foram modificadas. A transição dos gates e da
recuperação de credenciais foi preparada e testada localmente; a ativação e o
trust OIDC continuam separados. Ver [transição cloud e rollback](docs/cloud-branch-transition.md).

A PIF está descontinuada. O código de handoff PIF não foi incorporado. A nova
arquitetura de ingestão está em `airflow/`: dlt arquiva os originais, revisões,
proveniência e linhas posicionais XLSX; dbt valida/documenta o arquivo. O Airflow
não recolhe dados do portal nem depende de um PC ligado para a recolha cloud.

São admitidos apenas os sete contratos existentes. A experiência manual de
potência mensal continua fora da ingestão autorizada. A cobertura desde 26/10,
semântica energética e comparação Excel/JSON não são desenvolvidas nesta migração.
Metadados originais `semantic_validation=PENDING_PIF` são preservados literalmente
como evidência, sem dependência executável ou declaração de validação semântica.

As evidências cloud em `docs/` descrevem os ensaios históricos em que foram
produzidas. Não demonstram deployment da nova ingestão nem paridade de produção.

A autonomia E-REDES é **condicionada**: cada lote tenta uma submissão normal de
login, sem importar um JWT temporário como credencial permanente. CAPTCHA/MFA
exige o titular. O JWT observado declarou 91 minutos; isso não prova duração
real da sessão nem frequência de intervenção humana. A recuperação real após
expiração continua por confirmar. A renovação Microsoft depois de expiração
natural já passou.

## Utilização pelo telemóvel

Abrir o [workflow de recolha](https://github.com/PedroMglo/home-infrastructure/actions/workflows/eredes-schedule.yml),
selecionar **Run workflow**, família `load_profile` ou `daily` e marcar
**ajuda_no_telemovel**. No resumo, seguir o link do coletor e o endereço privado.
Com Tailscale ativo, usar `eredes` e a password KeePass exclusiva do navegador
cloud; dentro do portal usar a conta E-REDES. Completar apenas a autenticação e
as validações de segurança. A automação escolhe instalação, períodos e exporta.

O endereço privado existe só durante esse job. Fechar o separador do telefone
não cancela a recolha. O navegador cloud fecha ao terminar; upload e verificação
continuam depois. Se o portal voltar ao login, um CAPTCHA concluído não basta
para provar sessão renovada. A página móvel distingue novo login, desafio e
confirmação da sessão. Ver [instruções completas](docs/phone-login.md).

## Arquitetura e responsabilidades

```mermaid
flowchart LR
  E[E-REDES · portal normal] --> C[Coletor · GitHub hosted runner]
  T[Titular · telefone + Tailscale] -->|login/CAPTCHA quando exigido| C
  C -->|Excel/JSON + SHA + manifestos| O[OneDrive · Apps/Eredes]
  O --> A[Airflow · ingestão dos originais]
  A --> L[dlt · arquivo incremental]
  L --> D[PostgreSQL acounting · schemas shadow]
  D --> B[dbt · validação do arquivo]
```

O coletor não acede ao PostgreSQL. A credencial renovável OneDrive da nova
ingestão requer volume dedicado, aprovação, menor privilégio e teste de renovação;
não reutilizar nem restaurar automaticamente a antiga credencial PIF. Runtime,
Connections, egress e promoção seguem os contratos nativos do manager.

## Agendamentos e períodos

Controladores em main: diagramas às 05:17 UTC e `daily` às 06:17 UTC. A primeira
execução natural `event=schedule` foi confirmada no [lançador 49024363081](https://github.com/PedroMglo/home-infrastructure/actions/runs/49024363081).
O filho 49024374478 tentou um login normal, recebeu HTTP 403 com CAPTCHA e
parou sem exportar. Isto comprova o disparo cloud, mas a extração agendada
ainda não passou. A exploração de 15 minutos está
desativada pelo incidente de autenticação; não se afirma frescor nessa cadência.

`rolling` pede meses que cobrem 30 dias; no primeiro dia do mês reconcilia meses
fechados na janela de 90 dias. `reconcile` permite pedi-los manualmente. Os
originais e revisões ficam preservados por SHA, sem overwrite silencioso. Não
se fez ainda prova de recuperação de uma correção energética real.

O início solicitado é 26/10/2026. A disponibilidade declarada atualmente pela
instalação começa em 03/11; o backfill parcial de outubro continua pendente.
Ausência não significa consumo zero. Unidades, qualidade, intervalos, DST e
comparação semântica Excel/JSON continuam fora do âmbito desta migração; nenhum
facto energético normalizado é publicado com base apenas nestes manifestos.

## Configuração, provas e manutenção

- [Operação, Secrets, OAuth, recuperação e custos](docs/operations.md).
- [Migração, contratos e critérios de transição](../../airflow/docs/migration-completion.md).
- [Investigação de APIs oficiais e alternativas](docs/investigation.md).
- [Evidência cloud histórica](docs/cloud-acceptance-2026-12-11.json).
- [Pedido técnico à E-REDES, ainda não enviado](docs/official-access-request.md).

Não foram criados recursos cloud pagos. Usam-se GitHub Pro e OneDrive existentes;
400–600 minutos/mês é uma estimativa inicial para dois lotes diários de poucos
minutos, sujeita à quota partilhada. Espera humana e ensaios aumentam o consumo.
O browser não fica ligado permanentemente.

Testes locais: `python3 -m unittest discover -s energy/eredes/tests -q` e
`ruff check energy/eredes`. Os testes dlt/dbt usam apenas fixtures sintéticas e contratos do manager. Código e evidências sanitizadas ficam no Git; ficheiros
energéticos, HARs, perfis, passwords e tokens ficam fora dele.

# E-REDES → OneDrive → PIF

Coletor do projeto privado `home-infrastructure`, consumidor PIF
`casa-inteligente`. A extração usa runners Ubuntu alojados no GitHub e entrega
originais na **cloud OneDrive pessoal → Apps → Eredes**. O computador pode estar
desligado durante a recolha. O telefone serve apenas para login/CAPTCHA/MFA
quando a E-REDES os exigir.

## Estado verificado em 12/12/2026

- Diagramas de novembro/dezembro em Excel e JSON e metadados foram capturados
  em cloud, incluindo execuções sem intervenção. Leituras Excel/JSON também
  foram capturadas após validação humana.
- Upload, download com SHA-256 e repetição sem escrita passaram. O inventário
  completo tem 24 originais/manifestações canónicas, um alias com equivalência
  comprovada e sete contratos de fonte conhecidos. Ver
  [inventário sanitizado](pif/evidence/manifest-inventory-after-daily-49028589728.json).
- O lote `daily` pede leituras Excel/JSON e captura metadados disponibilizados
  nessa navegação. O [lote final 49028589728](https://github.com/PedroMglo/home-infrastructure/actions/runs/49028589728)
  passou com três originais, readback SHA e repetição sem escrita, após CAPTCHA
  pessoal; seleção e exportações automáticas. **Potência mensal é uma experiência manual opt-in**, não
  requisito do lote diário nem contrato aprovado para ingestão PIF.
- A PIF 0.15.2 está operacional. O owner provisionou as duas refs, o processor
  `casa.eredes.original_contract@0.2.0`, a pipeline `energy.eredes.originals@1`
  e identidades scoped. O primeiro inventory/plan/run/replay está a cargo dele;
  provisionamento não prova ainda ingestão energética.
- Dois raw tables existentes foram preservados; o DBA aplicou quatro tabelas
  auxiliares/JSON e grants mínimos com identidade/certificado próprios. O schema
  curado e Tapo foram preservados.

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
  O --> P[PIF · quando o anfitrião está disponível]
  P --> D[PostgreSQL acounting · raw]
```

A PIF trata do parsing, ingestão, transformação e persistência. O processor da
casa só restringe contratos e preserva `semantic_validation=PENDING_PIF`.
JSON tem destino próprio; não se altera `import_files.file_type` para acomodar
metadados. O coletor não acede ao PostgreSQL. Credenciais Microsoft operacionais
PIF e configuração cifrada do coletor são separadas. A PIF é a única writer da
sua credencial de refresh; não restaurar o bootstrap antigo por cima dela.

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
comparação semântica Excel/JSON continuam pendentes de validação PIF; nenhum
facto energético normalizado é publicado com base apenas nestes manifestos.

## Configuração, provas e manutenção

- [Operação, Secrets, OAuth, recuperação e custos](docs/operations.md).
- [Pipeline, bindings, wheel pinned e handoff PIF](pif/README.md).
- [Investigação de APIs oficiais e alternativas](docs/investigation.md).
- [Evidência cloud histórica](docs/cloud-acceptance-2026-12-11.json) e
  [estado operacional atual](pif/evidence/operational-update-2026-12-12.json).
- [Pedido técnico à E-REDES, ainda não enviado](docs/official-access-request.md).

Não foram criados recursos cloud pagos. Usam-se GitHub Pro e OneDrive existentes;
400–600 minutos/mês é uma estimativa inicial para dois lotes diários de poucos
minutos, sujeita à quota partilhada. Espera humana e ensaios aumentam o consumo.
O browser não fica ligado permanentemente.

Testes locais: `python3 -m unittest discover -s energy/eredes/tests -q` e
`ruff check energy/eredes`. Sandbox/build/schema usam o CLI/contratos oficiais
PIF em ambiente isolado. Código e evidências sanitizadas ficam no Git; ficheiros
energéticos, HARs, perfis, passwords e tokens ficam fora dele.

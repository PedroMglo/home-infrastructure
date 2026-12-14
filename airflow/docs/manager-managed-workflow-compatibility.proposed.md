# Proposta de issue — workflow oficial e histórico Git

Estado: proposta para revisão do proprietário; não abriu um issue nem alterou
o manager. Owner de implementação: Airflow-Management. Não é um pedido de recurso
e não deve ser apresentado como Connection/Pool/Deployment Contract.

## Objetivo e contexto

Desbloquear a validação de fontes e o pedido Casa/production mantendo o workflow
gerido pelo manager e a análise de secrets obrigatória. O manager publicado em
`9b659f32badefa4c1075b0dd6256deb133d3b4db` exige igualdade byte a byte de
`.github/workflows/airflow.yml` com `templates/project/`.

O template usa checkout superficial e gitleaks-action com intervalo automático.
Há duas falhas verificadas, sem deteção de credenciais:

- PR Casa #39: o intervalo começava em `0a11c888…^`; é a raiz órfã e não tem pai.
  Fetch completo isoladamente não resolveu. O scanner oficial fixado sobre todo
  o histórico passou e o PR foi integrado com aprovação do proprietário.
- PR Casa #40: ao repor exatamente o template, o PR normal falhou no intervalo
  `f346d556…^..7736c10b…`, indisponível no checkout superficial. Os outros dois
  workflows de fontes/regressão passaram. Este PR não foi integrado.

O pedido nativo manager #229 foi criado pelo workflow Request Deployment, run
49378478999, para main `390046c4290db42a81957b98d6a8b6d2ad7076e3`. Rejeita
PRE-02 porque o workflow publicado nessa fonte difere do template. O workflow
verde de pedido não significa admissão: o resultado é INVALID.

## Abordagem proposta

Corrigir o template no manager, privilegiando o mecanismo mais simples:
checkout com histórico completo e CLI oficial Gitleaks com versão e SHA-256
fixados, analisando todo o histórico alcançável de HEAD, incluindo as raízes.
O padrão já foi executado com sucesso na CI completa Casa, sem novos serviços,
ferramentas próprias, suppressions ou credenciais de produção.

Distribuir a atualização pelo mecanismo oficial versionado de consumidores.
Definir a compatibilidade/transição dos consumidores já aprovados antes de
alterar a igualdade obrigatória; não bloquear silenciosamente deployments
existentes nem usar uma exceção do consumidor para desativar secrets scanning.
Não modificar o coletor cloud E-REDES, runtimes, aprovações ou regras de dados.

## Dependências, riscos e testes

- Requer owner do template/standard; não depende de acesso a dados ou secrets.
- Preservar permissões read-only e runners alojados sem acesso privilegiado.
- Hash de download incorreto, erro de scan ou secret sintético devem falhar CI.
- Testar PR normal, merge com duas raízes, primeiro commit órfão e push normal.
- Confirmar que os commits de ambos os pais são analisados; não limitar a
  análise ao first-parent de um merge que pode não conter o patch de negócio.
- Executar testes do manager, verificação do template/update e regressões de
  consumidores; demonstrar a transição por SHA e compatibilidade declarada.

## Critérios de aceitação e continuação

- Template oficial executa scans reais e completos nos quatro casos Git.
- Erros e deteções mantêm estado de falha; nenhum status PASS artificial.
- Consumidores existentes têm atualização/compatibilidade explícita.
- Casa consome a versão publicada sem modificar o ficheiro gerido; CI passa.
- Repetir Request Deployment Casa/production gera pedido válido; #229 é
  substituído pelo fluxo nativo, sem editar o marker/hash ou aprovar o inválido.
- Nenhuma concessão de recursos, entrega de secrets ou ativação por este issue.

Evidências: [Casa #39](https://github.com/PedroMglo/home-infrastructure/pull/39),
[Casa #40](https://github.com/PedroMglo/home-infrastructure/pull/40),
[falha template oficial](https://github.com/PedroMglo/home-infrastructure/actions/runs/49379045837),
[scan completo PASS](https://github.com/PedroMglo/home-infrastructure/actions/runs/49378061584),
[pedido nativo #229](https://github.com/PedroMglo/Airflow-Management/issues/229).

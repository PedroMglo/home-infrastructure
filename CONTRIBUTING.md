# Desenvolvimento e entrega

`airflow` é a branch de consolidação do projeto completo e a origem de deployment
da arquitetura de dados exigida pelo contrato atual do manager. `main` e `dev`
continuam preservadas durante a migração. Não mudar a branch do checkout ativo
nem fazer merge, rename, mudança da branch por defeito ou deployment implícitos.

Trabalhar num checkout separado, manter hooks e assinatura YubiKey e executar
`python3 ci.py` e Ruff antes de publicar. A CI valida as fontes e testes locais;
os gates de parsing, políticas, runtime, autorização e promoção pertencem ao
Airflow-Management. Nenhum teste estático constitui uma sandbox de código.

Todo o novo código de dados pertence a `airflow/`. A aplicação Home Assistant,
blueprints e ferramentas operacionais ficam fora desse bundle. Testes e docs
passam a acompanhar o projeto completo, incluindo numa futura `main`.
O CI deixa de exigir a antiga separação de testes exclusivamente em `dev`.

Pedidos ao manager usam os contratos individuais em `airflow/contracts/` e o
fluxo nativo. O manifesto não autoriza permissões. Qualquer issue de outro tipo
no manager exige revisão prévia do proprietário.

Não copiar dados privados, perfis, inventários de dispositivos, sessões, secrets,
backups ou discos de VM para esta branch. Não copiar os workflows cron/dispatch
antigos: os seus processos têm de passar a tasks Airflow e ser validados antes do
cutover. O histórico original permanece disponível pelas referências imutáveis
do inventário, sem reintroduzir consumidores PIF.

Mudanças no host pertencem ao sysworkspace; dependências e dados dos projetos
permanecem nos respetivos ambientes. A promoção futura está descrita em
[docs/succession.md](docs/succession.md). O antigo processo automático de promoção
parcial dev→main e release do HA Container não é publicado nesta branch.

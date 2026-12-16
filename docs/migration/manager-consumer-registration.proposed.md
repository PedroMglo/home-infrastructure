# Proposta de issue administrativo — onboarding DEV dos consumidores Casa

## Objetivo

Registar os cinco novos consumidores privados no Airflow-Management para permitir
a descoberta e validação dos contratos já publicados. Não implementar funcionalidades
do manager, conceder recursos, ativar DAGs ou promover produção neste pedido.

## Contexto e abordagem nativa

O bootstrap/CLI 1.1.2 gera consumidores mas não regista ownership, identidade read-only
de origem ou perfil administrativo. Request Deployment rejeita IDs não registados
antes de resolver a origem. A main publicada consultada é
`e4558a8c077fe7e5a30a840131d4ad55c5646286`.

Propor a alteração administrativa pelos ficheiros e PR/checks existentes do manager.
Primeira fase exclusivamente development / air-dev, sem manifestos enabled=true.
Preparar uma identidade de leitura de origem por repo e a referência de secret
necessária ao checkout nativo. Não copiar chaves humanas nem secrets para consumidores.

| Project ID | Repositório | SHA inicial publicado | Referência de origem proposta |
| --- | --- | --- | --- |
| home-telemetry | https://github.com/PedroMglo-Labs/home-telemetry | `99f6cd6f4178d34be3e4439e2394d6a592f13857` | `HOME_TELEMETRY_SOURCE_READ_KEY` |
| home-electricity | https://github.com/PedroMglo-Labs/home-electricity | `ad7c6a19e6b4656a7123ee77afacc85e64b1762d` | `HOME_ELECTRICITY_SOURCE_READ_KEY` |
| home-climate | https://github.com/PedroMglo-Labs/home-climate | `db4fba35a427b3b9c3184bb50d48a791d8d357df` | `HOME_CLIMATE_SOURCE_READ_KEY` |
| home-water | https://github.com/PedroMglo-Labs/home-water | `c47d856012a075b76042538cec57d0001de8388b` | `HOME_WATER_SOURCE_READ_KEY` |
| home-device-health | https://github.com/PedroMglo-Labs/home-device-health | `fc6b6d22cd109033341d701f1cea09ba5f98948b` | `HOME_DEVICE_HEALTH_SOURCE_READ_KEY` |

Os SHAs acima identificam a baseline já publicada; a descoberta posterior usa a
revisão imutável selecionada da branch registada, após os checks aplicáveis.

## Dependências, limites e riscos

- Os repos são privados no GitHub Free. O proprietário autorizou explicitamente a
  ausência de rulesets de PR/review, assinatura e bloqueio de force-push/apagamento.
  Não equivale a uma exceção automática aos gates do manager; avaliar e registar
  qualquer incompatibilidade de admissão sem fingir proteções existentes.
- Dez Connections e sete recursos worker/Pool estão pedidos nos formatos nativos
  dos consumidores. Processá-los depois pelo protocolo normal; este pedido não
  aprova nem entrega nenhum desses recursos.
- Runtime, estado/artefactos, secrets, rede e testes de dados continuam independentes.
- Não herdar aprovações Casa ou exceções administrativas antigas.
- Preservar os registos, dados e credenciais antigos até paridade/cutover/rollback.
- O coletor/runner E-REDES cloud permanece no repositório original.

## Testes e critérios de aceitação

- [ ] Registo revisto pelo administrador, com os cinco owners/repositórios e apenas DEV.
- [ ] Identidade de checkout privada read-only comprovada por repo, sem escrita no consumidor.
- [ ] O Request Deployment nativo reconhece cada ID e cria a proposta canónica pelo bot.
- [ ] A descoberta nativa lê os contratos e mantém aprovações/entrega separadas.
- [ ] Nenhum DAG é ativado por este registo; nenhum recurso é marcado VERIFIED sem prova.
- [ ] Gates do manager, CI, assinatura e merge protegido mantêm-se aplicáveis.
- [ ] Não alterar código de negócio, serviços ativos, dados ou o consumidor antigo.

## Estado da proposta

APPROVED_AND_OPENED. O proprietário aprovou a abertura em 16/12/2026.
Pedido publicado pelo conector GitHub:
https://github.com/PedroMglo/Airflow-Management/issues/355

A aprovação abrange apenas a abertura do pedido administrativo; não aprova
recursos, PRs de registo, deployment ou produção. Nenhum ficheiro do manager foi
modificado nesta sessão.

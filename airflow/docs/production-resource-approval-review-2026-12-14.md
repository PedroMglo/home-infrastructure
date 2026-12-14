# Revisão dos pedidos nativos Casa production

Fonte: main `80d97c553f1be35034083d994c266ae859797cc7`; manifesto aprovado no #235 e integrado pelo PR #236.
Este documento lista pedidos gerados pelo manager, verificados por hash; não concede permissões nem substitui issues/PRs nativos.

| Pedido | Tipo | Recurso | Fingerprint |
| --- | --- | --- | --- |
| [#245](https://github.com/PedroMglo/Airflow-Management/issues/245) | connection | casa_inteligente_eredes_dbt | `96d297d83e3d6b80dd75109a50cc1a74895d5625460da54334fedfaa8ee9e793` |
| [#246](https://github.com/PedroMglo/Airflow-Management/issues/246) | connection | casa_inteligente_eredes_raw | `15fcb6e642857ec704daa87419bc79808808f8cab3405e1aeee2e910d7407809` |
| [#247](https://github.com/PedroMglo/Airflow-Management/issues/247) | connection | casa_inteligente_legacy_iot_read | `f58db3f424147fc6f2e28eee25c745a6bbb616bf174c0d64ac491569619df3be` |
| [#248](https://github.com/PedroMglo/Airflow-Management/issues/248) | connection | casa_inteligente_postgres_dbt | `79d06e3cb0c015311a7c4fbed9b653ebd542fc4a9f14cf1137fb23a8b21f79be` |
| [#249](https://github.com/PedroMglo/Airflow-Management/issues/249) | connection | casa_inteligente_postgres_raw | `e2bf6b0bdb499c037b2f44dec83ae830d7aeb6b851a5b52822a9dd7d2552c4bb` |
| [#250](https://github.com/PedroMglo/Airflow-Management/issues/250) | connection | casa_inteligente_recorder_read | `8eecf33fa2545dfe091573a49e6cb171abcb841e4549f66d857970fe7147f017` |
| [#253](https://github.com/PedroMglo/Airflow-Management/issues/253) | runtime | casa-inteligente-py312-v2 | `dcd2933678956170bdf55b768aa9c825d1157e54462140154797de13a4c3a51b` |
| [#251](https://github.com/PedroMglo/Airflow-Management/issues/251) | resource | casa_inteligente_dlt | `f685f63e705c77b30647d118fbce909ee37552edb9b0c8398e78cf0aca8704ff` |
| [#252](https://github.com/PedroMglo/Airflow-Management/issues/252) | resource | casa_inteligente_worker | `9cdfb41946276cfadf65256375e75e97a7ed64e5fbb139acd64aad3555ca6296` |
| [#239](https://github.com/PedroMglo/Airflow-Management/issues/239) | access | casa_inteligente_artifacts | `26298b7f7009d3b46c5e1eb07a7af5411314ee303efaa429e7a1a43e376b55d7` |
| [#240](https://github.com/PedroMglo/Airflow-Management/issues/240) | access | casa_inteligente_graph | `b98bd906770f182610e4c10bd812fef8d1f18c5a935765865b1ca42eb6c84cb9` |
| [#241](https://github.com/PedroMglo/Airflow-Management/issues/241) | access | casa_inteligente_microsoft_login | `880e464c48b56dfd5d479089800bef312f88a50b7c241cb103e63f0d3e4aee2e` |
| [#242](https://github.com/PedroMglo/Airflow-Management/issues/242) | access | casa_inteligente_onedrive_auth | `d8ab9d42bd1554f214241867f18751cddf45e73ce50ec4c8c14715a8b185d92a` |
| [#243](https://github.com/PedroMglo/Airflow-Management/issues/243) | access | casa_inteligente_onedrive_download | `b9e057603bf6c7a36ce22ced114015a68ced1f06e61452065e19fa0b8d863420` |
| [#244](https://github.com/PedroMglo/Airflow-Management/issues/244) | access | casa_inteligente_state | `d8bc51b6256ef65183b988b0b26ba37445b89287749cc05ff797b7e0fc306f82` |

Os seis acessos PostgreSQL usam as roles de migração já preparadas, TLS verify-full e mTLS: duas origens somente leitura e quatro destinos raw/dbt. Não usar superusers.
Worker dedicado: 2 CPU, 2048 MiB, uma task concorrente; Pool dlt single-writer. Volumes PRD distintos para estado, artefactos e perfil OneDrive, sem transportar estado sintético ou o backend de conformance. HTTPS limitado aos três destinos Microsoft registados.

Pedido de exceção orjson independente: [#254](https://github.com/PedroMglo/Airflow-Management/issues/254), hash `a54a88b6c48f84873da0c59eded8d67c51eeea719a76821ab74f26340bd2fab9`, validade 20/12/2026. A exceção dos 31 matches da imagem, aprovada em âmbito pelo proprietário, será publicada e pedida separadamente pelo mesmo mecanismo após a integração da implementação #238.

Antes da primeira carga real: drenar/desativar o bundle Casa de conformance, retirar os seus acessos de negócio, rodar/entregar as credenciais PRD e testar a rejeição dos acessos anteriores. Preservar dados, backups, originais e referência sintética. Aprovação de recursos não comprova conectividade, runtime, qualidade, lineage ou paridade; estes têm de ser verificados no worker efetivo.

# Proposta PKI Telemetry DEV

Esta pasta é uma proposta declarativa; não contém contratos submetíveis, CSRs,
chaves, certificados, DSNs ou fingerprints físicos privados. Não é uma autorização
de emissão. A source air-dev 07358c0 e a release #8 permanecem inalteradas.

## Base verificada

O operador concluiu o lote PG #58 no run 50038207759: seis pedidos VERIFIED,
com base home_telemetry, owner NOLOGIN, raw/dbt LOGIN e dois CONNECT. Entregou
os bindings e recibos assinados em canal privado. A Casa confirmou os hashes
canónicos dos envelopes e a correspondência entre source, pedidos, roles, base,
ambiente, instância e estados PRE/POST. A Casa confirmou também as duas assinaturas, scope e freshness pela função
nativa verify no pin 16438ea, expected_revision 7361442 e ambiente dev, usando
a chave pública do emissor indicada pelo operador. A verificação usou a hora
real e preservou o limite nativo de duas horas. Não é um teste TCP, TLS ou de
admissão Airflow; a chave pública do emissor não é a CA de TLS.

proposal.json conserva apenas nomes canónicos e hashes opacos. Os payloads,
assinaturas e fingerprints da instância ficam no handoff privado do operador.
Os recibos têm limites de validade nativos: não os apresentar como admissão
atual sem renovar a verificação de freshness no momento do consumo.

## Preparação pelo fluxo existente

Usar, após revisão da autoridade, o mesmo repo privado home-telemetry com alias
hometelemetrypki e branch administrativa postgresql-pki/dev, independente de
main/air-dev. A origem é privada direta, sem airflow_deployment. Dois pedidos
security-operation v1, operation stage e action issue, devem referir
binding_kind connect e os grants raw-connect/dbt-connect do catálogo aprovado.
Apenas as duas roles LOGIN recebem identidade cliente. Não pedir certificado
para home_telemetry_owner NOLOGIN, nem para as origens legacy/Recorder.

O contrato nativo exige instance, environment, binding, catalog_sha256,
ca_sha256 e csr_sha256 reais. Não preencher hashes fictícios, nem copiar a
fingerprint física ou o binding de outro ambiente. A política central confirma
a instância DEV, o repo, os CONNECT geridos e o CN correspondente à role.

## Estado inicial preservado (antes do desbloqueio de 18/12)

A sessão do manager confirmou que a custódia e o histórico completo de
revogações/seriais da CA ainda não estão comprovados. A política do alias PKI
não foi integrada e não existe autorização de emissão. Por isso, não foram
criados contratos em requests/, branch administrativa ou pedido de descoberta.
Não criar/reconstruir índice, emitir, revogar ou instalar material nesta fase.

Após esses gates: preparar CSRs e chaves no local de custódia autorizado,
privadamente; rever catálogo/CA/CSR por hash; validar os dois contratos no pin
aprovado; publicar a proposta administrativa para revisão; seguir descoberta,
decisão e stage-security nativos. Distribuição, HBA/reload e testes TLS no worker
precisam da respetiva janela. O certificado não prova acesso às camadas raw/dbt:
grants de schema e o feed continuam fases separadas. Não reutilizar esta decisão
ou material DEV em PRD.

## Referências

- PG #58: https://github.com/PedroMglo/PostgresSQL-Manager/pull/58
- Contrato imutável: https://github.com/PedroMglo/PostgresSQL-Manager/blob/736144278dda1c21b1cdd11db9ae88f72e5589d8/contracts/v1/security-operation.schema.json
- Binding nativo: https://github.com/PedroMglo/PostgresSQL-Manager/blob/736144278dda1c21b1cdd11db9ae88f72e5589d8/src/postgres_manager/security/requests.py

## Desbloqueio confirmado pelo operador em 18/12

O operador PostgreSQL confirmou a custódia independente da recuperação e a
instalação da confiança da CA cliente dedicada Mesh DEV, com reload/readback
PASS. Certificado servidor, HBA, sockets e redes foram preservados; TCP ainda
rejeita clientes. Não foi reconstruído um ledger da CA histórica. Este registo
é coordenação do operador, não um teste TLS independente da Casa.

A Casa reviu o schema security-operation e security_binding no pin c599b7d:
issue exige csr_sha256 real; binding_kind connect exige CONNECT gerido,
role LOGIN, ambiente/instância e repo corretos. O fingerprint CA é o certificado
DER revisto pelo adapter, e o CSR é vinculado pelo hash do ficheiro. O tuple
privado continua repo home-telemetry, branch postgresql-pki/dev, alias
hometelemetrypki e prefixo requests/hometelemetrypki/, sem airflow_deployment.

O perfil privado antigo ainda se declara candidato sem confiança instalada;
não será usado como perfil efetivo por inferência. Aguardamos confirmação do
perfil/catálogo/autoridade atuais e do owner do passo CSR/key. Não criar hashes
fictícios ou publicar a proposta antes de ter os valores reais. A emissão,
distribuição, HBA/rota e provas negativas/positivas mantêm as decisões próprias.
Não há autorização de emissão ou entrega por esta atualização. Source073,
CONNECT provisionados e chaves existentes foram preservados.

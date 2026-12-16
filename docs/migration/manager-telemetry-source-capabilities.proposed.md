# Proposta administrativa — capacidades de origem de home-telemetry

Estado: APPROVED_AND_OPENED. O proprietário aprovou a abertura nesta sessão.
Pedido: https://github.com/PedroMglo/Airflow-Management/issues/357
Não altera o #355, não reabre o #21 e não concede recursos.

## Objetivo e contexto

Qualificar/habilitar no fluxo existente as capacidades estritamente necessárias
à aquisição Matter e Tapo do consumidor home-telemetry. O #355 trata apenas o
registo DEV e checkout privado. O #21 já implementou a generalização de providers;
o seu encerramento documenta que apenas PostgreSQL ficou habilitado. A política
main resource-authority.json, blob 27eef5b425fbe962fe0ed5ff6462e5907d823be1,
continua a permitir apenas postgres. Não pedir nova framework ou refazer o #21.

## Abordagem administrativa, dependências e limites

1. Rever com o owner da origem a interface de leitura Matter existente. Preferir
   API pública que exponha efetivamente o envelope necessário. Se não existir,
   qualificar o provider SSH oficial para executar exclusivamente o leitor existente,
   com forced command, identidade dedicada, host key verificada, timeout/bytes
   limitados, sem forwarding/PTY/shell geral, Docker socket, libvirt ou mount HA.
   A sessão do consumidor mantém a lógica de negócio; o manager gere capacidade,
   política de extras, runtime, referência de secret e rede autorizada.
2. Para Tapo 0.13.0, definir o mecanismo oficial de Secrets Backend/Connection
   compatível com a biblioteca já portada. Não existe premissa de provider Tapo
   oficial. Não inventar Hook, usar conn_type postgres fictício, pôr credenciais
   em Params/XCom ou alegar que a credencial da conta é read-only.
3. Publicar a decisão administrativa e os campos de contrato nativo utilizáveis,
   incluindo o caso em que não existe teste de Hook suficiente. A ausência de
   teste fica UNSUPPORTED/PENDING, nunca VERIFIED. Só depois submeter os pedidos
   individuais de Connection/rede/secret pelo lifecycle existente.
4. Confirmar versões/locks e capacidade no worker efetivo e rever a política de
   extras/credenciais sem instalação no parsing ou nas tasks. Não habilitar
   providers sem utilização demonstrada, nem aumentar privilégios da origem.

Dependências: #355, capacidade implementada no #21, contratos v1, isolamento
worker, controlo de rede e owner da origem HA/Tapo. Não altera protocolos ou
serviços HA durante a análise. A instalação/provisão real requer os gates normais.

## Riscos

Desbloquear SSH geral/VM; confundir API HA com atributos Matter não expostos;
secrets de conta Tapo com capacidades de controlo; extrações sem limites; resolver
um segredo pelo mecanismo errado; verificação em runtime diferente do aprovado;
repetir uma recolha real como teste de conectividade; expor payloads em logs/lineage.

## Testes e critérios de aceitação

- [ ] Decisão identifica interface real Matter, mecanismo de secrets Tapo e contratos
      nativos, ou bloqueio explícito com a evidência que falta.
- [ ] Capacidade/tipo instalado e autorização administrativa distinguidos; manifesto
      do consumidor não instala providers nem concede privilégios.
- [ ] Worker/runtime, host keys/TLS, identidade e egress restritos comprovados em DEV.
- [ ] Testes positivos e negativos proporcionais, sem comandos de controlo nos sensores.
- [ ] Sem teste apropriado não se marca VERIFIED.
- [ ] Nenhum dado/secrets/grants Casa herdado; nenhum deployment ou DAG ativado por este issue.
- [ ] Nenhum serviço, scheduler, runner, registry de drivers ou framework paralelo criado.
- [ ] Coletor E-REDES cloud e serviços HA/Recorder/Matter preservados.

Esta proposta pede análise e habilitação administrativa do mecanismo existente,
não autorização antecipada de Connection, rede, credenciais, produção ou alteração
operacional da VM. Implementação do manager pertence à sessão respetiva.

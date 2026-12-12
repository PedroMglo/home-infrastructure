# IoT doméstico no PostgreSQL

O Home Assistant continua a manter o próprio Recorder e o painel Histórico.
O IoT lê uma projeção autorizada do Recorder e consulta o cache do Matter
Server por uma chamada de leitura. As duas origens alimentam o mesmo modelo
canónico. O agendamento corre num timer de utilizador versionado em
sysworkspace. O PIF foi usado na prova histórica anterior e as ligações
locais dessa prova foram desativadas no encerramento do legacy.

## Granularidade e relações

```mermaid
erDiagram
    LOCATION ||--o{ LOCATION : contains
    DEVICE_MODEL ||--o{ DEVICE : describes
    DEVICE ||--o{ DEVICE_IDENTIFIER : identifies
    DEVICE ||--o{ DEVICE_LOCATION_HISTORY : occupied
    LOCATION ||--o{ DEVICE_LOCATION_HISTORY : locates
    DEVICE ||--o{ DEVICE_PROPERTY : configures
    DEVICE_PROPERTY ||--o{ DEVICE_CONFIG_HISTORY : versions
    DEVICE ||--o{ CHANNEL : exposes
    METRIC_TYPE ||--o{ CHANNEL : classifies
    SOURCE ||--o{ SOURCE_ADDRESS : identifies
    SOURCE_ADDRESS ||--o{ CHANNEL_SOURCE : binds
    CHANNEL ||--o{ CHANNEL_SOURCE : maps
    CHANNEL_SOURCE ||--o{ CHANNEL_CAPABILITY : declares
    CHANNEL_SOURCE ||--o{ OBSERVATION : provides
    INGESTION_RUN ||--o{ RAW_RECORD : captures
    RAW_RECORD ||--o{ OBSERVATION : supports
    RAW_RECORD ||--o{ RAW_REVISION : preserves
```

| Objeto | Granularidade |
|---|---|
| `iot_raw.sources`, `ingestion_runs`, `checkpoints` | Instância de origem, tentativa de recolha e posição confirmada por processo |
| `iot_raw.records` | Um estado HA, uma revisão de agregado HA ou uma amostra Matter por nó e instante de consulta |
| `iot_raw.home_assistant_events`, `matter_snapshots` | Projeções do armazenamento raw comum |
| `iot_raw.record_revisions` | Payload anterior quando a versão do trigger e a leitura posterior diferem no último reporte |
| `iot_raw.transformation_errors` | Erro por registo raw e endereço técnico |
| `iot.locations`, `device_models`, `devices`, `device_identifiers` | Local hierárquico, modelo, unidade física e identificador por autoridade |
| `iot.device_location_history`, `device_properties`, `device_config_history` | Local e configuração válidos em períodos semiabertos |
| `iot.metric_types`, `channels` | Semântica da medição e canal lógico do equipamento |
| `iot.source_addresses`, `channel_sources`, `channel_capabilities` | Endereço técnico, associação temporal e capacidades anunciadas |
| `iot.observations` | Um valor tipado por registo raw e associação de origem |
| `iot.observation_aggregates` | Um valor agregado por métrica, associação histórica, tipo de estatística e intervalo |

O identificador interno representa a unidade física. Números de série
confirmados e identidades do registo HA são evidência adicional. Um dispositivo
pode manter o mesmo identificador interno depois de mudar de localização ou
endereço. Os dois T300 com o mesmo nome têm identificadores internos distintos.
As localizações sem evidência ficaram a NULL e a primeira observação conhecida
delimita a localização inicial dos sensores ambientais. Data de instalação e
data de desativação são preenchidas apenas quando confirmadas.

A tomada P110 usa a integração local TP-Link Smart Home do Home Assistant. O
inventário privado associa o endereço MAC verificado ao equipamento existente e
os identificadores das entidades do Home Assistant aos canais. A integração
fornece relé, potência ativa, tensão, corrente, totais acumulados do dia e do mês,
nível ordinal de sinal, sobrecarga e estado da ligação ao serviço do fabricante.
O estado da ligação ao serviço do fabricante é independente da disponibilidade
da tomada na rede local. Os valores de energia do dia e do mês sobrepõem-se e têm
códigos de métrica distintos. As views de consumo por diferenças de contadores
utilizam apenas as séries acumuladas ao longo da vida do equipamento. Os dois
totais da P110 podem ser consultados em `iot_analytics.v_device_current_state`.

As exclusões GiST sobre intervalos nativos garantem períodos sem sobreposição
por associação técnica, canal canónico, localização, propriedade e capacidade.
Uma associação já usada mantém a sua semântica e permite fechar a validade
depois das observações já atribuídas. Firmware e comportamento de arranque
entram no histórico de configuração com referência ao registo de origem.

## Medições, qualidade e tempo

| Família | Unidade e regra |
|---|---|
| Temperatura e humidade | °C e %. Matter usa fator 0,01 e HA entrega os valores convertidos |
| Fuga, relé e disponibilidade | Booleano, com `false` válido. A disponibilidade usa o indicador explícito do Matter |
| Tensão, corrente, potência | V, A e W. Matter usa fator 0,001 e a potência conserva o sinal |
| Energia | kWh exato em `numeric`. Matter usa fator 0,000001 para mWh. Importação e exportação têm canais próprios |
| Reinícios e tempo ligado | Contador de reinícios e segundos de uptime |
| Bateria e sinal | Catálogo preparado para % e dBm. Canais dependem de a fonte os expor |
| Atualização e arranque | Texto com precedência HA quando ambas as origens existem. A fase numérica Matter fica rastreável |

Uma observação válida tem um único valor compatível com a métrica. Estados
`unknown`, `unavailable` e `invalid` têm os três valores a NULL e retêm o
conteúdo original. Zero e false permanecem valores normais. Conversões que
falham produzem um registo de qualidade com detalhe.

`observed_at` é o tempo absoluto do evento HA ou o instante da consulta
Matter. `source_event_at` conserva o tempo do evento HA quando existe.
`measured_at` fica NULL para estas fontes enquanto o sensor não der uma hora
de medição verificável. `ingested_at` vem da base. Os campos do relógio interno
de energia permanecem em `source_clock` e no payload. Os períodos absolutos
de energia ficam NULL enquanto a origem só fornecer o relógio interno.

## Recolha e reconciliação

O timer consulta o Recorder a cada minuto e recolhe um snapshot Matter em
intervalos de pelo menos cinco minutos. O HA tem precedência para os canais
equivalentes. O Matter é canónico nas métricas que o HA não disponibiliza.
Os dois payloads continuam consultáveis. A captura Matter inclui os atributos
autorizados de medição, identificação, capacidade e diagnóstico. Credenciais
operacionais Matter e dados de rede ficam fora da captura.

O adaptador do Recorder usa vistas de leitura. O parser Matter usa apenas
`GET_NODES` através do cliente que o Core já tem instalado. O poll verifica
a identidade atual do registo HA e o Matter verifica o número de série das
unidades identificadas. Uma identidade diferente requer revisão dos
mapeamentos e deixa os dados de origem disponíveis para reprocessamento.

A chave raw é (origem, tipo, identificador do evento). No HA, as origens
SQLite e PostgreSQL têm prefixos diferentes e os estados negativos do painel
correspondem ao arquivo SQLite já migrado. Dois eventos com o mesmo valor
continuam separados. A chave técnica é única por binding e payload. Amostras
recolhidas por snapshot têm como identidade o nó e o instante da captura.
Repetir um snapshot idêntico com o mesmo instante devolve zero inserções.

O watermark é o maior ID observado. Uma pesquisa anti-join reconcilia a
janela retida inteira a cada poll para capturar commits tardios abaixo
desse ID. Em caso de interrupção, a próxima execução relê essa janela.
O serviço pausa a leitura do Recorder se o watermark regredir e sinaliza uma
possível lacuna após nove dias sem reconciliação, antes da retenção habitual de dez dias.
Uma purga fora desse intervalo pode exigir recuperar um backup. O Matter
fornece o último valor conhecido e as alterações entre duas amostras podem
ficar invisíveis. Eventos do Recorder preservam as alterações que chegam ao HA.

`iot_raw.recorder_restart_windows` identifica janelas de recuperação a partir
das sessões do Recorder. Num encerramento normal, a janela começa na hora de
fim da sessão. Após um encerramento abrupto, começa no último estado IoT já
arquivado na sessão, ou no seu início se só houver a hora de arranque. Ambos os
casos de encerramento abrupto são assinalados como estimados. A janela termina
no arranque seguinte. Serve para orientar a pesquisa de histórico, sem implicar
uma perda de dados nem detetar falhas de rede sem reinício. A importação da Tapo
depende de uma fonte de histórico aprovada.
[Pedido de acesso na PIF](https://github.com/PedroMglo/PIF/issues/29)

O histórico local dos T310/T315 fornece médias de 15 minutos e o timestamp da
fonte indica o início do intervalo em UTC. Em cada intervalo completo, guardar
um registo raw de `kind='statistic'` com o payload original e chave estável por
sensor, início e resolução. Associar-lhe uma média de temperatura e uma de
humidade nos canais físicos existentes, através de mapeamentos históricos
próprios. Usar `statistic='mean'`, `period_start=recorded_at` e
`period_end=recorded_at + interval '15 minutes'`. Confirmar a semântica e as
unidades do payload real antes de transformar.
[Semântica do registo T310/T315](https://docs.rs/tapo/latest/tapo/responses/struct.TemperatureHumidityRecord.html)

`iot_analytics.v_observation_aggregates` expõe as médias com a resolução e a
origem. As consultas de estado atual e as séries ponderadas em direto leem
`iot.observations`. Uma média que abranja só parcialmente uma janela de falha
continua a representar o intervalo inteiro. O replay deve preservar o payload
original e declarar essa cobertura parcial, sem recortar ou interpolar a média.

O replay local usa `casa_tapo_pif_windows` para ler a view de intervalos e
`casa_tapo_pif_raw` para inserir dados na receção `iot_raw.tapo_history_receipts`
e no ledger de entregas `public.pif_append_receipts`. O destino PIF usa o
dataset `iot.tapo-history.raw`, chave `id` e `append` com `require_identical`.
Aplicar primeiro `deploy/sql/append_target/001_append_receipts.sql` da PIF e
depois `11_tapo_history_reception.sql`. Os roles são criados sem login até à
emissão privada das credenciais do ensaio. A transformação canónica lê a
receção a partir de uma identidade do consumidor. As referências de ligação e
os certificados do ensaio são fornecidos no handoff privado.

A migração `12_tapo_history_reconciliation.sql`, validada em PostgreSQL DEV,
distingue recibos de cobertura, médias admissíveis, médias com sobreposição
de dados em direto e linhas que ainda só podem ficar em raw. A projeção
`iot_analytics.v_tapo_history_gap_means` dá precedência aos pontos válidos em
direto, inclusive quando chegam depois da importação da média. A média original
continua auditável. Só se promovem médias T310/T315 com unidade confirmada e
intervalo completo dentro de uma paragem com limites conhecidos. Eventos T300,
potência e energia P110 ficam na camada raw, com a resolução e a origem
preservadas. A cobertura `empty` nunca cria um zero ou um estado seco.

O âmbito da P110 está concluído com a recolha em direto e a recuperação
automática de potência a cinco minutos e de energia horária em Wh inteiros.
A comparação com uma exportação da app confirmou a potência e expôs a precisão
sub-Wh que a interface local perde na energia. Os zeros recebidos ficam
preservados. A retenção máxima efetiva continua por determinar e é uma
limitação aceite deste âmbito. Os ficheiros da app são referência de validação.

### Contadores de energia antes e depois de uma paragem

`15_energy_outage_balances.sql` disponibiliza
`iot_analytics.v_energy_outage_balances`. Por janela do Recorder e canal,
procura uma leitura válida de contador de cada lado, da mesma fonte e do mesmo
mapeamento. Dá prioridade a pares utilizáveis e ao menor intervalo entre as
leituras. A fonte canónica desempata pares de duração igual. Os contadores de
energia importada e exportada permanecem em canais distintos.

O resultado mantém a janela candidata e as horas reais das duas leituras.
`observed_difference` é a diferença acumulada entre essas leituras e pode
abranger tempo adicional à janela. Um zero significa que as duas leituras
eram iguais. Se faltarem leituras válidas, houver uma descida de contador ou
duas leituras válidas no mesmo instante, a diferença fica a NULL.
`had_unavailable_readings` assinala estados indisponíveis, desconhecidos ou
inválidos entre as leituras válidas. A diferença continua a ser uma comparação
dos extremos. Um reinício sem descida observável continua possível. A vista destina-se a inspecionar cada
paragem. Os seus intervalos podem sobrepor-se, pelo que a análise horária e
diária continua a usar as séries em direto e as regras de agregação próprias.

Na P410M, `17_p410m_hourly_history.sql` disponibiliza as horas completas do
histórico local por direção, associadas aos canais de energia por intervalo
do equipamento. A vista conserva a ligação ao recibo, o valor original em Wh
inteiros e a conversão para kWh. Os zeros recebidos ficam distintos dos valores
em falta. A consulta é independente dos saldos de contadores e das observações
em direto. Somar as duas séries pode contar a mesma energia duas vezes.

O conector candidato devolveu duas séries, `data` para importação e
`charge_data` para exportação. A comparação de uma hora fechada confirmou a
importação ao Wh inteiro. A exportação observada foi zero. A retenção máxima
e a exportação positiva ainda carecem de prova real. O agendamento de produção
depende do runtime e da ligação P410M aprovados pelo mantenedor. As exportações
da app são usadas apenas como referência pontual de validação.
[Pedido da capacidade local na PIF](https://github.com/PedroMglo/PIF/issues/38)

```sql
SELECT period_start, period_end, metric_code, energy_wh, energy_kwh, source_quality
FROM iot_analytics.v_p410m_hourly_history
ORDER BY period_start, metric_code;
```

```sql
SELECT candidate_window, start_is_estimated, metric_code, source_code,
       previous_at, next_at, had_unavailable_readings, balance_quality, observed_delta_kwh
FROM iot_analytics.v_energy_outage_balances
WHERE device_id = (SELECT id FROM iot.devices WHERE inventory_key = 'p410m')
ORDER BY resumed_run_id, metric_code;
```

Para preparar uma execução isolada em DEV, produzir o recibo da janela com a
leitura autenticada da PIF e escolher uma janela desse recibo. O caller usa o
controlo SQLite DEV existente, valida as refs ativas e preserva as janelas
constantes do recibo privado de ensaios aceites. `pif --local sql execute` usa
o plano SQL remoto, pelo que a sessão DEV embebida recebe o recibo já aprovado
em vez de executar SQL à margem do catálogo. O exemplo apenas produz um plano.

```sh
"$PIF_DEV_PYTHON" iot/tapo_replay.py \
  --window-receipt "$APPROVED_WINDOW_RECEIPT" --accepted-windows "$ACCEPTED_WINDOW_RECEIPT" \
  --window-id "$WINDOW_ID" --source-ref "$APPROVED_SOURCE_REF" --metric humidity \
  --max-records 1000 --max-bytes 1048576 --timeout-seconds 60 --page-size 20 --max-pages 20
```

`--submit` admite uma única execução efémera com chave estável por janela,
origem e métricas. A candidata DEV não ativa agendamento. O ensaio real já
aceite cobriu uma janela de 11 segundos com 15 recibos e zero medições. Os
testes de reconciliação com médias usam fixtures isoladas.

### Recuperação automática

`tapo_recovery.py` executa um ciclo. Em produção, consulta as novas janelas por
SQL READ na API PIF. Em DEV, aceita um recibo privado de leitura já concluída.
O diário SQLite do consumidor guarda o checkpoint da descoberta, os pedidos
por janela/origem, as chaves de idempotência e os IDs dos runs PIF. O caller
persiste a tentativa antes da admissão, reutiliza a chave se perder a resposta
e usa `run retry` para o mesmo run quando a PIF permite uma nova tentativa.
Cada consulta SQL em leitura usa uma chave nova, conforme o contrato da PIF.
Se essa consulta falhar, o ciclo pode continuar a acompanhar os runs já no diário.
As falhas de reconciliação repetem só essa etapa. Uma falha em qualquer fase
fica no diário depois de atingir o limite. Após um encerramento abrupto, o
histórico é procurado automaticamente na janela estimada e guardado em raw.
As médias aguardam confirmação dos limites para entrar no modelo canónico.
Janelas que só em parte coincidem com um ensaio anterior ficam para revisão.

`14_recorder_reviewed_windows.sql` permite ao operador registar um intervalo
interior comprovado após um encerramento abrupto. A revisão identifica ambas as
sessões do Recorder, mantém a evidência e só é usada quando continua contida na
janela original. O caller reaproveita os resultados recebidos para reconciliar
os dados na janela confirmada. Para rever um arranque anterior ao checkpoint
atual, executar um ciclo com `--recheck-window ID`. O role PIF continua a ler
apenas a view. Os limites fora da janela confirmada continuam incertos.

`16_tapo_connectivity_windows.sql` deteta interrupções de telemetria enquanto
o Recorder continua na mesma sessão. Só fecha uma janela por dispositivo
quando um canal de referência passa de válido a indisponível e regressa a
válido. O início é o primeiro estado de indisponibilidade observado. Um
período sem mudanças ou uma falha que impeça o Recorder de gravar estes
estados fica sem evidência suficiente. Uma janela que atravesse um reinício
continua a ser tratada pelo fluxo de reinícios.

Para ligar o replay a estas janelas usar a ref de leitura aprovada
`ref:iot.tapo-history.connectivity-windows.v1` no perfil `sql_reader` e
configurar `connectivity_sources` como mapa de `inventory_key` para a ref
Tapo já autorizada de cada equipamento. O cursor `connectivity_window`
no diário é independente. Só a origem do equipamento afetado é consultada.
Médias de 15 minutos só entram na vista canónica quando o intervalo completo
cabe na janela do próprio dispositivo e não há observação válida em direto.
Para reverter só este fluxo, coordenar a remoção da ref do perfil e da
configuração privada do caller, preservando o diário e a migração instalada.

A configuração privada contém `sources` como mapa de ref aprovada para lista
de métricas, `limits` com os cinco budgets Tapo, `max_attempts`, `poll_seconds`
e `jobs_per_tick`. `first_window` é opcional e define o checkpoint apenas ao
criar o diário. Conservar o diário e o recibo de janelas já ensaiadas durante as
atualizações. A perda do diário exige conferir os runs e recibos PIF antes de
retomar. A retenção da view do Recorder também limita a descoberta de janelas
antigas que nunca tenham sido incorporadas no diário.

O reconciliador `reconcile_tapo.py` usa o role IoT já existente para promover
médias elegíveis. O recibo de cobertura continua em raw e distingue vazio,
parcial, completo e fora da retenção. O sucesso do run confirma a entrega,
sem garantir que uma janela inteira foi recuperada. A precedência das médias
em `v_tapo_history_gap_means` é reavaliada quando chega um valor em direto.

Antes de instalar um agendamento, obter do mantenedor PIF o handoff do runtime
de produção aprovado e disponível, o principal de serviço e as refs ativadas
para o projeto. O ficheiro privado `--approval` confirma `production_approved`,
`deployment_performed`, `project`, `endpoint`, `image_digest`, `connection_refs`
e `token_files` com caminhos privados distintos para `sql_reader` e `runner`.
O leitor vê só a ref das janelas. O runner submete e acompanha os runs com
as refs Tapo e raw. Cada chamada carrega o token do próprio ficheiro.
O caller só admite runs com `--dispatch` e com o reconciliador configurado.
Durante uma pausa da API PIF, o caller mantém o checkpoint e adia a descoberta
e a admissão de trabalhos. Pode reconciliar entregas previamente confirmadas.
A instalação do timer e a sua ativação seguem o repositório sysworkspace.

`13_tapo_history_production_access.sql` aplica os grants dos roles dedicados de
produção, inicialmente sem login. A emissão privada de credenciais autentica
cada role com o seu certificado TLS e SCRAM. Os certificados e passfiles da
leitura e da escrita têm diretórios distintos para montar separadamente na API
e no worker quando o operador aprovar a topologia do runtime.

Para reverter uma ativação, parar primeiro o timer de replay e conservar o
diário, os recibos e as médias já armazenadas. Conferir os runs em execução no
controlo PIF antes de desativar as refs de serviço. A reconciliação e o replay
usam cursores próprios. O Recorder e o temporizador de recolha em direto podem
continuar a funcionar durante a reversão.

A conta de serviço Linux usa o acesso Docker e libvirt que a estação já
tinha. O arranque do psql autentica por peer no container e muda a identidade
da sessão para `casa_iot_runtime`, um role PostgreSQL sem login. As vistas
restringem a leitura do Recorder. O role recebe escrita sobre os objetos
IoT necessários e o serviço não guarda DSN ou palavra-passe.

## Consultas

```sql
SELECT device_name, metric_code, observed_at, quality, value_numeric,
       last_valid_at, last_valid_numeric
FROM iot_analytics.v_device_current_state
ORDER BY device_name, metric_code;

SELECT room, local_day, metric_code, time_weighted_mean, sensor_seconds
FROM iot_analytics.v_room_daily_environment
ORDER BY local_day DESC, room;

SELECT local_day, energy_kwh, unallocated_kwh, discontinuities
FROM iot_analytics.v_energy_consumption_daily
WHERE metric_code = 'energy_imported_total' ORDER BY local_day;

SELECT * FROM iot_analytics.v_ingestion_health;
```

As médias ambientais ponderam pelo tempo até ao ponto seguinte. A qualidade
inválida interrompe o segmento e o cálculo cobre no máximo duas horas por
medição. O relatório expõe segundos de cobertura. Os pontos de orvalho e a
humidade absoluta emparelham cada temperatura com a última humidade válida do
mesmo aparelho e local, com atraso máximo de dez minutos. A aproximação de
Magnus usa a água como referência e mantém a hora da amostra emparelhada.
[Coeficientes e intervalo de aplicação](https://www.silabs.com/documents/public/application-notes/AN607.pdf#page=26)

A energia usa diferenças entre pares válidos do mesmo canal e associação.
Quedas do contador, regressões, horas ambíguas, mudanças de origem, estados
inválidos e lacunas de mais de uma hora ficam marcados. Diferenças válidas
que cruzam um limite de agregação ficam em `unallocated_kwh`. As horas UTC
continuam distintas mesmo quando têm a mesma hora civil na mudança de hora.
Os dias usam limites em Europe/Lisbon. Para comparar E-Redes, usar intervalos
absolutos equivalentes e alinhar a direção da energia. A série E-Redes
comparável ainda não está disponível nesta base, por isso a distribuição
total da casa ficou sem view.

As sessões mostram a transição do relé e evidência de potência acima de 2 W,
com total de amostras e pico observado. Não há atribuição confirmada da
humidade ambiente à tomada nem medição de água removida. A eficiência
ambiental ficou sem view.

Os índices B-tree cobrem as relações e as consultas por canal e tempo,
incluindo índice parcial do último valor válido. O volume atual não justifica
partições ou BRIN. A decisão deve ser revista com a distribuição física e
planos de consulta depois de crescer a retenção.

## Operação e recuperação

O serviço usa `iot/run.py` e `iot/matter_snapshot.py`, instalados em
`home-infrastructure/.state/iot-runtime`. A configuração da instância
e o inventário privado ficam em `home-infrastructure/.private/iot`.
As unidades `casa-iot.timer` e `casa-iot.service` são geridas por
sysworkspace. O timer retoma após reinício do gestor do utilizador. A VM e
o PostgreSQL precisam de estar disponíveis para a recolha.

```sh
systemctl --user list-timers casa-iot.timer
journalctl --user -u casa-iot.service -n 30
systemctl --user start casa-iot.service
```

Para acrescentar um dispositivo, rever o modelo declarado, a identidade física,
os atributos expostos e a localização com evidência. Criar os canais lógicos,
definir a unidade e a conversão, e associar o endereço técnico. Se houver novo
emparelhamento, fechar a validade antiga e abrir outra no canal existente
só depois de verificar que é a mesma unidade física. Um contador com a
associação nova começa uma nova série de deltas. Para editar firmware ou
localização, registar a data de efeito e manter o intervalo anterior.

A sequência de instalação é 01 a 04, seguida de `08_metered_plug_metrics.sql`
para instalar as métricas adicionais antes de carregar o inventário, de
`09_recorder_restart_windows.sql` para expor os intervalos entre sessões e de
`10_observation_aggregates.sql` para instalar o destino canónico das médias históricas.
Os ficheiros 05 a 07 são o procedimento histórico de migração. O backfill importou estados do modelo antigo,
estatísticas SQLite dos dispositivos e versões dos agregados do Recorder.
O cutover serializou a última captura com o Recorder e removeu apenas o
trigger antigo do projeto. Antes da eliminação, ficou comprovada uma execução
posterior pelo novo timer e foram preservadas as variantes de último reporte.

Os dumps em `home-infrastructure/.private/iot/recovery` e os originais
SQLite em `home-infrastructure/.private/recorder` ficam fora do runtime.
A política desta migração é conservar o dump congelado, os SHA-256 e a
reconciliação até revisão explícita de retenção. O ensaio de recuperação corre
num container temporário PostgreSQL isolado, sem rede e com volume em memória.
Usar `pg_restore --exit-on-error --no-owner --no-acl` no destino isolado,
verificar contagens e ordem temporal, e preparar um plano de retorno antes de
recriar qualquer objeto em produção. Uma restauração integral do Recorder
exige a estratégia própria do Home Assistant.

O Recorder e o painel continuam sujeitos à retenção do Home Assistant. O
histórico canónico fica no PostgreSQL independentemente dessa retenção.

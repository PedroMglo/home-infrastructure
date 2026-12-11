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

O identificador interno representa a unidade física. Números de série
confirmados e identidades do registo HA são evidência adicional. Um dispositivo
pode manter o mesmo identificador interno depois de mudar de localização ou
endereço. Os dois T300 com o mesmo nome têm identificadores internos distintos.
O P110 está no inventário com zero canais observados. As localizações sem
evidência ficaram a NULL e a primeira observação conhecida delimita a
localização inicial dos sensores ambientais. Data de instalação e data de
desativação são preenchidas apenas quando confirmadas.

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

A sequência de instalação é 01 a 04. Os ficheiros 05 a 07 são o procedimento
histórico de migração. O backfill importou estados do modelo antigo,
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

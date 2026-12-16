# Receipts Tapo — revisão estática das duas dependências restantes

Âmbito: análise dos modelos atuais e históricos de P410M em home-electricity,
revisão 57665aca, e das fontes Telemetry publicadas em a65469b. Não implementa
ou autoriza uma interface, transporte, aquisição, grants ou execução. O código
em admissão permanece estável. Não acrescentar capacidades E-REDES.

## Necessidade efetiva do consumidor

Os modelos iot_p410m_hourly_history e legacy_iot_p410m_hourly_history leem apenas
`id` e os seguintes caminhos do `record`:

| Campo | Utilização existente |
|---|---|
| device_key | Junção ao inventário autorizado |
| model, kind, unit | Seleção P410M / interval / Wh |
| metric | energy_import/energy_export e escolha do campo nativo |
| observed_at, end_at | Validade de timestamptz UTC e intervalo horário |
| resolution_seconds | Comparação JSON exata com 3600 |
| value | Número ou JSON null; precisão numeric, integralidade e sinal |
| source_payload.native_value | Igualdade JSON com value |
| source_payload.field | data para import ou charge_data para export |

Não há uma necessidade declarada de publicar o resto de source_payload. Não
copiar respostas arbitrárias, payloads originais, endereços de rede, credenciais
ou campos adicionais para refs apenas para manter o formato original.
`id` e device_key continuam dados sujeitos a âmbito e acesso autorizado; uma
projeção mínima não equivale a anonimização.

## Fronteiras e semântica a preservar

- Manter o recibo original e a evidência completos apenas no produtor autorizado.
  A retirada ou minimização de uma interface não elimina o histórico raw.
- Distinguir a projeção composta atual (stg_iot_tapo_history_receipts, que inclui
  fallback histórico por id) da projeção congelada histórica
  (stg_legacy_iot_raw_tapo_history_receipts). Não mapear a histórica para a atual.
- A referência histórica mantém legacy_freeze_id explícito; documentar também
  a geração selecionada da parte atual e a prioridade por id já existente.
- A interface futura deve ser versionada, restrita ao consumidor/caso autorizado
  e às propriedades efetivamente necessárias. Não publicar todo o objeto record
  por simples select *, nem criar um DP adicional sem decisão de catálogo.
- Preservar presença e tipo JSON. Uma chave ausente produz SQL NULL com `->`;
  uma chave presente com JSON null é outro valor. Reconstruir todos os campos
  com jsonb_build_object pode transformar ausência em JSON null e alterar os
  predicados value = source_payload.native_value e value = 'null'::jsonb.
- Não converter strings numéricas, arredondar numeric, preencher períodos ou
  fabricar valores ausentes durante esta separação. Preservar observed_at/end_at,
  precisão, identificação e o cálculo Wh/kWh e qualidade que o consumidor faz.

## Critérios antes de disponibilizar as interfaces

1. Rever a forma de publicação de proveniência mínima no contrato IoT Observations,
   mantendo o catálogo aprovado de 16 produtos e o default-deny. Rever que campos
   e dispositivos o consumidor pode ler; não inferir autorização da conta Tapo.
2. Testar no PostgreSQL e dbt com casos povoados: import/export, zero, JSON null,
   chaves ausentes, tipos inválidos, timestamps inválidos, contagens fracionárias,
   negativos, períodos não horários e valores nativos discordantes. Comparar o
   resultado do consumidor com o SQL preservado, incluindo duplicados via EXCEPT ALL.
3. Testar dados privados sintéticos extras e propriedades desconhecidas, provando
   que não passam para a projeção. Não usar credenciais ou payloads reais no teste.
4. Qualificar publicação SQL estável e qualidade, identidade física do produto,
   transmissão/projeção refs seletiva e incremental pelo fluxo PostgreSQL #29,
   isolamento/retirada de acesso e recuperação antes da ativação.
5. Só depois disponibilizar a interface autorizada; emitir Assets após validação
   e commit real. Source CI, wrappers de views e inventário não bastam.

Referências: PostgresSQL-Manager #27 (catálogo), #29 (transporte), #30 (paridade),
Airflow-Management #357 (capacidade de origem). Não houve ligação a dispositivos,
base de dados ou backend de lineage para esta análise estática.

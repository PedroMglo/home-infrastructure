# Fronteira funcional da migração

Em 13-12-2026 o proprietário confirmou que E-REDES e os restantes processos
migram até à funcionalidade atual, sem continuar desenvolvimento funcional.
Otimizações nativas podem substituir o mecanismo sem inventar novos outputs.

E-REDES: preservar autenticação humana/CAPTCHA, coletor cloud, originais,
transporte e sete contratos já observados. O arquivo mantém estado semântico
não validado e os bytes originais. Potência mensal/landing3, novos endpoints,
correções semânticas e modelos de consumo ainda inexistentes pertencem a
trabalho externo; não são critérios de conclusão desta migração.

IoT: preservar a projeção Recorder autorizada, snapshots Matter e histórico
Tapo já suportado, identidade física e associações temporais, quality e unidades,
precedência HA, granularidades existentes e limitações declaradas de cobertura.
Não ampliar comandos sobre dispositivos nem transformar lacunas em zeros.

A milestone tem de distinguir paridade do existente de funcionalidades futuras.

## Exceção de execução cloud E-REDES

Clarificação expressa do proprietário nesta sessão: manter a recolha E-REDES no
GitHub Actions/runner cloud existente, com autenticação/assistência móvel e
entrega dos originais no OneDrive, mesmo com o PC desligado. O Airflow não passa
a executar nem a agendar essa recolha. Gere a ingestão dos originais e as etapas
posteriores. Esta decisão substitui as propostas anteriores de retirar o runner
ou migrar o coletor cloud para Airflow e é uma exceção explícita ao princípio de
orquestração única. Nenhuma recolha será agendada em ambos. Preservar o coletor
e os seus serviços de suporte; não os incluir na lista de eliminação PIF.

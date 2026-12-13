# Runbook

1. Publicar commit assinado na branch airflow; pedir/aprovar SHA e lock no manager.
2. Validar contrato, parsing oficial/policies, dependências e testes isolados.
3. Promover pelo deployment central depois de drenar runs ativos; não mudar a
   branch operacional ou instalar pacotes durante tasks.
4. Despausar apenas este DAG de conformidade e executar com execute_conformance=true,
   batch=1/scenario=normal. Batch2/scenario=duplicate inclui janela sobreposta,
   duplicados e dado atrasado; batch3 permite reprocessar revisões históricas.
5. Consultar logs Airflow, dlt load_info, artefactos dbt por run/comando e grafo Marquez.
   Uma falha de ingestão/qualidade/freshness deve impedir o Asset final.
6. Erros sintéticos: extract_fail, schema_freeze, quality_fail. São testes opt-in;
   nunca usar cenários destrutivos em dados reais. Estado/load packages preservados.
7. Rollback para SHA/runtime anterior aprovado depois de drain. Não apagar schemas,
   dados ou working_dir para fazer rollback. Recuperar checkpoint dlt pelo destino
   apenas numa área descartável/recuperação revista.

Canal real de alertas adiado por instrução do owner; perfil central está preparado,
mas não há garantia de entrega. Alterações manuais de estado no Airflow não
acionam os mesmos callbacks que uma execução normal; não as usar como teste de falha.

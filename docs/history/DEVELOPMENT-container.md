> Documento histórico do commit d3839d0e4df3f7f56886d393c89bb02f0973969b, preservado para auditoria.
> Procedimentos atuais: ../../README.md e ../succession.md. Não executar como instrução de deployment atual.

# Desenvolvimento isolado

Este checkout usa a branch dev. Nunca executar experiências no checkout main.
Não existe aqui cópia dos dados de produção. Os testes unitários usam diretórios
temporários e mocks: não arrancam containers nem contactam dispositivos.

```sh
python3 -m unittest discover -s tests
HOME_SOURCE=/home/pmglo/home-infrastructure python3 -m unittest discover -s tests
ruff check home.py lab.py tests tools
```

O segundo comando verifica a implementação publicada em main com a mesma suite,
sem ler os dados privados. `home.py` deve permanecer igual nas duas branches;
`home.json`, a presença de tests/tools e o hook distinguem o deployment.

`python3 tools/network_probe.py` é uma operação de desenvolvimento explicitamente
pedida, com container descartável. Exige imagem já local, rede de dev e porta
18124 livre, e cria apenas recursos rotulados deste checkout. Não executar se a
configuração não indicar deployment development. Pode consultar o gateway local
para testar o bloqueio. Não inicia o Home Assistant de produção.

Antes de promover uma mudança: testar nas duas árvores, rever o diff, excluir
tests/tools/DEVELOPMENT.md da árvore main, preservar home.json específico de cada
branch e assinar os commits. Não fazer merge indiscriminado de dev sobre main,
pois levaria a configuração de desenvolvimento para produção. Não usar reset,
force push ou copiar .state/.private/backups. A validação nativa check_config e
um backup compatível antecedem alterações de configuração ativa.

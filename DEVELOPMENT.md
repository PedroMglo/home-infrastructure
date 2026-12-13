# Desenvolvimento do projeto completo

Executar `python3 ci.py` na raiz para validar o contrato público do Home Assistant
e executar as suites unitárias da aplicação e da arquitetura de dados. Ruff e o
scanner de secrets completam a verificação local e de CI.

`tests/` conserva as regressões de backups, restauro, locks, rede e deployment do
HA Container com processos simulados. `tools/network_probe.py` foi preservado de
dev, mas não integra o CI nem foi executado nesta consolidação: cria recursos de
rede e exige o perfil development original, imagem local e autorização adequada.
O `home.json` preservado de main é production e não serve para esse probe.

Não alterar essa configuração para contornar os controlos ou para recriar a
instalação já substituída pela VM. Testes de runtime, rede, equipamentos, VM e
configuração nativa do Home Assistant são validações separadas, com evidência
própria; testes unitários não os demonstram.

As fontes históricas de main/dev e a classificação dos ficheiros ainda em migração
estão em `docs/migration/source-inventory.json`. Os diretórios privados e ambientes
locais foram preservados nos worktrees originais; esta branch não os incorpora.

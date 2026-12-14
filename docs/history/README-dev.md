> Documento histórico do commit d3839d0e4df3f7f56886d393c89bb02f0973969b, preservado para auditoria.
> Procedimentos atuais: ../../README.md e ../succession.md. Não executar como instrução de deployment atual.

# Casa inteligente — Home Assistant no Fedora

O desenvolvimento da recolha E-REDES pertence a este projeto, em
[`energy/eredes`](energy/eredes/README.md). O destino dos originais é OneDrive
cloud e a execução pretendida usa runners alojados; não depende do PC estar
ligado. Autenticação E-REDES autónoma e credenciais OneDrive de menor privilégio
ainda estão em validação; não existe agendamento operacional ativo.

[![CI](https://img.shields.io/badge/CI-GitHub_Actions-blue)](https://github.com/PedroMglo/home-infrastructure/actions/workflows/pipeline.yml)
[![Release](https://img.shields.io/badge/releases-GitHub-blue)](https://github.com/PedroMglo/home-infrastructure/releases)


Este repositório gere a aplicação e a configuração inicial da casa. A instalação
atual usa Home Assistant Container rootless, imagem oficial fixada por digest,
2 CPUs e 2 GiB. O Fedora é o primeiro anfitrião de produção escolhido pelo
utilizador. As automações só funcionam enquanto estiver ligado e acordado.

## Produção e desenvolvimento

| | Produção | Desenvolvimento |
|---|---|---|
| Branch | `main` | `dev` |
| Checkout nesta estação | `~/home-infrastructure` | `~/home-infrastructure-dev` |
| Porta web (só localhost) | `18123` | `18124` |
| Prefixo virtual | `10.203.0.0/24` | `10.204.0.0/24` |
| Rede | saída Internet e LAN pelo routing existente | isolada por omissão |
| Estado privado | `.state/`, `.private/`, `backups/` deste checkout | diretórios próprios, inicialmente vazios |
| Testes e ferramentas experimentais | fora da árvore publicada | `tests/` e `tools/` |

Não trocar a branch do checkout de produção para testar. Não copiar dados,
credenciais, coordenadas ou backups para dev. A mesma implementação de `home.py`
é validada pela suite de dev antes de publicar main; a ausência de testes na
árvore main não dispensa essa validação. Os nomes Podman históricos `sw-home-lab-*`
e o endereço do painel `casa-lab/casa` são mantidos para preservar a instalação.
Não representam um segundo serviço. `lab.py` é só a compatibilidade com a CLI antiga.

## Uso diário

Abrir **http://127.0.0.1:18123**. Administração pela CLI existente:

```sh
sysworkspace home service status
sysworkspace home service doctor
sysworkspace home service validate
sysworkspace home service start --execute
sysworkspace home service stop --execute
```

Alternativa direta: `python3 home.py ACTION`. `start`, `stop`, `configure`,
`backup` e `restore` apresentam plano sem `--execute`. `doctor` consulta o
container, HTTP local e routing VPN; não faz scans nem certifica dispositivos
inexistentes. `validate` verifica o contrato e as fontes; a validação YAML completa
é feita pelo próprio Home Assistant. A imagem não é atualizada automaticamente.

## Começar a programar a casa

Em **Definições → Áreas, etiquetas e zonas**, definir as divisões reais. Em
**Definições → Automações e cenas**, criar automações, scripts e cenas. Os ficheiros
`automations.yaml`, `scripts.yaml` e `scenes.yaml` são privados e editáveis pela UI.
Os seeds começam vazios, sem equipamentos fictícios nem ações para hardware ausente.
Criar auxiliares em **Definições → Dispositivos e serviços → Auxiliares** permite
preparar lógica antes de adicionar equipamentos. Não considerar uma automação
validada numa lâmpada real só porque funciona com um auxiliar.

Ao adicionar o primeiro dispositivo Wi-Fi, usar a integração nativa adequada ao
modelo real. O bridge atual permite tentativas de ligação iniciadas pelo HA à LAN;
descoberta multicast e callbacks iniciados pelos dispositivos não estão validados.
Pode ser necessário configurar um IP explicitamente. Não abrir portas ou alterar
firewall/VPN por tentativa. Matter/Thread não está pronto nesta instalação.

## Morada e mapa

**Casa** na barra lateral: http://127.0.0.1:18123/casa-lab/casa. Os campos guardam
morada, número/complemento, código postal, localidade, município e país localmente.
O texto não é convertido automaticamente para GPS. Definir o marcador preciso no
editor nativo da zona Casa; nome e região em **Definições → Sistema → Informações
da casa**. Mapa: http://127.0.0.1:18123/map. Não editar `zone.home` como uma entidade
normal nem inventar unique_id. Os tiles precisam de Internet no servidor; a
meteorologia usa coordenadas com autorização do utilizador. Nunca publicar esses dados.

## Rede e segurança

Somente `127.0.0.1:18123` é publicado. Não há acesso web direto pela LAN, abertura
de portas do router, serviço privilegiado, USB, socket Docker ou rede host.
O perfil conectado permite **saída para Internet e LAN**, sem garantir isolamento
entre essas saídas. O arranque verifica a rota IPv4 pela Proton e a rota IPv6
pela VPN ou caminho de bloqueio. É uma observação; a proteção durante a execução
depende da VPN e do kill switch do Fedora. Não substitui um teste de fugas.

Tailscale, firewall e redes dos outros containers não são geridos aqui. Acesso
pelo telemóvel, publicação por Tailscale, mDNS, Bluetooth, Zigbee, Matter e Thread
exigem validação e, quando aplicável, uma alteração de rede explicitamente revista.
Não são declarados funcionais sem ensaio real. Home Assistant Container não inclui
Supervisor/apps; Matter não tem o mesmo suporte que HAOS.

## Arranque e disponibilidade

A fonte da unidade `home-assistant.service` pertence ao sysworkspace. Quando
ativada, acompanha este container e tenta recuperá-lo após terminar, com intervalo
de 30 segundos e verificação VPN antes de iniciar. Consultar:

```sh
systemctl --user status home-assistant.service
journalctl --user -u home-assistant.service -n 30
```

Não há mudança de suspensão, VPN ou política de login. O arranque antes do login
depende do linger já configurado e de a VPN estar disponível; sem VPN o serviço
recusa iniciar e tenta novamente. A disponibilidade 24/7 não é garantida num PC
de uso pessoal. Não adicionar dependências globais pelo ambiente do projeto.

## Configuração, backups e recuperação

A ingestão IoT e o modelo de dados PostgreSQL estão documentados em
[iot/README.md](iot/README.md), incluindo o agendamento e o procedimento de
recuperação.

Os seeds só criam ficheiros ausentes. `home.py configure` mostra uma migração
revista para os editores da UI. `--execute` exige o container parado, aceita apenas
a configuração anterior exata ou a atual, e cria backup antes da substituição.
Uma configuração personalizada exige revisão manual; nunca é sobrescrita.

Para manutenção com a unidade ativa, **parar primeiro o gestor** para impedir que
reinicie o container durante o backup:

```sh
systemctl --user stop home-assistant.service
python3 home.py stop --execute
python3 home.py backup --execute
# Arquivo exato indicado pelo comando; não escolher automaticamente o mais recente.
python3 home.py restore --backup /caminho/exato/backup.tar.gz --execute
systemctl --user start home-assistant.service
```

Backups privados 0600 incluem credenciais e estado, checksum e imagem. O restauro
exige a mesma imagem, recusa links/travessia de caminhos e guarda um backup anterior.
Manter uma cópia cifrada fora desta máquina por procedimento privado; ter tudo no
mesmo disco não protege de falha do disco. Não guardar backups ou `.storage` no Git.
Não há retenção/apagamento automático. Remoção/recriação de recursos exige confirmar
o label exato deste projeto; nunca usar prune. Não fazer rollback de versão com
`git checkout` enquanto o serviço está ativo. Parar, rever o commit/digest, reter
backup compatível e validar antes de reiniciar. Não restaurar um backup de imagem
diferente para contornar a migração da base de dados.

## Estado e evolução

- Código e UI de configuração: preparados para utilização real no Fedora.
- Descoberta/dispositivos físicos: pendentes de validação com os modelos reais.
- Matter/Thread/Zigbee: não ativados; dependências específicas ainda por confirmar.
- Segmentação VLAN: não aplicada; router/switch/AP adequados ainda por confirmar.
- HAOS em anfitrião dedicado: evolução futura, sem compra necessária para começar.

Referências oficiais: [Linux/Container](https://www.home-assistant.io/installation/linux/),
[automações YAML](https://www.home-assistant.io/docs/automation/yaml/),
[Matter](https://www.home-assistant.io/integrations/matter/).

## Entregas versionadas

O processo de promoção, releases automáticas e deploy local está em
[CONTRIBUTING.md](CONTRIBUTING.md). A CI nunca acede à rede da casa.

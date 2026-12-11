# E-REDES → OneDrive → PIF

Estado: investigação de autenticação e exportação real em curso. **Não existe ainda
um coletor autónomo em produção.** Não instalar um JWT temporário num agendamento
como se isso resolvesse autenticação permanente.

Este componente pertence ao projeto da casa `home-infrastructure`, consumidor
PIF `casa-inteligente`. O proprietário pediu um coletor cloud de originais
separado da PIF; ingestão,
normalização e persistência continuam na PIF. Código/ambiente deste consumidor
permanecem neste repositório privado. PostgreSQL e Tapo não são alterados.

A landing zone é uma pasta **cloud** do OneDrive. No ensaio com a aplicação
partilhada rclone, Graph confirmou `Apps/rclone/Eredes`. O token desse ensaio
herdou permissões antigas sobre toda a drive, pelo que **não é elegível para
deploy cloud como credencial limitada a AppFolder**. Aplicação exclusiva pendente;
o caminho final será confirmado pela resposta `special/approot` dessa aplicação.

## Prova real obtida

Login E-REDES manual legítimo; diagrama de novembro de 2026 observado; pedido
`POST /ms/reading/data-usage/edm/get` HTTP 200; exportação XLSX original com
802677 bytes, SHA-256
`c271a0472ae07ee391b9293ed6ed36b4e14b9ac87cf5491deb7c8d44a3d5987d`.
Original e HAR privados preservados. Sem validação semântica PIF ainda.

Microsoft OAuth pessoal em tenant `consumers` devolveu access e refresh tokens.
Graph `special/approot` e criação de Eredes funcionaram. Renovação forçada numa
cópia de config isolada funcionou; é um ensaio de refresh, **não** uma prova após
expiração natural. A resposta de refresh revelou scopes amplos herdados, logo o
ensaio não prova isolamento de pasta. Não houve upload de dados energéticos.

## Diagnóstico disponível

`auth_evidence.py` lê um HAR privado e emite apenas campos permitidos de diagnóstico
de autenticação. Não autentica, não faz pedidos de rede e não extrai dados de
energia. Não imprime NIF/CPE/moradas/passwords/tokens/URLs de download. Um HTTP 200
sem sessão ativa não é aceite como prova de login; um CAPTCHA não é classificado
automaticamente como token expirado. Os tempos JWT são metadados não verificados.

```sh
python3 -m unittest discover -s energy/eredes/tests -v
python3 -m energy.eredes.auth_evidence /CAMINHO/PRIVADO/portal.har
```

Guardar HARs/capturas/downloads apenas em `.private/` (0700), nunca em Git. O HAR
original pode conter credenciais mesmo quando exportado pela opção sanitizada do
navegador. O sumário também precisa de revisão humana antes de publicação.

## Dependências que ainda precisam de prova

1. Login manual legítimo e exportação real pelo portal, sem modificar reCAPTCHA.
2. Renovação autorizada ou mecanismo oficial de entrega automática; testar nova
   execução depois da expiração real, sem alterar relógios nem credenciais.
3. OAuth OneDrive com permissões mínimas, upload/download e SHA-256 iguais.
4. Execução real num runner cloud e repetição idempotente/correção histórica.
5. Handoff/inventário scoped PIF e conexões aprovadas: [pedido #28](https://github.com/PedroMglo/PIF/issues/28).

Não há identidade PIF de energia entregue ao consumidor; não é possível afirmar
que um driver existe ou falta a partir do catálogo de outro projeto. Não usar
credenciais de administração para ultrapassar esta dependência.

Ver [evidência e investigação](docs/investigation.md). Dados reais e capturas são
privados; este repositório guarda apenas código e conclusões sanitizadas.

# Pedido de acesso programático pessoal — pronto para revisão

Destino: apoio técnico do Balcão Digital E-REDES, pela conta do titular.
Estado: preparado; **não enviado**. Sem NIF, CPE, morada ou credenciais neste
documento. O envio de mensagens externas requer instrução expressa do titular.

## Assunto

Acesso automatizado autorizado aos meus dados de energia — API ou entrega periódica

## Texto

Sou titular de uma instalação com contador inteligente e pretendo arquivar os
meus próprios dados energéticos num armazenamento cloud privado, para gestão de
consumos e conferência de faturação. Pretendo obter o histórico desde 26/10/2026
e posteriores correções, preservando os ficheiros originais.

O login manual e a exportação Excel pelo Balcão Digital funcionaram. Num ensaio
controlado em 11/12/2026 às 23:08 UTC, um navegador Chromium standard num runner
cloud efetuou uma única submissão pelo formulário normal de login e recebeu
HTTP 403 com pedido de validação de segurança. O ensaio parou nesse ponto;
não foram contornados CAPTCHA, MFA ou outros controlos. Não pretendo depender
de tokens de sessão temporários nem de serviços de resolução de CAPTCHA.

Podem indicar a via oficial e autorizada para este acesso pessoal recorrente?

1. Existe API para os dados da minha própria instalação, com credenciais
   técnicas, OAuth com renovação, certificado ou outro mecanismo não interativo?
   Qual é o produto, documentação, registo necessário, custo e limite de pedidos?
2. Existe entrega periódica de ficheiros ou exportação recorrente, sem login
   manual a cada execução? Que destinos, protocolos, formatos e autenticação são
   suportados para um cliente particular?
3. O procedimento «Dar acesso a dados» pode autorizar o meu próprio software
   privado? Se exigir uma entidade terceira elegível, quais são as condições e
   o procedimento de integração e autorização técnica?
4. A solução cobre leituras acumuladas reais/estimadas, diagramas de 15 minutos,
   consumos, potências máximas/contratada, metadados de instalação/contador e
   qualidade/revisões? Qual a retenção, atualização e janela de correções?
5. Existe contrato publicado sobre unidades, códigos de qualidade e timestamps
   (início/fim do intervalo, Europe/Lisbon/UTC e mudanças de hora)? Podem fornecer
   os formatos originais Excel e, quando disponíveis, respostas JSON equivalentes?
6. Smart Metering Plus fornece apenas telemetria em streaming ou também histórico
   validado/corrigido? Como confirmar a elegibilidade da minha instalação?

A execução pretendida é um pequeno batch cloud diário, com janelas sobrepostas,
limites de utilização e armazenamento privado. Agradeço confirmação da modalidade
permitida e dos passos para a ativar. Não é necessário enviar credenciais por email.

## Referências públicas consultadas

- [FAQ E-REDES — consentimento e dados](https://www.e-redes.pt/pt-pt/faqs).
- [Procedimentos de acesso — ERSE](https://www.erse.pt/eletricidade/procedimentos-de-acesso-a-dados-de-energia/).
- [Catálogo de APIs](https://apiportal.e-redes.pt/public/product).
- [Smart Metering Plus](https://www.e-redes.pt/pt-pt/smart-metering-plus).

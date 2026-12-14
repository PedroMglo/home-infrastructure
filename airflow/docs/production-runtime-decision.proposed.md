# Decisão do proprietário — runtime oficial mantido

**Atualização de 14/12/2026:** o proprietário reiterou expressamente que as
vulnerabilidades conhecidas devem ser aceites para prosseguir com a migração e
tratadas noutra milestone que irá criar. Não há uma escolha downstream pendente.
Mantêm-se as distribuições oficiais atuais, o runtime v2 e o backend oficial
simplejson. Não construir nem adotar o repack downstream proposto anteriormente.

A proposta anterior de escolha ficou substituída por esta instrução; conserva-se
no histórico Git, commit `418a451`. A correção das vulnerabilidades deixa de ser
um pré-requisito proposto pela Casa para esta migração. Os findings permanecem
visíveis, sem declarar que desapareceram ou que o runtime ficou sem riscos.

A formalização usa o Security Exception Contract v1 existente, de ownership do
manager: [contrato preparado e validação](production-security-exception/README.md).
A autorização conformance existente não corresponde tecnicamente a produção;
o manager tem de aplicar a aceitação no âmbito correto através do seu fluxo
nativo. Isto é entrega administrativa/técnica, não um novo pedido de decisão
do proprietário sobre as mesmas vulnerabilidades.

Rede funcional, inscrição, permissões, testes, paridade e rollback continuam
requisitos independentes para produção e retirada legacy.

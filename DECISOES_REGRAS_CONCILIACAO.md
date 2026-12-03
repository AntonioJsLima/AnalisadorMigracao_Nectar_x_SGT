# Decisões de negócio para a conciliação

Este arquivo registra as regras vigentes para orientar a automação.

## Registros cancelados no SGT

- O Nectar só fornece propostas com `StatusOport = Ganha` para a população auditada.
- O código da proposta é o identificador de cruzamento entre as bases.
- Atendimentos ativos e cancelados contam como evidência de migração; recusados não contam.
- Cada linha cancelada correspondente conta como evidência de um item migrado.
- O valor cancelado não entra nos totais ativos do SGT.
- A comparação de valores permanece separada da evidência de migração.
- Se houver atendimento cancelado correspondente, os valores ativos e o delta continuam visíveis, mas não são usados para classificar divergência de valor na proposta.
- Se a quantidade de evidências (ativos + cancelados) for menor que a quantidade de itens Nectar, a proposta é `MIGRACAO_PARCIAL`; se cobrir a quantidade, usa-se a classificação existente `CONCILIADA_OK`.
- Como o cruzamento é pelo código da proposta, a classificação baseada em cancelados se aplica à proposta inteira.

## Identificação dos códigos nas saídas

- Para cruzamento, códigos continuam normalizados sem zeros iniciais.
- Em BI, histórico e notificações, o número da proposta é preenchido à esquerda até sete dígitos e o ano até quatro, por exemplo `0148813/2026`.

## Propostas com Diferença Lean Manufacturing

- Se uma proposta tiver uma ou mais linhas no Nectar com `ProVenda = DIFERENÇA LEAN MANUFACTURING`, a proposta inteira deve ser excluída da comparação e dos alertas de migração do SGT.
- A exclusão vale mesmo quando a mesma proposta também tiver outros atendimentos/serviços, pois nenhum atendimento dessa proposta será migrado para o SGT.
- Essas propostas também não devem aparecer no BI como `FALTA_NO_SGT`, `MIGRACAO_PARCIAL`, `CONCILIADA_OK` ou qualquer outro resultado da conciliação; devem ser removidas da população de resultados da conciliação.
- A identificação é feita pelo código da proposta e pelo valor de `ProVenda`; a linha especial não deve ser apenas filtrada isoladamente, deixando outras linhas da proposta na população comparada.
- Propostas apontadas pelo usuário para validar a regra: `0352094/2026`, `0554100/2026`, `1060943/2026`, `0959052/2026`, `0655333/2026` e `0958771/2026`.

## Decisão sobre duplicidades

- A proposta anterior de classificar, descontar ou notificar possíveis atendimentos duplicados foi retirada da automação por decisão do usuário, após gerar muitos falsos positivos na validação manual.
- Os registros do SGT não devem ser removidos ou ter seus valores/quantidades ajustados com base apenas em valores monetários repetidos.

## Detecção e notificação de falhas (decisão vigente em 03/12/2026)

- A carência foi removida: toda divergência crítica detectada é registrada como `FALHA_NOTIFICADA` e incluída no alerta da mesma execução.
- Uma falha que continuar aberta permanece no histórico e deve constar no JSON de cada execução concluída; não deve ser reenviada como nova a cada dia.
- Uma falha que voltar após ter sido resolvida é uma reincidência e deve ser alertada imediatamente.
- Toda execução concluída gera um JSON, mesmo sem falhas novas. Execuções que não completarem a auditoria não geram resumo de ausência de falhas.
- A estrutura atual do JSON é preservada. `falhas` contém as ocorrências novas desta execução; `falhas_pendentes_anteriores` contém as que já estavam abertas antes dela. A mesma ocorrência não deve ser contada nos dois grupos.
- O parâmetro `--force` ignora somente a verificação do agendamento; não altera a classificação das falhas.
- A antiga regra de carência de 24 horas está supersedida por esta decisão.

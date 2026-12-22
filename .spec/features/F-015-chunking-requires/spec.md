# F-015 — Chunking e requires product/design

## Histórias de usuário
- <U-001> **Como** mantenedor, **quero** geração por arquivo quando faltar mais de um target, **para** reduzir truncamento/eco.
- <U-002> **Como** mantenedor, **quero** que `requires_product_design_review` seja aplicado, **para** não pular reviews de produto/design.

## Critérios de aceite
- AC-001 — [U-001] `implement` gera individualmente cada `target_files` faltante (um prompt focado por arquivo) e mescla.
- AC-002 — [U-002] o seed de ReviewTypes inclui `product` e `design` (8 bases).
- AC-003 — [U-002] demanda de código com regra `requires_product_design_review=true` adiciona product/design habilitados ao conjunto.
- AC-004 — [U-002] slug desabilitado/ausente de product/design é ignorado.

## Suposições
- A-001 — Geração individual é no máximo uma por arquivo faltante. — confirmada
- A-002 — Regra vem de `knowledge.rules` (config types do tipo). — confirmada
- A-003 — Seleção explícita continua prevalecendo, mas product/design são adicionados quando a regra exige. — confirmada

## Perguntas em aberto
- Nenhuma.

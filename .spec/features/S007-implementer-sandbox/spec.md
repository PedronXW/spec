# S007 — Implementer (sandbox)

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, após `analyzed`, a esteira execute o nó `implement` que escreve o código da demanda no repo-alvo, **para** que os ACs definidos em S006 sejam realizados.
- U-002 — **Como** um dev, **quero** que a implementação rode em um **sandbox isolado** (interface `SandboxProvider`), **para** não contaminar o ambiente e permitir concorrência.
- U-003 — **Como** um member, **quero** que o nó `implement` use os ACs/plano (S006) como instrução e registre o que foi implementado (diff de arquivos) na demanda, **para** rastreabilidade.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] O grafo ganha o nó `implement` (após `analyze`); ele produz um conjunto de mudanças (arquivos) para a demanda e persiste na demanda (`implementation` JSON).
- AC-002 — [U-002] Existe uma interface `SandboxProvider` (`prepare/apply/cleanup`) com um provider `local` (executa em diretório temporário, sem Docker) usado nos testes; Docker fica como provider futuro.
- AC-003 — [U-002/3] O nó `implement` executa a mudança no sandbox (arquivos criados/alterados) e registra os arquivos alterados na demanda.
- AC-004 — [U-003] A demanda avança para `implemented`; `status_history` registra.

## Suposições
- A-001 — Provider `local` do sandbox cria um diretório temp, escreve/edita arquivos a partir das instruções do LLM (implementa via LLM estruturado → lista de arquivos com conteúdo). — confirmada
- A-002 — Nesta spec, `implement` gera mudanças a partir dos ACs/plano via LLM (structured output: lista de `FileChange {path, content}`), com fallback determinístico (ex. cria um arquivo de resposta simples). Docker provider fica para evolução (S012 usa infra própria). — confirmada
- A-003 — Sandbox provider `local` é o default em testes; não requer Docker instalado. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: a execução real do app/CI dentro do sandbox (rodar testes) é a S008 (verifier). Aqui o foco é produzir a mudança. — confirmada
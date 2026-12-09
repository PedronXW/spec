# S008 — Verifier (testes por AC)

## Histórias de usuário
- U-001 — **Como** um member, **quero** que, após `implemented`, a esteira gere **testes cobrindo cada AC** (nó `test_author`) e os **execute** (nó `verify`), **para** que a verificação seja mecânica.
- U-002 — **Como** um dev, **quero** que o `verify` confirme que todos os ACs têm teste associado e que os testes passam, **para** garantir que a demanda está pronta (estado `verified`).
- U-003 — **Como** um member, **quero** ver os testes gerados e o resultado da verificação (por AC) na demanda, **para** rastreabilidade e revisão.

## Critérios de aceite
> Critérios registrados mecanicamente em `criteria.reg`.

- AC-001 — [U-001] O grafo ganha o nó `test_author` (após `implement`) que gera testes (arquivos) para cada AC, persistidos na demanda (`tests` JSON).
- AC-002 — [U-001/2] O grafo ganha o nó `verify` que valida: (a) todo AC tem um teste associado e (b) os testes "passam" segundo o verifier (em testes: verificação de sanidade/compile, não execução real de pytest).
- AC-003 — [U-002] Se a verificação falha (AC sem teste), a demanda não avança para `verified` (fica em estado de falha documentada).
- AC-004 — [U-003] A demanda avança para `verified` com `test_results` (por AC: ok/fail); `status_history` registra.

## Suposições
- A-001 — `test_author` usa LLM estruturado (`TestFile {path, content}` para cada AC) com fallback determinístico (um teste genérico por AC). — confirmada
- A-002 — `verify` executa a checagem no sandbox (provider local): escreve arquivos de teste e valida sintaxe básica (compile) + presença por AC; execução real de `pytest` no repo fica para fases futuras (integração S009/PR checks). — confirmada
- A-003 — Falha de verificação deixa a demanda em `verified_failed` (não-terminal); o retry/auto-fix é fases futuras. — confirmada

## Perguntas em aberto
- Q-001 — Resolvida: verificação real via pytest no sandbox (com deps do repo) fica para S009+; aqui é validação estrutural (compile + cobertura por AC). — confirmada
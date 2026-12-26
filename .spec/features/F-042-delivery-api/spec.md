# F-042 — Delivery API wiring

## Histórias de usuário
- <U-001> **Como** cliente, **quero** enviar uma entrega para a API, **para** rodar Oracle→Morpheus→Smith→Neo com evidência.
- <U-002> **Como** segurança, **quero** escopo por projeto/tenant e bloqueio quando Smith reprova, **para** não materializar mudanças inválidas.

## Critérios de aceite
- AC-001 — [U-001] `POST /projects/{id}/deliveries` com artefatos limpos retorna `approved_for_dev_review` e aplica arquivos.
- AC-002 — [U-002] Artefato inválido retorna `changes_required` e não aplica.
- AC-003 — [U-001] Eventos (delivery/oracle/plan/smith/neo) e evidence ficam disponíveis por run.
- AC-004 — [U-002] Acesso cross-tenant/projeto é negado.

## Suposições
- A-001 — Payload traz ACs/test_plan/implementation; sem LLM obrigatório. — confirmada
- A-002 — Aplicação em diretório temporário; evidência registra artefatos/hashes. — confirmada
- A-003 — Eventos via Merovingian no tenant do projeto. — confirmada

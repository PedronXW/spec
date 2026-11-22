# Demonstração — Specs (para apresentar a uma software house)

> Roteiro de ~10 minutos para mostrar o Specs a um design partner (sócio/CTO de uma
> software house). Executa `bash scripts/demo.sh` em paralelo e segue o roteiro.

## O pitch em 30 segundos

> "Seu time usa agentes de IA? Ótimo. Mas quando a IA entrega código, como você **prova**
> que cumpriu a spec? O Specs fecha esse loop: **PM escreve a tarefa, a máquina constrói com
> rigor, o dev revisa — e o que foi entregue vem com prova mecânica** (teste provando cada
> critério de aceite). Para a software house, isso é **velocidade com accountability** e um
> **sinal de qualidade para mostrar ao cliente**."

## Estrutura da demo

### 1. Modo 1 — dev individual (2 min)
Mostra o padrão pessoal de rigor.
- `specs init` → cria o projeto `.spec`.
- `specs new "Inscrição de alunos"` → cria a feature.
- **Ponto-chave**: `specs gate F-001 spec` **falha** (criteria vazio) → depois de preencher, **passa**. Mostra que o "pronto" é **verificado, não declarado**.
- `specs prove` (testes antes, TDD) → `specs proof` → **`PROVA VERDITO: PASS`**.
- `specs reconcile` + `specs constitution scan` → spec e código não divergem.

**Mensagem**: cada feature entrega spec + testes + docs + rastreabilidade. O dev ganha um padrão.

### 2. Spec workspace — prova visível (1 min)
- Abre `http://localhost:7373` no navegador.
- Mostra a lista de features com **health** (ACs provadas) e o editor guiado que **valida a AC ao vivo** (ex.: "login bonito" marca como vago; "login retorna erro quando inválido" passa).

**Mensagem**: o rigor não é um comando obscuro — é uma **UI** onde a spec nasce validada.

### 3. Modo 2 — time via board (3 min)
- `SPECS_BOARD=mock` sobe o **control-plane**: fila, F0, orquestrador, delivery.
- Mostra a task ingerida do board e processada (claim → F0 → build → proof → delivery).

**Mensagem**: o mesmo motor funciona com o **board da empresa** (Jira/Linear/GitHub). O PM escreve no board; o sistema puxa; o dev revisa; a evidência volta pro ticket.

## O que o cliente (software house) ganha
1. **Velocidade com prova** — entrega mais features/semana, cada uma com teste provando os critérios.
2. **Sinal de qualidade** — o delivery summary mostra ao cliente final *exatamente* o que foi entregue e que está provado.
3. **Segurança** — o código **nunca sai do git da empresa** (control plane separado); segredos são **bloqueados mecanicamente** (Secrets Firewall + specread).
4. **Padrão consistente** — mesmo rigor em todos os devs/projetos.

## Perguntas frequentes rápidas
- **"Funciona com meu board?"** → Sim: Jira/Linear/GitHub Issues (adapter). Escolhemos o seu no piloto.
- **"E se o dev discorda da entrega?"** → Peer review: revisor separado aprova antes do merge; nunca merge automático.
- **"E meu agente?"** → opencode, Claude Code, Cursor — o motor é agnóstico de agente.
- **"E LGPD/segredos?"** → código nunca transita o backend; `.env` e segredos são inacessíveis por construção.

## Próximo passo do piloto
- Definir o **board provedor** da house (Jira/Linear/GitHub).
- 30 dias de **trial** do workspace; medir lead time e retrabalho vs. baseline.
- Assinar **LOI** para virar design partner.
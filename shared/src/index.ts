// @specs/shared — Contratos e tipos centrais do Specs.
// Fonte de verdade para os subagentes implementarem contra uma interface estável.

// ---------------------------------------------------------------------------
// Máquina de estados da feature (Modo 2)
// AVAILABLE → CLAIMED → F0_PENDING ⇄ READY → BUILDING → AWAITING_REVIEW
//   → REVIEWING → CHANGES_REQUESTED → BUILDING (loop ≤ N) | APPROVED → DONE
// STALLED · NEEDS_HUMAN · FAILED
// ---------------------------------------------------------------------------

export type FeatureState =
  | 'AVAILABLE'
  | 'CLAIMED'
  | 'F0_PENDING'
  | 'READY'
  | 'BUILDING'
  | 'AWAITING_REVIEW'
  | 'REVIEWING'
  | 'CHANGES_REQUESTED'
  | 'APPROVED'
  | 'DONE'
  | 'STALLED'
  | 'NEEDS_HUMAN'
  | 'FAILED';

// ---------------------------------------------------------------------------
// Fases do pipeline (ordem forçada pelos gates)
// ---------------------------------------------------------------------------

export const PHASES = ['spec', 'tests', 'implement', 'docs', 'review', 'commit'] as const;
export type Phase = (typeof PHASES)[number];
export type PhaseStatus = 'pending' | 'in_progress' | 'done' | 'blocked';

// ---------------------------------------------------------------------------
// Tipos de tarefa suportados no primeiro produto
// ---------------------------------------------------------------------------

export type TaskKind = 'feature' | 'bugfix';

// ---------------------------------------------------------------------------
// Test-strategy levels (H1 — a calibrar no M1-biz)
// ---------------------------------------------------------------------------

export type TestStrategyLevel = 'strict-tdd' | 'verification';

// ---------------------------------------------------------------------------
// Registros de estado (formato TSV). O motor parseia/serializa estas linhas.
// ---------------------------------------------------------------------------

export interface CriteriaRow {
  acId: string; // AC-001
  storyId: string; // U-001
  description: string;
  owner: string; // T-id ou T-SPEC
}

export interface TraceRow {
  acId: string;
  testCommand: string;
  taskId: string;
  status: 'proven' | 'pending';
  sha: string;
  strict: 0 | 1;
}

export interface AssumptionRow {
  id: string; // A-001 | Q-001
  kind: 'A' | 'Q';
  status: 'open' | 'aberto' | 'confirmed' | 'rejected';
  text: string;
}

export interface StateRow {
  taskId: string;
  status: string;
  branch: string;
  sha: string;
}

export interface ReviewRow {
  taskId: string;
  status: 'open' | 'approved' | 'rejected';
  reviewer: string;
  sha: string;
  when: string;
  auto: 'not-run' | 'auto-ok' | 'auto-issues';
  deep: 'not-run' | 'approved' | 'approved-suggestions' | 'changes-required';
  fixes: number;
}

export interface PhaseRow {
  phase: Phase;
  status: PhaseStatus;
}

// ---------------------------------------------------------------------------
// Loop de correção (teto + stall report + escalada de intenção)
// ---------------------------------------------------------------------------

export interface LoopConfig {
  /** Teto de iterações automáticas antes de escalar ao humano (default 3). */
  maxIterations: number;
}

export interface StallReport {
  /** Qual AC falhou (se aplicável). */
  failedAc?: string;
  /** Comando de teste que falhou. */
  failingCommand?: string;
  /** Resumo da saída do teste que falhou. */
  failingOutput?: string;
  /** Achado(s) dos 6 subagentes não resolvido(s). */
  unresolvedFindings: string[];
  /** Iterações tentadas. */
  iterations: number;
}

export type EscalationReason = 'ac-ambiguous' | 'loop-limit' | 'test-mismatch';

// ---------------------------------------------------------------------------
// specread — manifest de leitura (allowlist, fail-closed)
// ---------------------------------------------------------------------------

export interface SpecRead {
  /** Lista EXATA de caminhos/glob permitidos para consumo. Fora disto ⇒ nunca lido. */
  entries: string[];
  /** Paths que o ENGINE bloqueia de qualquer forma (segredos) — não re-incluíveis. */
  readonly immutableBlocked: string[];
}

// ---------------------------------------------------------------------------
// Contrato de driver de agente (cross-agent: opencode → Claude Code → Cursor)
// ---------------------------------------------------------------------------

export interface AgentContext {
  specPath: string; // caminho do spec.md/estado
  acs: string[];
  designRefs: string[];
  projectProfilePath?: string;
  agentContextPath?: string;
  specread: SpecRead;
  worktreePath: string;
  testStrategy: TestStrategyLevel;
}

export type PipelineStep = 'tests' | 'implement' | 'docs' | 'review';

export interface StepResult {
  ok: boolean;
  /** Refeito/consumido para o contexto do próximo step. */
  summary?: string;
  exitCode?: number;
  output?: string;
}

export interface AgentDriver {
  readonly name: string;
  available(): boolean;
  runStep(step: PipelineStep, ctx: AgentContext, instructions: string): Promise<StepResult>;
}

// ---------------------------------------------------------------------------
// Contrato de adapter de board (Jira/Linear/GitHub Issues …)
// ---------------------------------------------------------------------------

export interface BoardTask {
  id: string; // id no board
  title: string;
  description: string;
  acs: string[];
  designRefs: string[];
  status: string;
  priority?: string;
}

export interface BoardConfig {
  /** Mapeia o status do board que significa "pronto para dev" (release). */
  readyStatus: string;
  /** Campos onde ficam as ACs (nomes/keys no board). */
  acField?: string;
  /** Campos onde ficam os refs de design. */
  designField?: string;
}

export interface BoardAdapter {
  readonly name: string;
  /** Lista tasks que estão no status "ready" (liberadas pelo PM). */
  listReady(): Promise<BoardTask[]>;
  /** Publica um comentário no ticket (ex.: F0 consolidado, delivery summary). */
  postComment(taskId: string, body: string): Promise<void>;
  /** Lê a última resposta do PM a um comentário (polling). */
  readLastReply(taskId: string, commentId: string): Promise<string | null>;
  /** Move o status do ticket. */
  updateStatus(taskId: string, status: string): Promise<void>;
}

// ---------------------------------------------------------------------------
// Eventos de progresso (enviados do executor para o backend/app — metadata)
// ---------------------------------------------------------------------------

export type FeatureEvent =
  | { type: 'mapped'; taskId: string }
  | { type: 'claimed'; by: string }
  | { type: 'f0_pending' }
  | { type: 'f0_answered' }
  | { type: 'building'; step: PipelineStep }
  | { type: 'awaiting_review' }
  | { type: 'reviewing'; by: string }
  | { type: 'changes_requested'; reason: EscalationReason }
  | { type: 'approved' }
  | { type: 'done'; commitSha: string }
  | { type: 'stalled'; reason: string }
  | { type: 'needs_human'; stall: StallReport }
  | { type: 'failed'; reason: string };

export const FEATURE_ID_PREFIX = 'F-';
export const SPEC_TASK_ID = 'T-SPEC';
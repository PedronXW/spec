import type { AssumptionRow, Phase, PhaseStatus } from '@specs/shared';

// ---------------------------------------------------------------------------
// Gates por fase — ordem forçada e critérios mecânicos de cada fase
// ---------------------------------------------------------------------------

export class GateError extends Error {
  override readonly name = 'GateError';
  constructor(message: string) {
    super(message);
  }
}

export const PRECEDENCE: Record<Phase, Phase | null> = {
  tests: 'spec',
  implement: 'tests',
  docs: 'implement',
  review: 'docs',
  commit: 'review',
  spec: null,
};

export function requirePreviousDone(phase: Phase, getStatus: (p: Phase) => PhaseStatus): void {
  const prev = PRECEDENCE[phase];
  if (prev !== null && getStatus(prev) !== 'done') {
    throw new GateError(`fase anterior '${prev}' não está done; não pode pular`);
  }
}

export interface SpecGateState {
  specMarkdown: string;
  criteriaAcIds: string[];
  assumptions: AssumptionRow[];
}

export interface GateResult {
  ok: boolean;
  errors: string[];
}

export function gateSpec(state: SpecGateState): GateResult {
  const errors: string[] = [];
  if (!state.specMarkdown.trim()) {
    errors.push('spec.md vazio ou ausente');
  }
  if (state.criteriaAcIds.length === 0) {
    errors.push('criteria.reg sem AC registrados');
  }
  for (const a of state.assumptions) {
    if (a.status === 'open' || a.status === 'aberto') {
      errors.push(`suposição/pergunta ${a.id} em aberto ('${a.status}') — resolva antes`);
    }
  }
  return { ok: errors.length === 0, errors };
}

export function gateTests(hasTest: (acId: string) => boolean, acIds: string[]): GateResult {
  const errors: string[] = [];
  for (const ac of acIds) {
    if (!hasTest(ac)) {
      errors.push(`AC ${ac} sem teste registrado em trace.tsv (escreva o teste ANTES do código)`);
    }
  }
  return { ok: errors.length === 0, errors };
}

export function gateDocs(acIds: string[], docsMentions: (acId: string) => boolean): GateResult {
  const errors: string[] = [];
  for (const ac of acIds) {
    if (!docsMentions(ac)) {
      errors.push(`docs não cita ${ac}`);
    }
  }
  return { ok: errors.length === 0, errors };
}

export function gateReview(deep: string, constitutionOk: boolean): GateResult {
  const errors: string[] = [];
  if (deep !== 'approved' && deep !== 'approved-suggestions') {
    errors.push(`deep review não aprovado (deep=${deep})`);
  }
  if (!constitutionOk) {
    errors.push('constituição violada na spec');
  }
  return { ok: errors.length === 0, errors };
}

export function gateCommit(approved: boolean): GateResult {
  const errors: string[] = [];
  if (!approved) {
    errors.push('spec não aprovada (aprovação pendente)');
  }
  return { ok: errors.length === 0, errors };
}
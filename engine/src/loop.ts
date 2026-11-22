import type { EscalationReason, LoopConfig, StallReport } from '@specs/shared';

export const DEFAULT_MAX_ITERATIONS = 3;

export class LoopLimitError extends Error {
  override readonly name = 'LoopLimitError';

  constructor(maxIterations: number) {
    super(`Teto de iterações automáticas atingido (${maxIterations}). Escalar ao humano.`);
  }
}

export class EscalationError extends Error {
  override readonly name = 'EscalationError';

  constructor(message: string) {
    super(message);
  }
}

export interface IterationEvaluation {
  shouldContinue: boolean;
  needsHuman: boolean;
  reason?: 'loop-limit';
}

export function evaluateIteration(opts: {
  attempt: number;
  config: LoopConfig;
}): IterationEvaluation {
  if (opts.attempt >= opts.config.maxIterations) {
    return { shouldContinue: false, needsHuman: true, reason: 'loop-limit' };
  }
  return { shouldContinue: true, needsHuman: false };
}

export function buildStallReport(input: {
  failedAc?: string;
  failingCommand?: string;
  failingOutput?: string;
  unresolvedFindings: string[];
  iterations: number;
}): StallReport {
  return {
    failedAc: input.failedAc,
    failingCommand: input.failingCommand,
    failingOutput: input.failingOutput,
    unresolvedFindings: input.unresolvedFindings,
    iterations: input.iterations,
  };
}

export interface EscalationDecision {
  escalation: EscalationReason;
  action: 'reopen-f0' | 'needs-human' | 'retry';
}

export function decideEscalation(input: {
  stall: StallReport;
  acIsAmbiguous: boolean;
  testMismatch?: boolean;
}): EscalationDecision {
  if (input.acIsAmbiguous) {
    return { escalation: 'ac-ambiguous', action: 'reopen-f0' };
  }
  if (input.testMismatch === true) {
    return { escalation: 'test-mismatch', action: 'retry' };
  }
  return { escalation: 'loop-limit', action: 'needs-human' };
}
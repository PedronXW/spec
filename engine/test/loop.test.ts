import { describe, expect, it } from 'vitest';
import {
  DEFAULT_MAX_ITERATIONS,
  buildStallReport,
  decideEscalation,
  evaluateIteration,
} from '../src/loop.js';

describe('evaluateIteration', () => {
  it('continues while under the limit', () => {
    const result = evaluateIteration({
      attempt: 0,
      config: { maxIterations: DEFAULT_MAX_ITERATIONS },
    });
    expect(result).toEqual({ shouldContinue: true, needsHuman: false });
  });

  it('continues on the attempt before the limit', () => {
    const result = evaluateIteration({
      attempt: 2,
      config: { maxIterations: DEFAULT_MAX_ITERATIONS },
    });
    expect(result).toEqual({ shouldContinue: true, needsHuman: false });
  });

  it('flags needsHuman when attempt reaches the limit', () => {
    const result = evaluateIteration({
      attempt: 3,
      config: { maxIterations: DEFAULT_MAX_ITERATIONS },
    });
    expect(result).toEqual({
      shouldContinue: false,
      needsHuman: true,
      reason: 'loop-limit',
    });
  });
});

describe('buildStallReport', () => {
  it('builds a fully populated report', () => {
    const report = buildStallReport({
      failedAc: 'AC-001',
      failingCommand: 'pnpm test',
      failingOutput: '1 failed',
      unresolvedFindings: ['agente-3'],
      iterations: 3,
    });
    expect(report).toEqual({
      failedAc: 'AC-001',
      failingCommand: 'pnpm test',
      failingOutput: '1 failed',
      unresolvedFindings: ['agente-3'],
      iterations: 3,
    });
  });

  it('builds a minimal report with optional fields omitted', () => {
    const report = buildStallReport({
      unresolvedFindings: [],
      iterations: 0,
    });
    expect(report.failedAc).toBeUndefined();
    expect(report.failingCommand).toBeUndefined();
    expect(report.failingOutput).toBeUndefined();
    expect(report.unresolvedFindings).toEqual([]);
    expect(report.iterations).toBe(0);
  });
});

describe('decideEscalation', () => {
  it('reopens F0 when the AC is ambiguous', () => {
    const result = decideEscalation({
      stall: buildStallReport({ unresolvedFindings: [], iterations: 1 }),
      acIsAmbiguous: true,
    });
    expect(result).toEqual({ escalation: 'ac-ambiguous', action: 'reopen-f0' });
  });

  it('needs human when the loop limit is reached without mismatch', () => {
    const result = decideEscalation({
      stall: buildStallReport({ unresolvedFindings: [], iterations: 3 }),
      acIsAmbiguous: false,
    });
    expect(result).toEqual({ escalation: 'loop-limit', action: 'needs-human' });
  });

  it('retries when the test does not reflect intent', () => {
    const result = decideEscalation({
      stall: buildStallReport({ unresolvedFindings: [], iterations: 2 }),
      acIsAmbiguous: false,
      testMismatch: true,
    });
    expect(result).toEqual({ escalation: 'test-mismatch', action: 'retry' });
  });
});
import { describe, it, expect } from 'vitest';
import {
  PRECEDENCE,
  requirePreviousDone,
  gateSpec,
  gateTests,
  gateDocs,
  gateReview,
  gateCommit,
  GateError,
} from '../src/gates.js';
import type { AssumptionRow, PhaseStatus } from '@specs/shared';

const statusAllDone: (p: string) => PhaseStatus = () => 'done';

describe('PRECEDENCE', () => {
  it('define a fase anterior obrigatória de cada fase', () => {
    expect(PRECEDENCE.tests).toBe('spec');
    expect(PRECEDENCE.implement).toBe('tests');
    expect(PRECEDENCE.docs).toBe('implement');
    expect(PRECEDENCE.review).toBe('docs');
    expect(PRECEDENCE.commit).toBe('review');
    expect(PRECEDENCE.spec).toBeNull();
  });
});

describe('requirePreviousDone', () => {
  it('não lança quando a anterior está done', () => {
    expect(() => requirePreviousDone('implement', statusAllDone)).not.toThrow();
  });

  it('não lança para spec (sem precedente)', () => {
    expect(() => requirePreviousDone('spec', statusAllDone)).not.toThrow();
  });

  it('lança GateError quando a anterior não está done', () => {
    const st: (p: string) => PhaseStatus = (p) => (p === 'spec' ? 'pending' : 'done');
    expect(() => requirePreviousDone('tests', st)).toThrow(GateError);
    expect(() => requirePreviousDone('tests', st)).toThrow(/não está done/);
  });
});

describe('gateSpec', () => {
  const okAssumptions: AssumptionRow[] = [{ id: 'A-001', kind: 'A', status: 'confirmed', text: 'x' }];

  it('passa com spec, AC e assumptions resolvidas', () => {
    const r = gateSpec({ specMarkdown: '# spec', criteriaAcIds: ['AC-001'], assumptions: okAssumptions });
    expect(r.ok).toBe(true);
    expect(r.errors).toHaveLength(0);
  });

  it('falha com spec vazio', () => {
    const r = gateSpec({ specMarkdown: '   ', criteriaAcIds: ['AC-001'], assumptions: okAssumptions });
    expect(r.ok).toBe(false);
    expect(r.errors.join()).toContain('spec.md');
  });

  it('falha sem AC', () => {
    const r = gateSpec({ specMarkdown: '# spec', criteriaAcIds: [], assumptions: okAssumptions });
    expect(r.ok).toBe(false);
    expect(r.errors.join()).toContain('AC');
  });

  it('falha com assumption aberta (open e aberto)', () => {
    for (const status of ['open', 'aberto'] as const) {
      const r = gateSpec({
        specMarkdown: '# spec',
        criteriaAcIds: ['AC-001'],
        assumptions: [{ id: 'Q-001', kind: 'Q', status, text: 'x' }],
      });
      expect(r.ok).toBe(false);
      expect(r.errors.join()).toContain('Q-001');
    }
  });
});

describe('gateTests', () => {
  it('passa quando cada AC tem teste', () => {
    const r = gateTests((ac) => ac === 'AC-001' || ac === 'AC-002', ['AC-001', 'AC-002']);
    expect(r.ok).toBe(true);
  });

  it('falha quando algum AC não tem teste', () => {
    const r = gateTests((ac) => ac === 'AC-001', ['AC-001', 'AC-002']);
    expect(r.ok).toBe(false);
    expect(r.errors.join()).toContain('AC-002');
  });
});

describe('gateDocs', () => {
  it('passa quando docs cita cada AC', () => {
    const r = gateDocs(['AC-001', 'AC-002'], (ac) => ac === 'AC-001' || ac === 'AC-002');
    expect(r.ok).toBe(true);
  });

  it('falha quando docs não cita um AC', () => {
    const r = gateDocs(['AC-001', 'AC-002'], (ac) => ac === 'AC-001');
    expect(r.ok).toBe(false);
    expect(r.errors.join()).toContain('AC-002');
  });
});

describe('gateReview', () => {
  it('passa com deep aprovado e constituição ok', () => {
    expect(gateReview('approved', true).ok).toBe(true);
    expect(gateReview('approved-suggestions', true).ok).toBe(true);
  });

  it('falha com deep não aprovado', () => {
    expect(gateReview('changes-required', true).ok).toBe(false);
    expect(gateReview('not-run', true).ok).toBe(false);
  });

  it('falha com constituição violada', () => {
    expect(gateReview('approved', false).ok).toBe(false);
  });
});

describe('gateCommit', () => {
  it('passa com aprovação', () => {
    expect(gateCommit(true).ok).toBe(true);
  });

  it('falha sem aprovação', () => {
    expect(gateCommit(false).ok).toBe(false);
  });
});
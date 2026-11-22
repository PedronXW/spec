import { describe, expect, it } from 'vitest';
import { assessAc, consolidateQuestions, refineAc } from '../src/f0.js';

describe('assessAc', () => {
  it('marks a concrete outcome as measurable', () => {
    const result = assessAc('o login retorna uma mensagem de erro quando as credenciais são inválidas', 'AC-001');
    expect(result.measurable).toBe(true);
    expect(result.vague).toBe(false);
  });

  it('marks an AC with a comparable predicate as measurable', () => {
    const result = assessAc('o sistema valida o valor esperado no campo', 'AC-002');
    expect(result.measurable).toBe(true);
  });

  it('marks a very short AC as vague', () => {
    const result = assessAc('login', 'AC-003');
    expect(result.measurable).toBe(false);
    expect(result.vague).toBe(true);
  });

  it('marks a vague adjective-only AC as vague', () => {
    const result = assessAc('uma interface bonita', 'AC-004');
    expect(result.measurable).toBe(false);
    expect(result.vague).toBe(true);
  });

  it('marks a vague word as vague even when it has verbs', () => {
    const result = assessAc('o site deve ser rápido e fluido', 'AC-005');
    expect(result.vague).toBe(true);
  });
});

describe('consolidateQuestions', () => {
  it('builds a single block with A/B options for vague ACs', () => {
    const block = consolidateQuestions([
      { acId: 'AC-001', measurable: false, vague: true },
      { acId: 'AC-002', measurable: false, vague: true },
    ]);
    expect(block).toContain('A) AC-001');
    expect(block).toContain('B) AC-002');
    expect(block).not.toContain('CONFIRMA');
  });

  it('includes CONFIRMA instruction for inferable ACs', () => {
    const block = consolidateQuestions([
      { acId: 'AC-001', measurable: true, vague: false, inferredText: 'mostra erro' },
    ]);
    expect(block).toContain('CONFIRMA');
    expect(block).toContain('AC-001: mostra erro');
  });

  it('returns an empty string for an empty assessment list', () => {
    expect(consolidateQuestions([])).toBe('');
  });
});

describe('refineAc', () => {
  it('transforms a vague phrase into a concrete verb + expected message', () => {
    const refined = refineAc('AC-001', 'login bonito');
    expect(refined).toContain('login bonito');
    expect(refined).toContain('apresentar mensagem de erro');
    expect(refined).toContain('AC-001');
  });

  it('guards an empty text', () => {
    const refined = refineAc('AC-002', '');
    expect(refined).toContain('exige descrição detalhada');
  });

  it('truncates overlong text', () => {
    const long = 'x'.repeat(80);
    const refined = refineAc('AC-003', long);
    expect(refined).toContain('…');
    expect(refined.length).toBeLessThan(120);
  });
});
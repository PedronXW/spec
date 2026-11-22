import { describe, it, expect } from 'vitest';
import { resolveStrategy, requiresTestsBeforeCode, describeStrategy, UnsupportedStrategyError } from '../src/strategy.js';
import type { TestStrategyLevel } from '@specs/shared';

describe('resolveStrategy', () => {
  it('retorna strict-tdd por padrão para feature', () => {
    expect(resolveStrategy('feature')).toBe('strict-tdd');
  });

  it('retorna strict-tdd por padrão para bugfix', () => {
    expect(resolveStrategy('bugfix')).toBe('strict-tdd');
  });

  it('respeita o override fornecido', () => {
    expect(resolveStrategy('feature', 'verification')).toBe('verification');
    expect(resolveStrategy('bugfix', 'verification')).toBe('verification');
  });
});

describe('requiresTestsBeforeCode', () => {
  it('strict-tdd exige testes antes', () => {
    expect(requiresTestsBeforeCode('strict-tdd')).toBe(true);
  });

  it('verification não exige testes antes', () => {
    expect(requiresTestsBeforeCode('verification')).toBe(false);
  });

  it('lança UnsupportedStrategyError para nível inválido', () => {
    expect(() => requiresTestsBeforeCode('invalid' as TestStrategyLevel)).toThrow(UnsupportedStrategyError);
  });
});

describe('describeStrategy', () => {
  it('descreve strict-tdd', () => {
    expect(describeStrategy('strict-tdd')).toContain('red → green');
  });

  it('descreve verification', () => {
    expect(describeStrategy('verification')).toContain('verificação');
  });

  it('lança UnsupportedStrategyError para nível inválido', () => {
    expect(() => describeStrategy('invalid' as TestStrategyLevel)).toThrow(UnsupportedStrategyError);
  });
});
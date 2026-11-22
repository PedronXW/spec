import type { TestStrategyLevel } from '@specs/shared';

export class UnsupportedStrategyError extends Error {
  override readonly name = 'UnsupportedStrategyError';

  constructor(level: string) {
    super(`Estratégia de teste não suportada: ${level}`);
  }
}

export function resolveStrategy(
  kind: 'feature' | 'bugfix',
  override?: TestStrategyLevel,
): TestStrategyLevel {
  if (override !== undefined) {
    return override;
  }
  void kind;
  return 'strict-tdd';
}

export function requiresTestsBeforeCode(level: TestStrategyLevel): boolean {
  switch (level) {
    case 'strict-tdd':
      return true;
    case 'verification':
      return false;
    default:
      throw new UnsupportedStrategyError(level);
  }
}

export function describeStrategy(level: TestStrategyLevel): string {
  switch (level) {
    case 'strict-tdd':
      return 'Escrever testes antes do código e evoluir em red → green.';
    case 'verification':
      return 'Manter uma suíte de verificação e checks, sem exigir TDD.';
    default:
      throw new UnsupportedStrategyError(level);
  }
}
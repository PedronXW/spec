import { describe, it, expect, vi } from 'vitest';
import type { AgentContext } from '@specs/shared';
import { OpenCodeDriver, buildPrompt, type ExecFn } from '../src/opencode-driver.js';

function makeCtx(overrides: Partial<AgentContext> = {}): AgentContext {
  return {
    specPath: 'spec.md',
    acs: ['AC-001: listar tarefas', 'AC-002: marcar como feita'],
    designRefs: ['docs/design.md'],
    projectProfilePath: 'profile.md',
    agentContextPath: undefined,
    specread: { entries: ['src/', 'spec.md'], immutableBlocked: ['.env'] },
    worktreePath: '/tmp/wt',
    testStrategy: 'strict-tdd',
    ...overrides,
  };
}

describe('buildPrompt', () => {
  it('contém ACs, design refs, passo, instrução adicional e regra de segurança', () => {
    const ctx = makeCtx();
    const prompt = buildPrompt('implement', ctx, 'adicione testes para os ACs');

    expect(prompt).toContain('AC-001: listar tarefas');
    expect(prompt).toContain('AC-002: marcar como feita');
    expect(prompt).toContain('docs/design.md');
    expect(prompt).toContain('implement');
    expect(prompt).toContain('adicione testes para os ACs');
    expect(prompt).toContain('NÃO leia arquivos fora do specread');
    expect(prompt).toContain('NUNCA abra .env ou segredos');
  });

  it('não contém detalhes do código do worktree', () => {
    const ctx = makeCtx();
    const prompt = buildPrompt('tests', ctx, 'escreva testes');
    expect(prompt).not.toContain('console.log');
    expect(prompt).not.toContain('function ');
  });
});

describe('OpenCodeDriver.available', () => {
  it('usa detectFn injetada (false)', () => {
    const driver = new OpenCodeDriver({ detectFn: () => false });
    expect(driver.available()).toBe(false);
  });

  it('usa detectFn injetada (true)', () => {
    const driver = new OpenCodeDriver({ detectFn: () => true });
    expect(driver.available()).toBe(true);
  });
});

describe('OpenCodeDriver.runStep', () => {
  it('exitCode 0 → ok true e summary "etapa concluída"', async () => {
    const ctx = makeCtx();
    const execFn = vi.fn<ExecFn>(async () => ({ exitCode: 0, output: 'ok' }));
    const driver = new OpenCodeDriver({ execFn });

    const result = await driver.runStep('implement', ctx, 'instrução');

    expect(result.ok).toBe(true);
    expect(result.summary).toBe('etapa concluída');
    expect(result.exitCode).toBe(0);
  });

  it('exitCode 1 → ok false', async () => {
    const ctx = makeCtx();
    const execFn = vi.fn<ExecFn>(async () => ({ exitCode: 1, output: 'erro' }));
    const driver = new OpenCodeDriver({ execFn });

    const result = await driver.runStep('implement', ctx, 'instrução');

    expect(result.ok).toBe(false);
    expect(result.summary).toBe('etapa falhou');
  });

  it('chama execFn com ["run", prompt] e cwd = worktreePath', async () => {
    const ctx = makeCtx();
    const execFn = vi.fn<ExecFn>(async () => ({ exitCode: 0, output: 'ok' }));
    const driver = new OpenCodeDriver({ execFn });

    await driver.runStep('tests', ctx, 'instrução');

    const prompt = buildPrompt('tests', ctx, 'instrução');
    expect(execFn).toHaveBeenCalledWith('opencode', ['run', prompt], {
      cwd: ctx.worktreePath,
      timeoutMs: 600_000,
    });
  });
});
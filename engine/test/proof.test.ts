import { describe, it, expect } from 'vitest';
import { detectSkipped, evaluateProof, proof, runProofCommand, ProofExecutionError } from '../src/proof.js';
import type { TraceRow } from '@specs/shared';

describe('detectSkipped', () => {
  it('detecta marcadores de skip em várias linguagens', () => {
    expect(detectSkipped('1 skipped')).toBe(true);
    expect(detectSkipped('pulado')).toBe(true);
    expect(detectSkipped('1 pending')).toBe(true);
    expect(detectSkipped('xit("x")')).toBe(true);
    expect(detectSkipped('it.skip("x")')).toBe(true);
    expect(detectSkipped('describe.skip("x")')).toBe(true);
    expect(detectSkipped('@pytest.mark.skip')).toBe(true);
    expect(detectSkipped('@Disabled')).toBe(true);
    expect(detectSkipped('DISABLED')).toBe(true);
  });

  it('não acusa skip quando não há', () => {
    expect(detectSkipped('all tests passed')).toBe(false);
  });
});

describe('evaluateProof', () => {
  it('falha quando exit != 0', () => {
    expect(evaluateProof(1, 'x', { strict: true })).toEqual({ ok: false, reason: 'failed' });
  });

  it('skipped-not-proof em strict com skip', () => {
    expect(evaluateProof(0, '1 skipped', { strict: true })).toEqual({ ok: false, reason: 'skipped-not-proof' });
  });

  it('ok em strict sem skip', () => {
    expect(evaluateProof(0, 'all pass', { strict: true }).ok).toBe(true);
  });

  it('ok em não-strict mesmo com skip', () => {
    expect(evaluateProof(0, '1 skipped', { strict: false }).ok).toBe(true);
  });
});

describe('runProofCommand', () => {
  it('executa comando com exit 0', async () => {
    const r = await runProofCommand('node -e "console.log(1+1)"', { cwd: process.cwd() });
    expect(r.exitCode).toBe(0);
    expect(r.output).toContain('2');
  });

  it('captura exit != 0', async () => {
    const r = await runProofCommand('node -e "process.exit(3)"', { cwd: process.cwd() });
    expect(r.exitCode).toBe(3);
  });

  it('lança ProofExecutionError quando o processo não inicia', async () => {
    await expect(runProofCommand('node -e "throw 1"', { cwd: '/caminho/que/nao/existe' })).rejects.toThrow(
      ProofExecutionError,
    );
  });
});

describe('proof', () => {
  const entries: TraceRow[] = [
    { acId: 'AC-001', testCommand: 't1', taskId: 'T-SPEC', status: 'proven', sha: '', strict: 0 },
    { acId: 'AC-002', testCommand: 't2', taskId: 'T-SPEC', status: 'proven', sha: '', strict: 0 },
  ];

  it('todas passam → ok', async () => {
    const r = await proof(entries, { strict: true }, async () => ({ exitCode: 0, output: 'ok' }));
    expect(r.ok).toBe(true);
    expect(r.results.every((x) => x.ok)).toBe(true);
  });

  it('falha com skip em strict', async () => {
    const r = await proof(entries, { strict: true }, async () => ({ exitCode: 0, output: '1 skipped' }));
    expect(r.ok).toBe(false);
    expect(r.results[0]?.reason).toBe('skipped-not-proof');
  });

  it('marca erro quando o runner falha', async () => {
    const r = await proof(entries, { strict: true }, async () => {
      throw new Error('boom');
    });
    expect(r.ok).toBe(false);
    expect(r.results[0]?.reason).toBe('error');
  });
});
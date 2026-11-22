import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { execFileSync, spawn } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync, mkdirSync, existsSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

// Smoke end-to-end via CLI — espelha o contrato do antigo smoke.sh (bash).
const BIN = join(__dirname, '..', 'dist', 'cli.js');

function run(args: string[], cwd: string): { stdout: string; code: number } {
  try {
    const stdout = execFileSync(process.execPath, [BIN, ...args], { cwd, encoding: 'utf8' });
    return { stdout, code: 0 };
  } catch (e) {
    const err = e as { stdout?: string; status?: number };
    return { stdout: err.stdout ?? '', code: err.status ?? 1 };
  }
}

describe('smoke e2e (contrato M0)', () => {
  let dir: string;
  let fidDir: string;

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), 'specs-smoke-'));
    run(['init'], dir);
    expect(existsSync(join(dir, '.spec', 'constitution.md'))).toBe(true);

    const r = run(['new', 'Inscrição de alunos'], dir);
    expect(r.code).toBe(0);
    const f = readdirSync(join(dir, '.spec', 'features')).find((e) => e.startsWith('F-001-'))!;
    fidDir = f;
  });

  afterAll(() => {
    rmSync(dir, { recursive: true, force: true });
  });

  it('gate spec falha com criteria vazio (F0)', () => {
    const r = run(['gate', 'F-001', 'spec'], dir);
    expect(r.code).not.toBe(0);
  });

  it('preenche spec e gate spec passa', () => {
    const fd = join(dir, '.spec', 'features', fidDir);
    writeFileSync(join(fd, 'spec.md'), '# F-001\n\n## Histórias\n- U-001 — Como secretária, quero cadastrar inscrição.\n\n## Critérios\n- AC-001\n- AC-002\n');
    writeFileSync(join(fd, 'criteria.reg'), 'AC-001\tU-001\tCPF válido aceito\tT-SPEC\nAC-002\tU-001\tCPF inválido recusado\tT-SPEC\n');
    writeFileSync(join(fd, 'assumptions.reg'), 'A-001\tA\tconfirmed\tAmbiente autenticado\n');
    const r = run(['gate', 'F-001', 'spec'], dir);
    expect(r.code).toBe(0);
  });

  it('gate tests falha sem prova, passa com prova (TDD)', () => {
    let r = run(['gate', 'F-001', 'tests'], dir);
    expect(r.code).not.toBe(0);
    // escreve testes ANTES (no working dir real: simula via arquivo de teste que sempre passa)
    const tdir = join(dir, 'src');
    mkdirSync(tdir, { recursive: true });
    writeFileSync(join(tdir, 'test.js'), "console.log('ok')\n");
    r = run(['prove', 'F-001', 'AC-001', 'node src/test.js', 'T-SPEC'], dir);
    expect(r.code).toBe(0);
    r = run(['prove', 'F-001', 'AC-002', 'node src/test.js', 'T-SPEC'], dir);
    expect(r.code).toBe(0);
    r = run(['gate', 'F-001', 'tests'], dir);
    expect(r.code).toBe(0);
  });

  it('proof roda e passa (veredito mecânico)', () => {
    const r = run(['proof', 'F-001'], dir);
    expect(r.stdout).toContain('PROVA VERDITO: PASS');
  });

  it('reconcile e constitution ok', () => {
    const rec = run(['reconcile', 'F-001'], dir);
    expect(rec.code).toBe(0);
    const con = run(['constitution', 'scan'], dir);
    expect(con.stdout).toContain('respeitada');
  });

  it('serve responde /health', async () => {
    const port = 7399;
    const child = spawn(process.execPath, [BIN, 'serve', '--port', String(port)], { cwd: dir });
    await new Promise((res) => setTimeout(res, 400));
    try {
      const resp = await fetch(`http://localhost:${port}/health`);
      const body = (await resp.json()) as { ok: boolean };
      expect(body.ok).toBe(true);
    } finally {
      child.kill();
    }
  }, 10000);
});
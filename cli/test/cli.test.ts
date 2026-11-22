import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync, readFileSync, existsSync, mkdirSync, writeFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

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

describe('cli integration', () => {
  let dir: string;

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), 'specs-cli-'));
  });

  afterAll(() => {
    rmSync(dir, { recursive: true, force: true });
  });

  it('version', () => {
    const r = run(['version'], dir);
    expect(r.stdout.trim()).toMatch(/^specs \d+\.\d+\.\d+$/);
  });

  it('init cria .spec/', () => {
    run(['init'], dir);
    expect(existsSync(join(dir, '.spec', 'constitution.md'))).toBe(true);
    expect(existsSync(join(dir, '.spec', 'lessons.md'))).toBe(true);
    expect(existsSync(join(dir, '.spec', 'features'))).toBe(true);
  });

  it('new cria feature F-001', () => {
    const r = run(['new', 'Inscrição de alunos'], dir);
    expect(r.code).toBe(0);
    const entries = readdirSync(join(dir, '.spec', 'features'));
    const fidDir = entries.find((e) => e.startsWith('F-001-'));
    expect(fidDir).toBeTruthy();
    const fd = join(dir, '.spec', 'features', fidDir!);
    expect(existsSync(join(fd, 'spec.md'))).toBe(true);
    expect(existsSync(join(fd, 'criteria.reg'))).toBe(true);
  });

  it('gate spec falha com criteria vazio, passa preenchido', () => {
    const fidDir = readdirSync(join(dir, '.spec', 'features')).find((e) => e.startsWith('F-001-'))!;
    const fd = join(dir, '.spec', 'features', fidDir);
    const fail = run(['gate', 'F-001', 'spec'], dir);
    expect(fail.code).not.toBe(0);
    writeFileSync(join(fd, 'spec.md'), '# F-001\n## Critérios\n- AC-001\n');
    writeFileSync(join(fd, 'criteria.reg'), 'AC-001\tU-001\tdesc\tT-SPEC\n');
    writeFileSync(join(fd, 'assumptions.reg'), 'A-001\tA\tconfirmed\tok\n');
    const ok = run(['gate', 'F-001', 'spec'], dir);
    expect(ok.code).toBe(0);
  });

  it('prove + proof', () => {
    const r = run(['prove', 'F-001', 'AC-001', 'node -e "process.exit(0)"', 'T-SPEC'], dir);
    expect(r.code).toBe(0);
    const p = run(['proof', 'F-001'], dir);
    expect(p.stdout).toContain('PASS');
    expect(p.stdout).toContain('PROVA VERDITO: PASS');
  });

  it('reconcile', () => {
    const r = run(['reconcile', 'F-001'], dir);
    expect(r.stdout).toContain('#verdict');
  });

  it('recon analisa o projeto (hypothesis)', () => {
    const r = run(['recon'], dir);
    expect(r.stdout).toContain('hypothesis\ttrue');
    expect(r.stdout).toContain('#rules');
  });

  it('comando desconhecido → exit 2', () => {
    const r = run(['xyz'], dir);
    expect(r.code).toBe(2);
  });
});
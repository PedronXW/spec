import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync, mkdirSync, existsSync, readdirSync, readFileSync } from 'node:fs';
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

function git(cwd: string, ...args: string[]): void {
  execFileSync('git', args, { cwd, encoding: 'utf8', stdio: 'ignore' });
}

describe('pipeline completo (gated commit)', () => {
  let dir: string;
  let fd: string;

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), 'specs-pipe-'));
    git(dir, 'init', '-q');
    git(dir, 'config', 'user.email', 't@test');
    git(dir, 'config', 'user.name', 't');
    git(dir, 'commit', '--allow-empty', '-qm', 'init');
    run(['init'], dir);
    run(['new', 'Login de usuário'], dir);
    fd = join(dir, '.spec', 'features', readdirSync(join(dir, '.spec', 'features')).find((e) => e.startsWith('F-001-'))!);
    writeFileSync(join(fd, 'spec.md'), '# F-001\n## Critérios\n- AC-001\n');
    writeFileSync(join(fd, 'criteria.reg'), 'AC-001\tU-001\td\tT-SPEC\n');
    writeFileSync(join(fd, 'assumptions.reg'), 'A-001\tA\tconfirmed\tok\n');
    mkdirSync(join(dir, 'src'), { recursive: true });
    writeFileSync(join(dir, 'src', 't.js'), "console.log('ok')\n");
  });

  afterAll(() => {
    rmSync(dir, { recursive: true, force: true });
  });

  it('gate spec/tests e proof passam', () => {
    expect(run(['gate', 'F-001', 'spec'], dir).code).toBe(0);
    run(['prove', 'F-001', 'AC-001', 'node src/t.js', 'T-SPEC'], dir);
    expect(run(['gate', 'F-001', 'tests'], dir).code).toBe(0);
    expect(run(['proof', 'F-001'], dir).stdout).toContain('VERDITO: PASS');
  });

  it('commit falha sem aprovação', () => {
    expect(run(['commit', 'F-001'], dir).code).not.toBe(0);
  });

  it('review --approve + commit gated funciona', () => {
    const rev = run(['review', 'F-001', 'T-SPEC', '--deep=approved', '--approve'], dir);
    expect(rev.code).toBe(0);
    expect(rev.stdout).toContain('approved');
    expect(run(['commit', 'F-001'], dir).code).toBe(0);
    const log = execFileSync('git', ['log', '--oneline'], { cwd: dir, encoding: 'utf8' });
    expect(log).toMatch(/spec: F-001/);
  });

  it('phase lê e marca', () => {
    expect(run(['phase', 'F-001'], dir).stdout).toContain('spec');
    expect(run(['phase', 'F-001', 'review', 'done'], dir).code).toBe(0);
  });

  it('lesson sem âncora → exit 2; add anexa L-0001', () => {
    const sem = join(dir, 'sem.md');
    writeFileSync(sem, '## L-001\n- Lição: x\n');
    expect(run(['lesson', sem], dir).code).toBe(2);
    const com = join(dir, 'com.md');
    writeFileSync(com, '## L-001\n- Ancora: critério AC-001 da F-001 falhou\n- Lição: garantir fixture\n');
    expect(run(['lesson', 'add', com], dir).code).toBe(0);
    expect(readFileSync(join(dir, '.spec', 'lessons.md'), 'utf8')).toContain('L-0001');
  });
});
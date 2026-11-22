import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const BIN = join(__dirname, '..', 'dist', 'cli.js');

describe('specs serve (spec workspace)', () => {
  let dir: string;
  let port: number;
  let child: ReturnType<typeof spawn>;

  beforeAll(async () => {
    dir = mkdtempSync(join(tmpdir(), 'specs-serve-'));
    const { execFileSync } = await import('node:child_process');
    execFileSync(process.execPath, [BIN, 'init'], { cwd: dir, encoding: 'utf8' });
    port = 7481;
    child = spawn(process.execPath, [BIN, 'serve', '--port', String(port)], { cwd: dir });
    await new Promise((res) => setTimeout(res, 400));
  });

  afterAll(() => {
    child.kill();
    rmSync(dir, { recursive: true, force: true });
  });

  it('GET /features lista vazio inicialmente', async () => {
    const res = await fetch(`http://localhost:${port}/features`);
    const list = (await res.json()) as unknown[];
    expect(Array.isArray(list)).toBe(true);
  });

  it('POST /features cria feature e GET /features/:id mostra', async () => {
    const create = await fetch(`http://localhost:${port}/features`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        name: 'Login',
        specMarkdown: '# Login',
        criteria: [{ acId: 'AC-001', storyId: 'U-001', description: 'login bonito' }],
      }),
    });
    const created = (await create.json()) as { ok: boolean; id: string };
    expect(created.ok).toBe(true);
    expect(created.id).toBeTruthy();
    const view = await fetch(`http://localhost:${port}/features/${created.id}`);
    const body = (await view.json()) as { fid: string; acViolations: Array<{ ac: string }> };
    expect(body.fid).toBe(created.id);
    expect(body.acViolations.length).toBeGreaterThan(0);
  });
});
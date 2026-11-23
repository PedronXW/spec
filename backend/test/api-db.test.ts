import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import type { Server } from 'node:http';
import { prisma } from '../src/db.js';
import { Store } from '../src/store.js';
import { Queue } from '../src/queue.js';
import { F0Relay } from '../src/f0.js';
import { SpecsApi } from '../src/api.js';

const SECRET = 'test-secret';
const hasDb = Boolean(process.env.DATABASE_URL);

describe.skipIf(!hasDb)('api (auth + features no DB)', () => {
  let server: Server;
  let base: string;
  let projectId = '';

  beforeAll(async () => {
    const acme = await prisma.organization.findUnique({ where: { slug: 'acme' } });
    const project = await prisma.project.upsert({
      where: { orgId_slug: { orgId: acme!.id, slug: 'api-test' } },
      update: {},
      create: { orgId: acme!.id, name: 'Api Test', slug: 'api-test' },
    });
    projectId = project.id;

    const store = new Store();
    const queue = new Queue(store);
    const f0 = new F0Relay(store, { post: async () => 'c1', readReply: async () => null });
    const api = new SpecsApi({ store, queue, f0, softCap: 0, db: prisma, secret: SECRET });
    server = api.createServer();
    await new Promise<void>((res) => server.listen(0, res));
    const addr = server.address();
    base = `http://localhost:${typeof addr === 'object' && addr ? addr.port : 0}`;
  });

  afterAll(async () => {
    server.close();
    await prisma.feature.deleteMany({ where: { projectId } });
    await prisma.project.delete({ where: { id: projectId } });
  });

  function token(): Promise<string> {
    return fetch(`${base}/auth/login`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email: 'dev@specs.local', password: 'specs123' }),
    })
      .then((r) => r.json())
      .then((d: { token?: string }) => d.token ?? '');
  }

  it('login + me', async () => {
    const t = await token();
    expect(t).toBeTruthy();
    const res = await fetch(`${base}/auth/me`, { headers: { authorization: `Bearer ${t}` } });
    const body = (await res.json()) as { user?: { email: string } };
    expect(body.user?.email).toBe('dev@specs.local');
  });

  it('sem token → 401', async () => {
    const res = await fetch(`${base}/auth/me`);
    expect(res.status).toBe(401);
  });

  it('org acme + projetos', async () => {
    const t = await token();
    const res = await fetch(`${base}/orgs/acme`, { headers: { authorization: `Bearer ${t}` } });
    const body = (await res.json()) as { org?: { name: string }; membership?: { role: string } };
    expect(body.org?.name).toBe('Acme');
    expect(body.membership?.role).toBe('owner');
  });

  it('cria feature + lista + acs + status + start', async () => {
    const t = await token();
    const headers = { authorization: `Bearer ${t}`, 'content-type': 'application/json' };
    const create = await fetch(`${base}/projects/${projectId}/features`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ title: 'Login via API', story: 'U-001', kind: 'feature' }),
    });
    const created = (await create.json()) as { ok?: boolean; id: string; fid: string; title: string };
    expect(created.fid).toMatch(/^F-\d{3}$/);

    const ac = await fetch(`${base}/features/${created.id}/acs`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ label: 'AC-001', description: 'login retorna erro quando inválido' }),
    });
    expect((await ac.json()) as { label: string }).toMatchObject({ label: 'AC-001' });

    const start = await fetch(`${base}/features/${created.id}/start`, { method: 'POST', headers, body: '{}' });
    expect((await start.json()) as { ok: boolean }).toMatchObject({ ok: true });

    const status = await fetch(`${base}/features/${created.id}/status`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ status: 'AWAITING_REVIEW' }),
    });
    expect((await status.json()) as { ok: boolean }).toMatchObject({ ok: true });

    const got = await fetch(`${base}/features/${created.id}`, { headers });
    const view = (await got.json()) as { status: string; acs?: Array<{ label: string }> };
    expect(view.status).toBe('AWAITING_REVIEW');
    expect(view.acs?.some((a) => a.label === 'AC-001')).toBe(true);

    const list = await fetch(`${base}/projects/${projectId}/features`, { headers });
    const all = (await list.json()) as unknown[];
    expect(all.length).toBeGreaterThanOrEqual(1);
  });
});
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { createServer } from 'node:http';
import type { Server } from 'node:http';
import { SpecsClient, ApiError } from '../src/client.js';

function fakeBackend(): Server {
  return createServer((req, res) => {
    const send = (status: number, body: unknown) => {
      res.writeHead(status, { 'content-type': 'application/json' });
      res.end(JSON.stringify(body));
    };
    const url = new URL(req.url ?? '/', 'http://x');
    const parts = url.pathname.split('/').filter(Boolean);

    if (req.method === 'POST' && url.pathname === '/auth/login') {
      send(200, { token: 't1', user: { id: 'u1', email: 'dev@specs.local', role: 'owner' } });
      return;
    }
    if (req.method === 'GET' && url.pathname === '/auth/me') {
      send(200, { user: { id: 'u1', email: 'dev@specs.local', role: 'owner', memberships: [{ orgId: 'o1', role: 'owner' }] } });
      return;
    }
    if (req.method === 'GET' && url.pathname === '/orgs/acme') {
      send(200, { org: { name: 'Acme' }, projects: [{ id: 'p1', slug: 'job-hunter' }] });
      return;
    }
    if (req.method === 'GET' && parts[0] === 'projects' && parts[2] === 'features') {
      send(200, [{ fid: 'F-001', title: 'Login', status: 'AVAILABLE', kind: 'feature', acs: [], events: [] }]);
      return;
    }
    if (req.method === 'POST' && parts[0] === 'projects' && parts[2] === 'features') {
      send(200, { fid: 'F-002', id: 'f2', title: 'X', status: 'AVAILABLE', kind: 'feature', acs: [], events: [] });
      return;
    }
    if (req.method === 'GET' && parts[0] === 'features' && parts[1]) {
      if (parts[1] === 'nao-existe') {
        send(404, { ok: false, reason: 'not-found' });
        return;
      }
      send(200, { fid: 'F-002', id: parts[1], title: 'X', status: 'CLAIMED', kind: 'feature', acs: [], events: [] });
      return;
    }
    if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'start') {
      send(200, { ok: true });
      return;
    }
    if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'deliver') {
      send(200, { ok: true });
      return;
    }
    if (req.method === 'GET' && url.pathname === '/notifications') {
      send(200, [{ type: 'awaiting_review', message: 'x' }]);
      return;
    }
    send(404, { ok: false, reason: 'not-found' });
  });
}

describe('SpecsClient (fake backend)', () => {
  let server: Server;
  let client: SpecsClient;

  beforeAll(async () => {
    server = fakeBackend();
    await new Promise<void>((res) => server.listen(0, res));
    const port = (server.address() as { port: number }).port;
    client = new SpecsClient({ baseUrl: `http://127.0.0.1:${port}` });
  });

  afterAll(() => {
    server.close();
  });

  it('login guarda token e retorna usuário', async () => {
    const res = await client.login('dev@specs.local', 'specs123');
    expect(res.token).toBe('t1');
    expect(res.user.email).toBe('dev@specs.local');
  });

  it('me', async () => {
    const me = await client.me();
    expect(me.email).toBe('dev@specs.local');
  });

  it('org acme com projeto', async () => {
    const org = await client.org('acme');
    expect(org.org.name).toBe('Acme');
    expect(org.projects.some((p) => p.slug === 'job-hunter')).toBe(true);
  });

  it('features e createFeature', async () => {
    const list = await client.features('p1');
    expect(list[0]?.fid).toBe('F-001');
    const created = await client.createFeature('p1', 'X');
    expect(created.fid).toBe('F-002');
  });

  it('start, deliver, notifications', async () => {
    expect(await client.start('f2')).toMatchObject({ ok: true });
    expect(await client.deliver('f2', 'abc')).toMatchObject({ ok: true });
    const n = await client.notifications();
    expect(n.some((x) => x.type === 'awaiting_review')).toBe(true);
  });

  it('erro 404 lança ApiError', async () => {
    await expect(client.feature('nao-existe')).rejects.toThrow(ApiError);
  });
});
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import type { Server } from 'node:http';
import { Store } from '../src/store.js';
import { Queue } from '../src/queue.js';
import { F0Relay } from '../src/f0.js';
import { SpecsApi } from '../src/api.js';
import type { BackendFeature } from '../src/store.js';
import type { F0Bridge } from '../src/f0.js';

const bridge: F0Bridge = {
  post: async () => 'c1',
  readReply: async () => null,
};

describe('SpecsApi', () => {
  let server: Server;
  let base: string;
  let store: Store;

  beforeAll(async () => {
    store = new Store();
    const q = new Queue(store);
    const f0 = new F0Relay(store, bridge, { maxPolls: 1, delayMs: 1 });
    const api = new SpecsApi({ store, queue: q, f0, softCap: 0 });
    server = api.createServer();
    await new Promise<void>((res) => server.listen(0, res));
    const addr = server.address();
    base = `http://localhost:${typeof addr === 'object' && addr ? addr.port : 0}`;
    store.add({ id: 'F-001', boardTaskId: '10', title: 'Login', state: 'AVAILABLE', acs: ['AC-001'], designRefs: [] } satisfies BackendFeature);
  });

  afterAll(() => {
    server.close();
  });

  it('GET /health', async () => {
    const res = await fetch(`${base}/health`);
    expect((await res.json()) as { ok: boolean }).toEqual({ ok: true });
  });

  it('GET /tasks?available=1', async () => {
    const res = await fetch(`${base}/tasks?available=1`);
    const list = (await res.json()) as Array<{ id: string }>;
    expect(list.some((f) => f.id === 'F-001')).toBe(true);
  });

  it('POST /tasks/:id/claim', async () => {
    const res = await fetch(`${base}/tasks/F-001/claim`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ by: 'devA' }),
    });
    expect((await res.json()) as { ok: boolean }).toEqual({ ok: true });
    expect(store.get('F-001')?.claimedBy).toBe('devA');
  });

  it('POST /tasks/:id/review approve', async () => {
    const res = await fetch(`${base}/tasks/F-001/review`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ reviewer: 'devB', verdict: 'approve' }),
    });
    expect((await res.json()) as { ok: boolean }).toEqual({ ok: true });
    expect(store.get('F-001')?.state).toBe('APPROVED');
  });

  it('POST /tasks/:id/events', async () => {
    const res = await fetch(`${base}/tasks/F-001/events`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ type: 'building', step: 'implement' }),
    });
    expect((await res.json()) as { ok: boolean }).toEqual({ ok: true });
  });

  it('404 em rota desconhecida', async () => {
    const res = await fetch(`${base}/nada`);
    expect(res.status).toBe(404);
  });
});
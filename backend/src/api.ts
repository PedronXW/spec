import { createServer } from 'node:http';
import type { Server, IncomingMessage, ServerResponse } from 'node:http';
import type { FeatureEvent } from '@specs/shared';
import type { Store } from './store.js';
import type { Queue } from './queue.js';
import type { F0Relay } from './f0.js';
import { buildDeliverySummary } from './delivery.js';

// ---------------------------------------------------------------------------
// HTTP API (control-plane) — JSON over node:http, sem dependências
// ---------------------------------------------------------------------------

interface SpecsApiDeps {
  store: Store;
  queue: Queue;
  f0: F0Relay;
  softCap?: number;
  /** Chamado por POST /tasks/:id/process — retorna um status de processamento. */
  process?: (id: string, by: string) => Promise<string>;
}

function send(res: ServerResponse, status: number, body: unknown): void {
  res.writeHead(status, { 'content-type': 'application/json' });
  res.end(JSON.stringify(body));
}

function publicFeature(f: { id: string; boardTaskId: string; title: string; acs: string[]; designRefs: string[] }): object {
  return { id: f.id, boardTaskId: f.boardTaskId, title: f.title, acs: f.acs, designRefs: f.designRefs };
}

export class SpecsApi {
  constructor(private readonly deps: SpecsApiDeps) {}

  createServer(): Server {
    const softCap = this.deps.softCap ?? 0;
    return createServer((req, res) => {
      void this.handle(req, res, softCap);
    });
  }

  private async handle(req: IncomingMessage, res: ServerResponse, softCap: number): Promise<void> {
    const url = new URL(req.url ?? '/', 'http://specs.local');
    const parts = url.pathname.split('/').filter(Boolean);

    if (req.method === 'GET' && url.pathname === '/health') {
      send(res, 200, { ok: true });
      return;
    }

    if (req.method === 'GET' && parts[0] === 'tasks') {
      const avail = url.searchParams.get('available') === '1';
      const mine = url.searchParams.get('mine');
      if (avail) {
        send(res, 200, this.deps.store.listAvailable().map(publicFeature));
        return;
      }
      if (mine) {
        const list = this.deps.store
          .all()
          .filter((f) => f.claimedBy === mine)
          .map(publicFeature);
        send(res, 200, list);
        return;
      }
      send(res, 200, this.deps.store.all().map(publicFeature));
      return;
    }

    if (req.method === 'POST' && parts[0] === 'tasks' && parts[2] === 'claim') {
      const id = parts[1] ?? '';
      const body = (await readJson(req)) as { by?: string };
      const by = body.by ?? '';
      const decision = this.deps.queue.claim(id, by, softCap);
      if (!decision.ok) {
        send(res, 400, { ok: false, reason: decision.reason });
        return;
      }
      send(res, 200, { ok: true });
      return;
    }

    if (req.method === 'POST' && parts[0] === 'tasks' && parts[2] === 'review') {
      const id = parts[1] ?? '';
      const body = (await readJson(req)) as { reviewer?: string; verdict?: string };
      const feature = this.deps.store.get(id);
      if (!feature) {
        send(res, 404, { ok: false, reason: 'not-found' });
        return;
      }
      if (body.verdict === 'approve') {
        this.deps.store.assignReviewer(id, body.reviewer ?? '');
        this.deps.store.setState(id, 'APPROVED');
        send(res, 200, { ok: true });
        return;
      }
      if (body.verdict === 'request_changes') {
        this.deps.store.assignReviewer(id, body.reviewer ?? '');
        this.deps.store.setState(id, 'CHANGES_REQUESTED');
        send(res, 200, { ok: true });
        return;
      }
      send(res, 400, { ok: false, reason: 'verdict inválido' });
      return;
    }

    if (req.method === 'POST' && parts[0] === 'tasks' && parts[2] === 'process') {
      const id = parts[1] ?? '';
      const body = (await readJson(req)) as { by?: string };
      if (!this.deps.process) {
        send(res, 400, { ok: false, reason: 'sem orquestrador' });
        return;
      }
      const status = await this.deps.process(id, body.by ?? '');
      send(res, 200, { ok: true, status });
      return;
    }

    if (req.method === 'POST' && parts[0] === 'tasks' && parts[2] === 'events') {
      const event = (await readJson(req)) as FeatureEvent;
      this.deps.store.appendEvent(event);
      send(res, 200, { ok: true });
      return;
    }

    send(res, 404, { ok: false, reason: 'not-found' });
  }
}

function readJson(req: IncomingMessage): Promise<unknown> {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', (chunk: Buffer) => {
      data += chunk.toString();
    });
    req.on('end', () => {
      try {
        resolve(data ? JSON.parse(data) : {});
      } catch {
        reject(new Error('invalid json'));
      }
    });
    req.on('error', reject);
  });
}

export { buildDeliverySummary };
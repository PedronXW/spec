import { createServer } from 'node:http';
import type { Server, IncomingMessage, ServerResponse } from 'node:http';
import type { PrismaClient } from '@prisma/client';
import type { FeatureEvent } from '@specs/shared';
import type { Store } from './store.js';
import type { Queue } from './queue.js';
import type { F0Relay } from './f0.js';
import { buildDeliverySummary } from './delivery.js';
import { createAuthMiddleware } from './auth/middleware.js';
import type { AuthContext } from './auth/middleware.js';
import { SSEHub } from './sse.js';
import { Workflow } from './workflow.js';
import { listNotifications } from './repo/features.js';
import { webDashboardHtml } from './web.js';
import { activateTrial, subscribe, confirmPayment, subscriptionStatus, countSeats } from './billing/index.js';
import { handleLogin, handleRegister, handleDeviceToken, AuthError } from './auth/routes.js';
import {
  createFeature,
  getFeature,
  listFeatures,
  addAc,
  setFeatureStatus,
  addNotification,
  getOrgBySlug,
  getMembership,
} from './repo/index.js';

// ---------------------------------------------------------------------------
// HTTP API — JSON over node:http (sem dependências), rotas de auth + features
// ---------------------------------------------------------------------------

interface SpecsApiDeps {
  store: Store;
  queue: Queue;
  f0: F0Relay;
  softCap?: number;
  process?: (id: string, by: string) => Promise<string>;
  db?: PrismaClient;
  secret?: string;
  sse?: SSEHub;
  workflow?: Workflow;
}

function send(res: ServerResponse, status: number, body: unknown): void {
  res.writeHead(status, { 'content-type': 'application/json' });
  res.end(JSON.stringify(body));
}

function publicFeature(f: { id: string; boardTaskId: string; title: string; acs: string[]; designRefs: string[] }): object {
  return { id: f.id, boardTaskId: f.boardTaskId, title: f.title, acs: f.acs, designRefs: f.designRefs };
}

function featureJson(f: {
  id: string;
  fid: string;
  title: string;
  story: string;
  kind: string;
  status: string;
  claimedBy?: string | null;
  f0Status?: string | null;
  reviewerId?: string | null;
  branch?: string | null;
  deliverSha?: string | null;
  acs?: Array<{ label: string; description: string; status: string }>;
  events?: Array<{ type: string; createdAt: Date }>;
}): object {
  return {
    id: f.id,
    fid: f.fid,
    title: f.title,
    story: f.story,
    kind: f.kind,
    status: f.status,
    claimedBy: f.claimedBy,
    f0Status: f.f0Status,
    reviewerId: f.reviewerId,
    branch: f.branch,
    deliverSha: f.deliverSha,
    acs: f.acs?.map((a) => ({ label: a.label, description: a.description, status: a.status })),
    events: f.events?.map((e) => ({ type: e.type, at: e.createdAt })),
  };
}

export class SpecsApi {
  constructor(private readonly deps: SpecsApiDeps) {}

  createServer(): Server {
    const softCap = this.deps.softCap ?? 0;
    const auth = this.deps.db && this.deps.secret
      ? createAuthMiddleware({ db: this.deps.db!, secret: this.deps.secret! })
      : undefined;
    return createServer((req, res) => {
      void this.handle(req, res, softCap, auth);
    });
  }

  private async handle(
    req: IncomingMessage,
    res: ServerResponse,
    softCap: number,
    auth?: (req: IncomingMessage, res: ServerResponse, ctx: AuthContext, next: () => void) => Promise<void>,
  ): Promise<void> {
    const url = new URL(req.url ?? '/', 'http://specs.local');
    const parts = url.pathname.split('/').filter(Boolean);
    const db = this.deps.db;

    // health (público)
    if (req.method === 'GET' && url.pathname === '/health') {
      send(res, 200, { ok: true });
      return;
    }

    // dashboard web (público — faz o login no browser)
    if (req.method === 'GET' && url.pathname === '/dashboard') {
      res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
      res.end(webDashboardHtml());
      return;
    }

    // auth (público)
    if (db && req.method === 'POST' && url.pathname === '/auth/login') {
      try {
        const body = (await readJson(req)) as { email?: string; password?: string };
        const result = await handleLogin(db, { email: body.email ?? '', password: body.password ?? '' }, this.deps.secret ?? '');
        send(res, 200, result);
      } catch (e) {
        send(res, 401, { ok: false, reason: e instanceof AuthError ? e.message : 'erro' });
      }
      return;
    }
    if (db && req.method === 'POST' && url.pathname === '/auth/register') {
      try {
        const body = (await readJson(req)) as { email?: string; password?: string; name?: string };
        const result = await handleRegister(db, { email: body.email ?? '', password: body.password ?? '', name: body.name ?? '' }, this.deps.secret ?? '');
        send(res, 200, result);
      } catch (e) {
        send(res, 400, { ok: false, reason: e instanceof AuthError ? e.message : 'erro' });
      }
      return;
    }

    // rotas autenticadas (requerem DB + secret)
    if (db && auth) {
      const ctx: AuthContext = {};
      await auth(req, res, ctx, () => undefined);
      if (!ctx.user) {
        send(res, 401, { ok: false, reason: 'unauthorized' });
        return;
      }

      if (req.method === 'GET' && url.pathname === '/auth/me') {
        send(res, 200, { user: ctx.user });
        return;
      }

      if (req.method === 'GET' && url.pathname === '/notifications') {
        const list = await listNotifications(db, ctx.user!.id);
        send(res, 200, list);
        return;
      }

      if (req.method === 'GET' && url.pathname === '/notifications/stream') {
        if (this.deps.sse) {
          this.deps.sse.register(res);
          return;
        }
        send(res, 400, { ok: false, reason: 'sse não disponível' });
        return;
      }

      if (req.method === 'POST' && url.pathname === '/auth/device-token') {
        const body = (await readJson(req)) as { orgId?: string; name?: string };
        const token = await handleDeviceToken(db, { orgId: body.orgId ?? '', userId: ctx.user!.id, name: body.name });
        send(res, 200, token);
        return;
      }

      // billing (antes da rota genérica /orgs/:slug)
      if (req.method === 'GET' && parts[0] === 'orgs' && parts[1] && parts[2] === 'plan') {
        const org = await getOrgBySlug(db, parts[1] as string);
        if (!org) { send(res, 404, { ok: false, reason: 'not-found' }); return; }
        const sub = await subscriptionStatus(db, org.id);
        send(res, 200, sub ? { plan: sub.plan.code, status: sub.status, periodEnd: sub.periodEnd } : { plan: null, status: 'none' });
        return;
      }

      if (req.method === 'POST' && parts[0] === 'orgs' && parts[1] && parts[2] === 'trial') {
        const org = await getOrgBySlug(db, parts[1] as string);
        if (!org) { send(res, 404, { ok: false, reason: 'not-found' }); return; }
        const sub = await activateTrial(db, org.id);
        send(res, 200, { ok: true, status: sub.status, periodEnd: sub.periodEnd });
        return;
      }

      if (req.method === 'POST' && parts[0] === 'orgs' && parts[1] && parts[2] === 'subscribe') {
        const body = (await readJson(req)) as { plan?: string };
        const org = await getOrgBySlug(db, parts[1] as string);
        if (!org) { send(res, 404, { ok: false, reason: 'not-found' }); return; }
        const result = await subscribe(db, org.id, body.plan ?? 'pro');
        send(res, 200, { ok: true, url: result.url, externalRef: result.externalRef });
        return;
      }

      if (req.method === 'GET' && parts[0] === 'orgs' && parts[1] && parts[2] === 'seats') {
        const org = await getOrgBySlug(db, parts[1] as string);
        if (!org) { send(res, 404, { ok: false, reason: 'not-found' }); return; }
        const seats = await countSeats(db, org.id);
        send(res, 200, { seats });
        return;
      }

      if (req.method === 'GET' && parts[0] === 'orgs' && parts[1]) {
        const org = await getOrgBySlug(db, parts[1] as string);
        if (!org) {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        const membership = await getMembership(db, org.id, ctx.user!.id);
        if (!membership) {
          send(res, 403, { ok: false, reason: 'forbidden' });
          return;
        }
        send(res, 200, { org: { id: org.id, name: org.name, slug: org.slug, status: org.status }, projects: org.projects, membership: { role: membership.role } });
        return;
      }

      if (req.method === 'GET' && parts[0] === 'projects' && parts[2] === 'features') {
        const list = await listFeatures(db, parts[1] as string);
        send(res, 200, list.map(featureJson));
        return;
      }

      if (req.method === 'POST' && parts[0] === 'projects' && parts[2] === 'features') {
        const body = (await readJson(req)) as { title?: string; story?: string; kind?: 'feature' | 'bugfix'; boardTaskId?: string };
        if (!body.title) {
          send(res, 400, { ok: false, reason: 'title obrigatório' });
          return;
        }
        const feature = await createFeature(db, {
          projectId: parts[1] as string,
          title: body.title,
          story: body.story,
          kind: body.kind,
          boardTaskId: body.boardTaskId,
        });
        send(res, 201, featureJson(feature));
        return;
      }

      if (req.method === 'GET' && parts[0] === 'features' && parts[1]) {
        const f = await getFeature(db, parts[1] as string);
        if (!f) {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        send(res, 200, featureJson(f));
        return;
      }

      if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'acs') {
        const body = (await readJson(req)) as { label?: string; storyId?: string; description?: string };
        if (!body.label || !body.description) {
          send(res, 400, { ok: false, reason: 'label e description obrigatórios' });
          return;
        }
        const ac = await addAc(db, parts[1] as string, { label: body.label, storyId: body.storyId, description: body.description });
        send(res, 200, ac);
        return;
      }

      if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'status') {
        const body = (await readJson(req)) as { status?: string };
        if (!body.status) {
          send(res, 400, { ok: false, reason: 'status obrigatório' });
          return;
        }
        const f = await getFeature(db, parts[1] as string);
        if (!f) {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        await setFeatureStatus(db, f.id, body.status, { by: ctx.user!.id });
        if (body.status === 'AWAITING_REVIEW') {
          const message = `${f.fid}: pronto para revisão`;
          await addNotification(db, { featureId: f.id, type: 'awaiting_review', message });
          this.deps.sse?.broadcast({ type: 'awaiting_review', data: { featureId: f.id, fid: f.fid, message } });
        }
        send(res, 200, { ok: true, status: body.status });
        return;
      }

      if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'start') {
        const result = this.deps.workflow
          ? await this.deps.workflow.start(parts[1] as string, ctx.user!.id)
          : await setFeatureStatus(db, parts[1] as string, 'CLAIMED', { by: ctx.user!.id }).then(() => 'ok');
        if (result === 'not-found') {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        send(res, 200, { ok: true, status: 'CLAIMED' });
        return;
      }

      if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'build-report') {
        const body = (await readJson(req)) as { ok?: boolean; summary?: string };
        const result = this.deps.workflow
          ? await this.deps.workflow.reportBuild(parts[1] as string, body.ok ?? false, body.summary)
          : 'ok';
        if (result === 'not-found') {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        send(res, 200, { ok: true });
        return;
      }

      if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'approve') {
        const body = (await readJson(req)) as { reviewer?: string };
        const result = this.deps.workflow
          ? await this.deps.workflow.approve(parts[1] as string, body.reviewer ?? ctx.user!.id)
          : 'ok';
        if (result === 'not-found') {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        send(res, 200, { ok: true, status: 'APPROVED' });
        return;
      }

      if (req.method === 'POST' && parts[0] === 'features' && parts[1] && parts[2] === 'deliver') {
        const body = (await readJson(req)) as { sha?: string };
        const result = this.deps.workflow
          ? await this.deps.workflow.deliver(parts[1] as string, body.sha ?? '')
          : 'ok';
        if (result === 'not-found') {
          send(res, 404, { ok: false, reason: 'not-found' });
          return;
        }
        send(res, 200, { ok: true, status: 'DONE' });
        return;
      }
    }

    // ---- rotas legadas (in-memory tasks/*) ----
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
      const decision = this.deps.queue.claim(id, body.by ?? '', softCap);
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
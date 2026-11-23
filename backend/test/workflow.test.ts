import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { prisma } from '../src/db.js';
import { SSEHub } from '../src/sse.js';
import { Workflow } from '../src/workflow.js';
import { createFeature, getFeature, listNotifications } from '../src/repo/features.js';

const hasDb = Boolean(process.env.DATABASE_URL);

describe.skipIf(!hasDb)('workflow (DB + SSE)', () => {
  let projectId = '';
  let featureId = '';
  const events: Array<{ type: string; data: Record<string, unknown> }> = [];

  beforeAll(async () => {
    const acme = await prisma.organization.findUnique({ where: { slug: 'acme' } });
    const project = await prisma.project.upsert({
      where: { orgId_slug: { orgId: acme!.id, slug: 'wf-test' } },
      update: {},
      create: { orgId: acme!.id, name: 'WF Test', slug: 'wf-test' },
    });
    projectId = project.id;
    const f = await createFeature(prisma, { projectId, title: 'WF' });
    featureId = f.id;
  });

  afterAll(async () => {
    await prisma.feature.deleteMany({ where: { projectId } });
    await prisma.notification.deleteMany({ where: { featureId } });
    await prisma.project.delete({ where: { id: projectId } });
  });

  function makeHub(): SSEHub {
    const hub = new SSEHub();
    hub.broadcast = (e) => {
      events.push({ type: e.type, data: e.data });
    };
    return hub;
  }

  it('start → build ok → awaiting_review (notifica + SSE) → approve → deliver', async () => {
    const hub = makeHub();
    const wf = new Workflow(prisma, hub);
    await wf.start(featureId, 'dev@specs.local');
    expect((await getFeature(prisma, featureId))?.status).toBe('CLAIMED');

    await wf.reportBuild(featureId, true, 'sucesso');
    expect((await getFeature(prisma, featureId))?.status).toBe('AWAITING_REVIEW');
    expect(events.some((e) => e.type === 'awaiting_review')).toBe(true);

    await wf.approve(featureId, 'dev@specs.local');
    expect((await getFeature(prisma, featureId))?.status).toBe('APPROVED');

    await wf.deliver(featureId, 'abc123');
    const f = await getFeature(prisma, featureId);
    expect(f?.status).toBe('DONE');
    expect(f?.deliverSha).toBe('abc123');
    expect(events.some((e) => e.type === 'done')).toBe(true);

    const user = await prisma.user.findUnique({ where: { email: 'dev@specs.local' } });
    const unread = await listNotifications(prisma, user!.id, { unreadOnly: true });
    expect(unread.some((n) => n.featureId === featureId)).toBe(true);
  });

  it('reportBuild false → FAILED + notificação', async () => {
    const hub = makeHub();
    const wf = new Workflow(prisma, hub);
    await wf.reportBuild(featureId, false, 'boom');
    expect((await getFeature(prisma, featureId))?.status).toBe('FAILED');
    expect(events.some((e) => e.type === 'failed')).toBe(true);
  });
});
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { prisma } from '../../src/db.js';
import {
  nextFid,
  createFeature,
  getFeature,
  listFeatures,
  addAc,
  updateAcStatus,
  setFeatureStatus,
  addEvent,
  addNotification,
  listNotifications,
} from '../../src/repo/features.js';

const hasDb = Boolean(process.env.DATABASE_URL);

describe.skipIf(!hasDb)('repo features (Postgres real)', () => {
  let projectId = '';
  let fid = '';

  beforeAll(async () => {
    const acme = await prisma.organization.findUnique({ where: { slug: 'acme' } });
    const project = await prisma.project.upsert({
      where: { orgId_slug: { orgId: acme!.id, slug: 'repo-test' } },
      update: {},
      create: { orgId: acme!.id, name: 'Repo Test', slug: 'repo-test' },
    });
    projectId = project.id;
  });

  afterAll(async () => {
    await prisma.feature.deleteMany({ where: { projectId } });
    await prisma.project.delete({ where: { id: projectId } });
  });

  it('createFeature + nextFid geram F-001, F-002', async () => {
    const a = await createFeature(prisma, { projectId, title: 'A' });
    const b = await createFeature(prisma, { projectId, title: 'B' });
    expect(a.fid).toBe('F-001'.length ? 'F-001' : '');
    expect(b.fid).toBe('F-002');
    fid = a.id;
  });

  it('getFeature inclui dados', async () => {
    const f = await getFeature(prisma, fid);
    expect(f?.title).toBe('A');
    expect(Array.isArray(f?.acs)).toBe(true);
  });

  it('addAc upsert por [featureId,label]', async () => {
    await addAc(prisma, fid, { label: 'AC-001', description: 'login retorna erro' });
    await addAc(prisma, fid, { label: 'AC-001', description: 'atualizado' });
    const f = await getFeature(prisma, fid);
    expect(f?.acs.find((x) => x.label === 'AC-001')?.description).toBe('atualizado');
  });

  it('setFeatureStatus muda status e cria evento', async () => {
    const eventsBefore = (await getFeature(prisma, fid))?.events.length ?? 0;
    await setFeatureStatus(prisma, fid, 'CLAIMED');
    const f = await getFeature(prisma, fid);
    expect(f?.status).toBe('CLAIMED');
    expect((f?.events.length ?? 0)).toBe(eventsBefore + 1);
    expect(f?.events[0]?.type).toBe('claimed');
  });

  it('addEvent + listByStatus', async () => {
    await addAc(prisma, fid, { label: 'AC-002', description: 'x' });
    await addEvent(prisma, fid, 'awaiting_review');
    const list = await listFeatures(prisma, projectId);
    expect(list.length).toBeGreaterThanOrEqual(2);
  });

  it('addNotification/listNotifications', async () => {
    const user = await prisma.user.findUnique({ where: { email: 'dev@specs.local' } });
    const n = await addNotification(prisma, {
      userId: user!.id,
      featureId: fid,
      type: 'awaiting_review',
      message: 'pronto para revisão',
    });
    expect(n.id).toBeTruthy();
    const unread = await listNotifications(prisma, user!.id, { unreadOnly: true });
    expect(unread.some((x) => x.id === n.id)).toBe(true);
  });
});
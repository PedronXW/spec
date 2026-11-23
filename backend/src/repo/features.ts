import type { Prisma, PrismaClient } from '@prisma/client';

// ---------------------------------------------------------------------------
// Features — FONTE DE VERDADE no banco (features, ACs, status, eventos)
// ---------------------------------------------------------------------------

export async function nextFid(db: PrismaClient, projectId: string): Promise<string> {
  const features = await db.feature.findMany({
    where: { projectId },
    select: { fid: true },
  });
  let max = 0;
  for (const f of features) {
    const m = /^F-(\d+)$/.exec(f.fid);
    if (m && Number(m[1]) > max) max = Number(m[1]);
  }
  return `F-${String(max + 1).padStart(3, '0')}`;
}

export async function createFeature(
  db: PrismaClient,
  input: {
    projectId: string;
    title: string;
    story?: string;
    kind?: 'feature' | 'bugfix';
    boardTaskId?: string;
    fid?: string;
  },
) {
  const fid = input.fid ?? (await nextFid(db, input.projectId));
  return db.feature.create({
    data: {
      projectId: input.projectId,
      title: input.title,
      story: input.story ?? '',
      kind: input.kind ?? 'feature',
      boardTaskId: input.boardTaskId,
      fid,
    },
  });
}

export function getFeature(db: PrismaClient, id: string, projectId?: string) {
  return db.feature.findUnique({
    where: { id },
    include: {
      acs: { orderBy: { label: 'asc' } },
      assumptions: { orderBy: { code: 'asc' } },
      reviews: { orderBy: { createdAt: 'desc' } },
      events: { orderBy: { createdAt: 'desc' } },
      notifications: { orderBy: { createdAt: 'desc' } },
    },
  });
}

export function listFeatures(
  db: PrismaClient,
  projectId: string,
  opts?: { status?: string },
) {
  return db.feature.findMany({
    where: { projectId, ...(opts?.status ? { status: opts.status } : {}) },
    orderBy: { createdAt: 'desc' },
  });
}

export function listByStatus(db: PrismaClient, projectId: string, status: string) {
  return db.feature.findMany({ where: { projectId, status } });
}

export async function addAc(
  db: PrismaClient,
  featureId: string,
  input: { label: string; storyId?: string; description: string },
) {
  return db.ac.upsert({
    where: { featureId_label: { featureId, label: input.label } },
    update: { description: input.description },
    create: {
      featureId,
      label: input.label,
      storyId: input.storyId ?? 'U-001',
      description: input.description,
    },
  });
}

export function updateAcStatus(
  db: PrismaClient,
  featureId: string,
  label: string,
  status: string,
) {
  return db.ac.updateMany({
    where: { featureId, label },
    data: { status },
  });
}

export async function setFeatureStatus(
  db: PrismaClient,
  featureId: string,
  status: string,
  payload: Prisma.InputJsonValue = {},
) {
  await db.feature.update({ where: { id: featureId }, data: { status } });
  return db.featureEvent.create({
    data: { featureId, type: status.toLowerCase(), payload },
  });
}

export function addEvent(
  db: PrismaClient,
  featureId: string,
  type: string,
  payload: Prisma.InputJsonValue = {},
) {
  return db.featureEvent.create({ data: { featureId, type, payload } });
}

export function addNotification(
  db: PrismaClient,
  input: {
    userId?: string;
    orgId?: string;
    featureId?: string;
    type: string;
    message: string;
    payload?: Prisma.InputJsonValue;
  },
) {
  return db.notification.create({
    data: {
      userId: input.userId,
      orgId: input.orgId,
      featureId: input.featureId,
      type: input.type,
      message: input.message,
      payload: input.payload ?? {},
    },
  });
}

export async function listNotifications(
  db: PrismaClient,
  userId: string,
  opts?: { unreadOnly?: boolean },
) {
  const memberships = await db.membership.findMany({ where: { userId }, select: { orgId: true } });
  const orgIds = memberships.map((m) => m.orgId);
  return db.notification.findMany({
    where: {
      ...(opts?.unreadOnly ? { readAt: null } : {}),
      OR: [{ userId }, { orgId: { in: orgIds } }],
    },
    orderBy: { createdAt: 'desc' },
  });
}
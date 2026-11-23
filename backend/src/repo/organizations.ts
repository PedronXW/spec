import type { PrismaClient } from '@prisma/client';

// ---------------------------------------------------------------------------
// Organizações (multi-tenant)
// ---------------------------------------------------------------------------

export function getOrgBySlug(db: PrismaClient, slug: string) {
  return db.organization.findUnique({
    where: { slug },
    include: { subscription: true, members: true, projects: true },
  });
}

export function getMembership(db: PrismaClient, orgId: string, userId: string) {
  return db.membership.findUnique({ where: { orgId_userId: { orgId, userId } } });
}

export function createOrg(
  db: PrismaClient,
  input: { name: string; slug: string },
) {
  return db.organization.create({ data: input });
}

export function listUserOrgs(db: PrismaClient, userId: string) {
  return db.membership.findMany({
    where: { userId },
    include: { org: true },
  });
}
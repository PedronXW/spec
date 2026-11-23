// Specs — seed inicial (planos, org demo, usuário).
// Uso: pnpm --filter @specs/backend db:seed
import { PrismaClient } from '@prisma/client';
import { randomBytes, scryptSync } from 'node:crypto';

const prisma = new PrismaClient();

function hashPassword(password) {
  const salt = randomBytes(16).toString('hex');
  const hash = scryptSync(password, salt, 64).toString('hex');
  return `${salt}:${hash}`;
}

async function main() {
  // Planos
  const plans = [
    { code: 'free', name: 'Grátis', priceCents: 0, seatLimit: 0, features: { mode: 'individual', trails: true }, sortOrder: 0 },
    { code: 'pro', name: 'Pro', priceCents: 2900, seatLimit: 0, features: { mode: 'team', board: true, delivery: true, trial: true }, sortOrder: 1 },
    { code: 'enterprise', name: 'Enterprise', priceCents: 0, seatLimit: 0, features: { sso: true, multiboard: true, sla: true }, sortOrder: 2 },
  ];
  for (const p of plans) {
    await prisma.plan.upsert({ where: { code: p.code }, update: p, create: p });
  }

  // Usuário demo
  const email = process.env.SEED_EMAIL ?? 'dev@specs.local';
  const password = process.env.SEED_PASSWORD ?? 'specs123';
  const user = await prisma.user.upsert({
    where: { email },
    update: {},
    create: { email, name: 'Dev Demo', passwordHash: hashPassword(password), role: 'owner' },
  });

  // Org demo
  const org = await prisma.organization.upsert({
    where: { slug: 'acme' },
    update: {},
    create: { name: 'Acme', slug: 'acme' },
  });

  await prisma.membership.upsert({
    where: { orgId_userId: { orgId: org.id, userId: user.id } },
    update: {},
    create: { orgId: org.id, userId: user.id, role: 'owner', status: 'active' },
  });

  await prisma.subscription.upsert({
    where: { orgId: org.id },
    update: {},
    create: { orgId: org.id, planId: (await prisma.plan.findUniqueOrThrow({ where: { code: 'free' } })).id, status: 'free' },
  });

  await prisma.project.upsert({
    where: { orgId_slug: { orgId: org.id, slug: 'job-hunter' } },
    update: {},
    create: {
      orgId: org.id,
      name: 'Job Hunter',
      slug: 'job-hunter',
      artifactPreset: 'clean',
      specPath: '.spec',
      commitPolicy: 'gitignore',
      configs: { testStrategy: 'strict-tdd', wipLimit: 0 },
    },
  });

  console.log(`seed ok — user=${email} pass=${password} org=acme`);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(() => prisma.$disconnect());
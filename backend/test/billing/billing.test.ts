import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { prisma } from '../../src/db.js';
import { MockPaymentProvider } from '../../src/billing/provider.js';
import {
  activateTrial,
  subscribe,
  confirmPayment,
  subscriptionStatus,
  countSeats,
} from '../../src/billing/index.js';

const hasDb = Boolean(process.env.DATABASE_URL);
const org = { id: '' };
let snapshot: unknown;

describe.skipIf(!hasDb)('billing (Postgres real)', () => {
  beforeAll(async () => {
    const acme = await prisma.organization.findUnique({ where: { slug: 'acme' } });
    org.id = acme!.id;
    snapshot = await prisma.subscription.findUnique({ where: { orgId: org.id } });
  });

  afterAll(async () => {
    await prisma.invoice.deleteMany({ where: { orgId: org.id, externalRef: { startsWith: 'mock-' } } });
    if (snapshot) {
      const s = snapshot as { status: string; planId: string; periodStart: Date | null; periodEnd: Date | null };
      await prisma.subscription.upsert({
        where: { orgId: org.id },
        update: { status: s.status, planId: s.planId, periodStart: s.periodStart, periodEnd: s.periodEnd },
        create: { orgId: org.id, planId: s.planId, status: s.status },
      });
    }
  });

  it('activateTrial cria subscription trialing', async () => {
    const sub = await activateTrial(prisma, org.id, 30);
    expect(sub.status).toBe('trialing');
    expect(sub.periodEnd).toBeInstanceOf(Date);
  });

  it('subscribe cria invoice + url mock + pending', async () => {
    const res = await subscribe(prisma, org.id, 'pro', new MockPaymentProvider());
    expect(res.url).toContain('mock.checkout');
    expect(res.externalRef).toMatch(/^mock-/);
    const sub = await subscriptionStatus(prisma, org.id);
    expect(sub?.status).toBe('pending');
  });

  it('confirmPayment → paid e active', async () => {
    const res = await subscribe(prisma, org.id, 'pro', new MockPaymentProvider());
    const status = await confirmPayment(prisma, res.externalRef, new MockPaymentProvider());
    expect(status).toBe('paid');
    const sub = await subscriptionStatus(prisma, org.id);
    expect(sub?.status).toBe('active');
  });

  it('countSeats conta memberships dev ativos', async () => {
    const seats = await countSeats(prisma, org.id);
    expect(typeof seats).toBe('number');
  });
});
import type { PrismaClient } from '@prisma/client';
import { MockPaymentProvider } from './provider.js';
import type { PaymentProvider } from './provider.js';

// ---------------------------------------------------------------------------
// Billing — planos, trial, assinatura, seats
// ---------------------------------------------------------------------------

export function getPlan(db: PrismaClient, code: string) {
  return db.plan.findUnique({ where: { code } });
}

export async function activateTrial(db: PrismaClient, orgId: string, days = 30) {
  const plan = await getPlan(db, 'free');
  const now = new Date();
  const end = new Date(now.getTime() + days * 24 * 60 * 60 * 1000);
  const existing = await db.subscription.findUnique({ where: { orgId } });
  if (existing) {
    return db.subscription.update({
      where: { orgId },
      data: { status: 'trialing', planId: plan!.id, periodStart: now, periodEnd: end },
    });
  }
  return db.subscription.create({
    data: { orgId, planId: plan!.id, status: 'trialing', periodStart: now, periodEnd: end },
  });
}

export async function subscribe(
  db: PrismaClient,
  orgId: string,
  planCode: string,
  provider: PaymentProvider = new MockPaymentProvider(),
) {
  const plan = await getPlan(db, planCode);
  if (!plan) throw new Error(`plano não encontrado: ${planCode}`);
  const invoice = await db.invoice.create({
    data: { orgId, amountCents: plan.priceCents, status: 'open' },
  });
  const session = await provider.createCheckoutSession({ planCode, orgId });
  await db.invoice.update({ where: { id: invoice.id }, data: { externalRef: session.externalRef } });
  await db.subscription.upsert({
    where: { orgId },
    update: { planId: plan.id, status: 'pending', externalCustomerId: session.externalRef },
    create: { orgId, planId: plan.id, status: 'pending', externalCustomerId: session.externalRef },
  });
  return { invoice, url: session.url, externalRef: session.externalRef };
}

export async function confirmPayment(
  db: PrismaClient,
  externalRef: string,
  provider: PaymentProvider = new MockPaymentProvider(),
) {
  const status = await provider.getStatus(externalRef);
  const now = new Date();
  const end = new Date(now.getTime() + 30 * 24 * 60 * 60 * 1000);
  await db.invoice.updateMany({ where: { externalRef }, data: { status: status === 'paid' ? 'paid' : 'failed' } });
  if (status === 'paid') {
    await db.subscription.updateMany({
      where: { externalCustomerId: externalRef },
      data: { status: 'active', periodStart: now, periodEnd: end },
    });
  }
  return status;
}

export function subscriptionStatus(db: PrismaClient, orgId: string) {
  return db.subscription.findUnique({ where: { orgId }, include: { plan: true } });
}

export async function countSeats(db: PrismaClient, orgId: string): Promise<number> {
  return db.membership.count({ where: { orgId, status: 'active', role: 'dev' } });
}
import { randomBytes } from 'node:crypto';

// ---------------------------------------------------------------------------
// PaymentProvider — interface (Stripe entra depois; mock no piloto)
// ---------------------------------------------------------------------------

export interface PaymentProvider {
  createCheckoutSession(input: { planCode: string; orgId: string }): Promise<{ url: string; externalRef: string }>;
  getStatus(externalRef: string): Promise<'paid' | 'failed' | 'pending'>;
}

export class MockPaymentProvider implements PaymentProvider {
  async createCheckoutSession(_input: { planCode: string; orgId: string }): Promise<{ url: string; externalRef: string }> {
    const ref = `mock-${randomBytes(8).toString('hex')}`;
    return { url: `https://mock.checkout/${ref}`, externalRef: ref };
  }

  async getStatus(_externalRef: string): Promise<'paid' | 'failed' | 'pending'> {
    return 'paid';
  }
}
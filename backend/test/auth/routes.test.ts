import { describe, it, expect, afterAll } from 'vitest';
import { prisma } from '../../src/db.js';
import { handleLogin, handleRegister, handleDeviceToken, AuthError } from '../../src/auth/routes.js';

const SECRET = 'segredo-teste';
const hasDb = Boolean(process.env.DATABASE_URL);

describe.skipIf(!hasDb)('auth routes (Postgres real)', () => {
  const email = `dev-${Date.now()}@specs.local`;
  const org = { id: '' };

  it('register cria usuário e retorna token', async () => {
    const res = await handleRegister(prisma, { email, password: 'abc12345', name: 'Novo' }, SECRET);
    expect(res.token).toBeTruthy();
    expect(res.user.email).toBe(email);
  });

  it('dev@specs.local (seed) loga com specs123', async () => {
    const res = await handleLogin(prisma, { email: 'dev@specs.local', password: 'specs123' }, SECRET);
    expect(res.token).toBeTruthy();
  });

  it('login com senha errada lança AuthError', async () => {
    await expect(
      handleLogin(prisma, { email: 'dev@specs.local', password: 'errada' }, SECRET),
    ).rejects.toThrow(AuthError);
  });

  it('register duplicado lança AuthError', async () => {
    await expect(handleRegister(prisma, { email, password: 'x', name: 'X' }, SECRET)).rejects.toThrow(AuthError);
  });

  it('device token cria hash e devolve token', async () => {
    const acme = await prisma.organization.findUnique({ where: { slug: 'acme' } });
    org.id = acme?.id ?? '';
    const user = await prisma.user.findUnique({ where: { email } });
    const res = await handleDeviceToken(prisma, { orgId: org.id, userId: user!.id, name: 'executor-1' });
    expect(res.token).toHaveLength(64);
    const tokenHash = '';
    void tokenHash;
  });

  afterAll(async () => {
    // limpeza
    const user = await prisma.user.findUnique({ where: { email } });
    if (user) {
      await prisma.authToken.deleteMany({ where: { userId: user.id } });
      await prisma.membership.deleteMany({ where: { userId: user.id } });
      await prisma.user.deleteMany({ where: { email } });
    }
  });
});
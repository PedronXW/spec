import { randomBytes, createHash } from 'node:crypto';
import type { PrismaClient } from '@prisma/client';
import { verifyPassword, hashPassword } from './password.js';
import { signJwt } from './jwt.js';

// ---------------------------------------------------------------------------
// Endpoints de autenticação (lógica pura, testável)
// ---------------------------------------------------------------------------

export class AuthError extends Error {
  override readonly name = 'AuthError';
}

export async function handleLogin(
  db: PrismaClient,
  input: { email: string; password: string },
  secret: string,
): Promise<{ token: string; user: { id: string; email: string; name: string } }> {
  const user = await db.user.findUnique({ where: { email: input.email } });
  if (!user || !verifyPassword(input.password, user.passwordHash)) {
    throw new AuthError('credenciais inválidas');
  }
  const token = signJwt({ sub: user.id }, secret, 60 * 60 * 24 * 7);
  return { token, user: { id: user.id, email: user.email, name: user.name } };
}

export async function handleRegister(
  db: PrismaClient,
  input: { email: string; password: string; name: string },
  secret: string,
): Promise<{ token: string; user: { id: string; email: string; name: string } }> {
  const existing = await db.user.findUnique({ where: { email: input.email } });
  if (existing) throw new AuthError('email já cadastrado');
  const user = await db.user.create({
    data: {
      email: input.email,
      passwordHash: hashPassword(input.password),
      name: input.name,
    },
  });
  const token = signJwt({ sub: user.id }, secret, 60 * 60 * 24 * 7);
  return { token, user: { id: user.id, email: user.email, name: user.name } };
}

export async function handleDeviceToken(
  db: PrismaClient,
  input: { orgId: string; userId: string; name?: string },
): Promise<{ token: string }> {
  const token = randomBytes(32).toString('hex');
  const tokenHash = createHash('sha256').update(token).digest('hex');
  await db.authToken.create({
    data: { tokenHash, scope: 'device', userId: input.userId, orgId: input.orgId, name: input.name },
  });
  return { token };
}
import { createHmac, timingSafeEqual } from 'node:crypto';

// ---------------------------------------------------------------------------
// JWT HS256 manual (zero dependências)
// ---------------------------------------------------------------------------

export class JwtError extends Error {
  override readonly name = 'JwtError';
}

export function base64urlEncode(data: Buffer | string): string {
  return Buffer.from(data).toString('base64url');
}

export function base64urlDecode(str: string): Buffer {
  return Buffer.from(str, 'base64url');
}

const b64 = (input: string): string => base64urlEncode(input);
const b64Json = (obj: object): string => b64(JSON.stringify(obj));

export function signJwt(
  payload: Record<string, unknown>,
  secret: string,
  expiresInSec: number,
): string {
  const header = b64Json({ alg: 'HS256', typ: 'JWT' });
  const now = Math.floor(Date.now() / 1000);
  const body = b64Json({ ...payload, iat: now, exp: now + expiresInSec });
  const signature = createHmac('sha256', secret).update(`${header}.${body}`).digest('base64url');
  return `${header}.${body}.${signature}`;
}

export function verifyJwt(token: string, secret: string): Record<string, unknown> {
  const parts = token.split('.');
  const header = parts[0];
  const body = parts[1];
  const signature = parts[2];
  if (!header || !body || !signature) throw new JwtError('formato inválido');

  const expected = createHmac('sha256', secret).update(`${header}.${body}`).digest('base64url');
  if (!timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) {
    throw new JwtError('assinatura inválida');
  }

  let decoded: Record<string, unknown>;
  try {
    decoded = JSON.parse(base64urlDecode(body).toString('utf8')) as Record<string, unknown>;
  } catch {
    throw new JwtError('formato inválido');
  }

  const exp = typeof decoded.exp === 'number' ? decoded.exp : 0;
  if (exp <= Math.floor(Date.now() / 1000)) throw new JwtError('expirado');
  return decoded;
}
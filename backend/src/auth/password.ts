import { randomBytes, scryptSync, timingSafeEqual } from 'node:crypto';

// ---------------------------------------------------------------------------
// Password — scrypt salt:hash (formato igual ao seed)
// ---------------------------------------------------------------------------

export function hashPassword(password: string): string {
  const salt = randomBytes(16).toString('hex');
  const hash = scryptSync(password, salt, 64).toString('hex');
  return `${salt}:${hash}`;
}

export function verifyPassword(password: string, stored: string): boolean {
  const parts = stored.split(':');
  const salt = parts[0];
  const hash = parts[1];
  if (!salt || !hash) return false;
  const computed = scryptSync(password, salt, 64);
  return timingSafeEqual(computed, Buffer.from(hash, 'hex'));
}
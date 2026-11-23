import { describe, it, expect } from 'vitest';
import { signJwt, verifyJwt, JwtError, base64urlDecode } from '../../src/auth/jwt.js';

const SECRET = 'segredo-teste';

describe('jwt', () => {
  it('sign/verify roundtrip', () => {
    const token = signJwt({ sub: 'u1', role: 'owner' }, SECRET, 3600);
    const payload = verifyJwt(token, SECRET);
    expect(payload.sub).toBe('u1');
    expect(payload.role).toBe('owner');
  });

  it('token expirado falha', () => {
    const token = signJwt({ sub: 'u1' }, SECRET, 0);
    expect(() => verifyJwt(token, SECRET)).toThrow(JwtError);
    expect(() => verifyJwt(token, SECRET)).toThrow('expirado');
  });

  it('assinatura inválida falha', () => {
    const token = signJwt({ sub: 'u1' }, SECRET, 3600);
    const [h, b] = token.split('.');
    const tampered = `${h}.${b}.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`;
    expect(() => verifyJwt(tampered, SECRET)).toThrow('assinatura inválida');
  });

  it('formato inválido falha', () => {
    expect(() => verifyJwt('nao-e-token', SECRET)).toThrow(JwtError);
  });

  it('payload carrega dados além do sub', () => {
    const token = signJwt({ sub: 'u1', email: 'a@b.c' }, SECRET, 100);
    expect(verifyJwt(token, SECRET)).toMatchObject({ email: 'a@b.c' });
  });

  it('base64url roundtrip', () => {
    const buf = base64urlDecode(Buffer.from('ola mundo').toString('base64url'));
    expect(buf.toString('utf8')).toBe('ola mundo');
  });
});
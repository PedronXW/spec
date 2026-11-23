import { describe, it, expect } from 'vitest';
import { hashPassword, verifyPassword } from '../../src/auth/password.js';

describe('password', () => {
  it('hash/verify roundtrip', () => {
    const stored = hashPassword('specs123');
    expect(stored.split(':')).toHaveLength(2);
    expect(verifyPassword('specs123', stored)).toBe(true);
  });

  it('senha errada falha', () => {
    const stored = hashPassword('specs123');
    expect(verifyPassword('errada', stored)).toBe(false);
  });

  it('formato inválido retorna false', () => {
    expect(verifyPassword('x', 'sem-salt')).toBe(false);
  });
});
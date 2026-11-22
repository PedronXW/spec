import { describe, expect, it } from 'vitest';
import { hashValue, scrubText, verifyNoSecretLeak } from '../src/security/firewall';

describe('scrubText', () => {
  it('redacts KEY=VALUE secret values but preserves the key', () => {
    const input = 'API_KEY=sk-abc123def456ghi789jkl012\n';
    expect(scrubText(input)).toBe('API_KEY=[REDACTED]\n');
  });

  it('redacts high-entropy strings', () => {
    const input = 'token abcdefghijklmnopqrstuvwxyz123456\n';
    expect(scrubText(input)).toBe('token [REDACTED]\n');
  });

  it('redacts JWTs in KEY=VALUE form', () => {
    const jwt =
      'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U';
    expect(scrubText(`TOKEN=${jwt}\n`)).toBe('TOKEN=[REDACTED]\n');
  });

  it('redacts standalone JWTs', () => {
    const jwt =
      'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U';
    expect(scrubText(jwt)).toBe('[REDACTED]');
  });

  it('redacts private key blocks', () => {
    const pem =
      '-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQ==\n-----END PRIVATE KEY-----\n';
    expect(scrubText(pem)).toBe('[REDACTED]\n');
  });

  it('does not redact placeholders', () => {
    const input = 'API_KEY=your_api_key_here\nPASSWORD=<changeme>\nTOKEN=xxx\nEMPTY=\n';
    expect(scrubText(input)).toBe(input);
  });

  it('is deterministic', () => {
    const input = 'API_KEY=sk-abc123def456ghi789jkl012\n';
    expect(scrubText(input)).toBe(scrubText(input));
  });
});

describe('hashValue', () => {
  it('returns a stable sha256 hex digest', () => {
    const first = hashValue('secret-value');
    const second = hashValue('secret-value');
    expect(first).toBe(second);
    expect(first).toMatch(/^[0-9a-f]{64}$/);
  });
});

describe('verifyNoSecretLeak', () => {
  it('flags leaked hashes (fail-closed)', () => {
    const secret = 'super-secret-value';
    const scrubbed = `hash: ${hashValue(secret)}`;
    const result = verifyNoSecretLeak(scrubbed, [secret]);
    expect(result.ok).toBe(false);
    expect(result.leaked).toEqual([secret]);
  });

  it('passes when no secret hash is present', () => {
    const result = verifyNoSecretLeak('nothing here', ['super-secret-value']);
    expect(result.ok).toBe(true);
    expect(result.leaked).toEqual([]);
  });
});

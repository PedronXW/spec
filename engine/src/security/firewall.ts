import { createHash } from 'node:crypto';

export const SECRET_VALUE_RE =
  /([A-Za-z_][A-Za-z0-9_]*)(\s*=\s*)("?)([^"\s]+)(\3)|(eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})|(-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----)|([A-Za-z0-9+/_\-]{24,})/g;

export class FirewallViolationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'FirewallViolationError';
  }
}

function isPlaceholder(value: string): boolean {
  const trimmed = value.trim();
  if (trimmed === '') return true;
  if (/^your[_\-]/i.test(trimmed)) return true;
  if (/^</.test(trimmed)) return true;
  if (/^xxx/i.test(trimmed)) return true;
  if (/^changeme/i.test(trimmed)) return true;
  return false;
}

function redactMatch(match: RegExpMatchArray): string {
  const key = match[1];
  const separator = match[2];
  const quote = match[3];
  const value = match[4];
  const closeQuote = match[5];
  const jwt = match[6];
  const keyBlock = match[7];
  const entropy = match[8];
  if (key !== undefined && separator !== undefined && value !== undefined) {
    if (isPlaceholder(value)) return match[0] ?? '';
    return `${key}${separator}${quote ?? ''}[REDACTED]${closeQuote ?? ''}`;
  }
  if (jwt !== undefined || keyBlock !== undefined || entropy !== undefined) {
    return '[REDACTED]';
  }
  return match[0] ?? '';
}

export function scrubText(content: string): string {
  let result = '';
  let lastIndex = 0;
  for (const match of content.matchAll(SECRET_VALUE_RE)) {
    const index = match.index ?? 0;
    result += content.slice(lastIndex, index);
    result += redactMatch(match);
    lastIndex = index + (match[0]?.length ?? 0);
  }
  result += content.slice(lastIndex);
  return result;
}

export function hashValue(value: string): string {
  return createHash('sha256').update(value).digest('hex');
}

export function verifyNoSecretLeak(
  scrubbed: string,
  realSecrets: string[],
): { ok: boolean; leaked: string[] } {
  const leaked = realSecrets.filter((secret) => scrubbed.includes(hashValue(secret)));
  return { ok: leaked.length === 0, leaked };
}

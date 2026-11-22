import { posix } from 'node:path';
import type { SpecRead } from '@specs/shared';

export const IMMUTABLE_BLOCKED_PATTERNS: string[] = [
  '.env',
  '.env.*',
  '*.pem',
  '*.key',
  '*.p12',
  '*.pfx',
  'id_rsa',
  'id_ed25519',
  'credentials*',
  'secrets/',
  'kubeconfig',
  '*secret*',
  '*token*',
];

export class BlockedPathError extends Error {
  constructor(path: string) {
    super(`Path is blocked by the secrets firewall and cannot be read or re-included: ${path}`);
    this.name = 'BlockedPathError';
  }
}

function normalizePath(input: string): string {
  const trimmed = input.trim();
  if (trimmed === '') return '';
  const withSlashes = trimmed.replace(/\\/g, '/');
  const normalized = posix.normalize(withSlashes);
  return normalized.replace(/^\.\//, '').replace(/\/+$/, '');
}

function escapeRegExp(input: string): string {
  return input.replace(/[.+?^${}()|[\]\\]/g, '\\$&');
}

function globToRegExp(pattern: string): RegExp {
  const escaped = escapeRegExp(pattern).replace(/\*/g, '.*');
  return new RegExp(`^${escaped}$`);
}

function matchesPattern(path: string, pattern: string): boolean {
  const normalized = normalizePath(pattern);
  if (normalized.includes('/')) {
    return globToRegExp(normalized).test(path);
  }
  return path.split('/').some((segment) => globToRegExp(normalized).test(segment));
}

function matchesAnyPattern(path: string, patterns: string[]): boolean {
  return patterns.some((pattern) => matchesPattern(path, pattern));
}

export function matchesBlocked(path: string): boolean {
  return matchesAnyPattern(normalizePath(path), IMMUTABLE_BLOCKED_PATTERNS);
}

export function parseSpecRead(content: string, baseDir: string): SpecRead {
  const entries: string[] = [];
  for (const rawLine of content.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line === '' || line.startsWith('#')) continue;
    const resolved = posix.resolve(baseDir, line);
    const relative = posix.relative(baseDir, resolved);
    entries.push(normalizePath(relative));
  }
  return { entries, immutableBlocked: [...IMMUTABLE_BLOCKED_PATTERNS] };
}

function coversPath(entry: string, path: string): boolean {
  if (entry.includes('*')) {
    return globToRegExp(entry).test(path);
  }
  return path === entry || path.startsWith(`${entry}/`);
}

export function isReadable(specread: SpecRead, path: string): boolean {
  const normalized = normalizePath(path);
  if (matchesAnyPattern(normalized, specread.immutableBlocked)) return false;
  if (specread.entries.length === 0) return false;
  return specread.entries.some((entry) => coversPath(entry, normalized));
}

export function addEntry(specread: SpecRead, path: string): SpecRead {
  const normalized = normalizePath(path);
  if (matchesBlocked(normalized) || matchesAnyPattern(normalized, specread.immutableBlocked)) {
    throw new BlockedPathError(normalized);
  }
  if (specread.entries.includes(normalized)) {
    return specread;
  }
  return { ...specread, entries: [...specread.entries, normalized] };
}

export function removeEntry(specread: SpecRead, path: string): SpecRead {
  const normalized = normalizePath(path);
  return { ...specread, entries: specread.entries.filter((entry) => entry !== normalized) };
}

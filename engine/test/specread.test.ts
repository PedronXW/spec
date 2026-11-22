import { describe, expect, it } from 'vitest';
import {
  BlockedPathError,
  IMMUTABLE_BLOCKED_PATTERNS,
  addEntry,
  isReadable,
  matchesBlocked,
  parseSpecRead,
  removeEntry,
} from '../src/security/specread';

describe('parseSpecRead', () => {
  it('parses entries and ignores comments and empty lines', () => {
    const content = [
      '# manifest de leitura',
      '',
      'src/',
      'docs/README.md',
      '   ',
      '# outra linha',
      '*.md',
    ].join('\n');
    const specread = parseSpecRead(content, '/project');
    expect(specread.entries).toEqual(['src', 'docs/README.md', '*.md']);
    expect(specread.immutableBlocked).toEqual(IMMUTABLE_BLOCKED_PATTERNS);
  });

  it('normalizes paths relative to baseDir', () => {
    const specread = parseSpecRead('./src/foo.ts\n../shared/bar.ts\n', '/project');
    expect(specread.entries).toEqual(['src/foo.ts', '../shared/bar.ts']);
  });

  it('always sets immutableBlocked even for empty content', () => {
    const specread = parseSpecRead('# vazio\n', '/project');
    expect(specread.entries).toEqual([]);
    expect(specread.immutableBlocked).toEqual(IMMUTABLE_BLOCKED_PATTERNS);
  });
});

describe('matchesBlocked', () => {
  it('blocks secret file patterns', () => {
    expect(matchesBlocked('.env')).toBe(true);
    expect(matchesBlocked('.env.local')).toBe(true);
    expect(matchesBlocked('config/.env')).toBe(true);
    expect(matchesBlocked('keys/server.pem')).toBe(true);
    expect(matchesBlocked('server.key')).toBe(true);
    expect(matchesBlocked('cert.p12')).toBe(true);
    expect(matchesBlocked('cert.pfx')).toBe(true);
    expect(matchesBlocked('.ssh/id_rsa')).toBe(true);
    expect(matchesBlocked('.ssh/id_ed25519')).toBe(true);
    expect(matchesBlocked('credentials.json')).toBe(true);
    expect(matchesBlocked('secrets/prod.json')).toBe(true);
    expect(matchesBlocked('config/secrets/prod.json')).toBe(true);
    expect(matchesBlocked('kubeconfig')).toBe(true);
    expect(matchesBlocked('mysecretfile.txt')).toBe(true);
    expect(matchesBlocked('auth/token.txt')).toBe(true);
  });

  it('does not block ordinary files', () => {
    expect(matchesBlocked('src/index.ts')).toBe(false);
    expect(matchesBlocked('README.md')).toBe(false);
    expect(matchesBlocked('package.json')).toBe(false);
  });
});

describe('isReadable', () => {
  it('reads only listed paths (allowlist, fail-closed)', () => {
    const specread = parseSpecRead('src/\ndocs/README.md\n', '/project');
    expect(isReadable(specread, 'src/index.ts')).toBe(true);
    expect(isReadable(specread, 'docs/README.md')).toBe(true);
    expect(isReadable(specread, 'docs/other.md')).toBe(false);
    expect(isReadable(specread, 'package.json')).toBe(false);
  });

  it('reads nothing when the manifest is empty', () => {
    const specread = parseSpecRead('# vazio\n', '/project');
    expect(isReadable(specread, 'src/index.ts')).toBe(false);
  });

  it('never reads blocked paths even when listed', () => {
    const specread = parseSpecRead('.env\nsecrets/\n', '/project');
    expect(isReadable(specread, '.env')).toBe(false);
    expect(isReadable(specread, 'secrets/prod.json')).toBe(false);
  });

  it('supports glob entries', () => {
    const specread = parseSpecRead('*.md\n', '/project');
    expect(isReadable(specread, 'README.md')).toBe(true);
    expect(isReadable(specread, 'docs/README.md')).toBe(true);
    expect(isReadable(specread, 'src/index.ts')).toBe(false);
  });
});

describe('addEntry / removeEntry', () => {
  it('adds a new entry', () => {
    const specread = parseSpecRead('', '/project');
    const updated = addEntry(specread, 'src/foo.ts');
    expect(updated.entries).toEqual(['src/foo.ts']);
    expect(isReadable(updated, 'src/foo.ts')).toBe(true);
  });

  it('does not duplicate entries', () => {
    const specread = parseSpecRead('src/foo.ts\n', '/project');
    const updated = addEntry(specread, 'src/foo.ts');
    expect(updated.entries).toEqual(['src/foo.ts']);
  });

  it('throws BlockedPathError for blocked paths', () => {
    const specread = parseSpecRead('', '/project');
    expect(() => addEntry(specread, '.env')).toThrow(BlockedPathError);
    expect(() => addEntry(specread, 'keys/server.pem')).toThrow(BlockedPathError);
    expect(() => addEntry(specread, 'secrets/prod.json')).toThrow(BlockedPathError);
  });

  it('removes an entry', () => {
    const specread = parseSpecRead('src/foo.ts\nsrc/bar.ts\n', '/project');
    const updated = removeEntry(specread, 'src/foo.ts');
    expect(updated.entries).toEqual(['src/bar.ts']);
    expect(isReadable(updated, 'src/foo.ts')).toBe(false);
  });
});

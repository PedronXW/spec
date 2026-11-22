import { describe, it, expect, afterEach } from 'vitest';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { FileStore } from '../src/file-store.js';

const dirs: string[] = [];
function file(): string {
  const d = mkdtempSync(join(tmpdir(), 'fs-'));
  dirs.push(d);
  return join(d, 'store.json');
}

afterEach(() => {
  for (const d of dirs.splice(0)) rmSync(d, { recursive: true, force: true });
});

describe('FileStore', () => {
  it('arquivo inexistente → começa vazio', () => {
    const fs = new FileStore(file());
    expect(fs.all()).toHaveLength(0);
    expect(fs.events).toHaveLength(0);
  });

  it('persiste add/get/setState entre instâncias', () => {
    const path = file();
    const a = new FileStore(path);
    a.add({ id: 'F-001', boardTaskId: '1', title: 'T', state: 'AVAILABLE', acs: [], designRefs: [] });
    a.setState('F-001', 'CLAIMED');
    a.close();
    const b = new FileStore(path);
    expect(b.get('F-001')?.state).toBe('CLAIMED');
    expect(b.events.some((e) => e.type === 'claimed')).toBe(true);
  });

  it('claim persiste', () => {
    const path = file();
    const a = new FileStore(path);
    a.add({ id: 'F-001', boardTaskId: '1', title: 'T', state: 'AVAILABLE', acs: [], designRefs: [] });
    a.claim('F-001', 'devA');
    a.close();
    const b = new FileStore(path);
    expect(b.get('F-001')?.claimedBy).toBe('devA');
  });

  it('nextId incrementa e continua após reabrir', () => {
    const path = file();
    const a = new FileStore(path);
    expect(a.nextId()).toBe('F-001');
    a.add({ id: 'F-002', boardTaskId: '2', title: 'T', state: 'AVAILABLE', acs: [], designRefs: [] });
    a.close();
    const b = new FileStore(path);
    expect(b.nextId()).toBe('F-003');
  });
});
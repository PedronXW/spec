import { describe, it, expect } from 'vitest';
import { Queue } from '../src/queue.js';
import { Store } from '../src/store.js';
import type { BackendFeature } from '../src/store.js';

function addAvailable(s: Store, id: string, by?: string): void {
  const f: BackendFeature = { id, boardTaskId: id, title: id, state: 'AVAILABLE', acs: [], designRefs: [] };
  s.add(f);
  if (by) s.claim(id, by);
}

describe('Queue', () => {
  it('canClaim sem limite (softCap 0)', () => {
    const s = new Store();
    const q = new Queue(s);
    addAvailable(s, 'F-001');
    const d = q.canClaim(s.get('F-001')!, 'devA', 0, 0);
    expect(d.ok).toBe(true);
  });

  it('claim respeita softCap', () => {
    const s = new Store();
    const q = new Queue(s);
    addAvailable(s, 'F-001', 'devA');
    addAvailable(s, 'F-002', 'devA');
    addAvailable(s, 'F-003');
    const denied = q.claim('F-003', 'devA', 2);
    expect(denied.ok).toBe(false);
    const ok = q.claim('F-004' === 'F-004' ? 'F-003' : '', 'devB', 2);
    expect(ok.ok).toBe(true);
  });

  it('release volta p/ AVAILABLE', () => {
    const s = new Store();
    const q = new Queue(s);
    addAvailable(s, 'F-001', 'devA');
    q.release('F-001');
    expect(s.get('F-001')?.state).toBe('AVAILABLE');
  });
});
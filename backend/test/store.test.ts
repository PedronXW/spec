import { describe, it, expect } from 'vitest';
import { Store } from '../src/store.js';
import type { BackendFeature } from '../src/store.js';

function make(id: string, boardTaskId: string, state: BackendFeature['state']): BackendFeature {
  return { id, boardTaskId, title: `T ${id}`, state, acs: [], designRefs: [] };
}

describe('Store', () => {
  it('add/get/all', () => {
    const s = new Store();
    s.add(make('F-001', '1', 'AVAILABLE'));
    expect(s.get('F-001')?.boardTaskId).toBe('1');
    expect(s.all().length).toBe(1);
  });

  it('listByState e listAvailable', () => {
    const s = new Store();
    s.add(make('F-001', '1', 'AVAILABLE'));
    s.add(make('F-002', '2', 'CLAIMED'));
    expect(s.listByState('AVAILABLE').length).toBe(1);
    expect(s.listAvailable().length).toBe(1);
  });

  it('setState grava evento', () => {
    const s = new Store();
    const f = make('F-001', '1', 'AVAILABLE');
    s.add(f);
    s.setState('F-001', 'CLAIMED');
    expect(s.get('F-001')?.state).toBe('CLAIMED');
    expect(s.events.some((e) => e.type === 'claimed')).toBe(true);
  });

  it('claim e assignReviewer', () => {
    const s = new Store();
    s.add(make('F-001', '1', 'AVAILABLE'));
    s.claim('F-001', 'devA');
    expect(s.get('F-001')?.claimedBy).toBe('devA');
    s.assignReviewer('F-001', 'devB');
    expect(s.get('F-001')?.reviewerId).toBe('devB');
    expect(s.get('F-001')?.state).toBe('REVIEWING');
  });

  it('nextId sequencial', () => {
    const s = new Store();
    expect(s.nextId()).toBe('F-001');
    expect(s.nextId()).toBe('F-002');
  });
});
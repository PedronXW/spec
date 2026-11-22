import { describe, it, expect } from 'vitest';
import { F0Relay, buildQuestionBlock } from '../src/f0.js';
import type { F0Bridge } from '../src/f0.js';
import { Store } from '../src/store.js';
import type { BackendFeature } from '../src/store.js';

function feature(id: string, boardTaskId: string): BackendFeature {
  return { id, boardTaskId, title: id, state: 'CLAIMED', acs: [], designRefs: [] };
}

describe('buildQuestionBlock', () => {
  it('consolida perguntas e instrução CONFIRMA', () => {
    const block = buildQuestionBlock([
      { acId: 'AC-001', vague: true },
      { acId: 'AC-002', inferredText: 'login retorna erro' },
    ]);
    expect(block).toContain('AC-001');
    expect(block).toContain('A)');
    expect(block).toContain('B)');
    expect(block).toContain('CONFIRMA');
    expect(block).toContain('AC-002');
  });

  it('vazio sem assessments', () => {
    expect(buildQuestionBlock([])).toContain('Esclarecimentos');
  });
});

describe('F0Relay.runOnce', () => {
  function makeRelay(replies: string[]): { relay: F0Relay; bridge: F0Bridge; store: Store } {
    const store = new Store();
    store.add(feature('F-001', '10'));
    let idx = 0;
    const bridge: F0Bridge = {
      post: async () => 'c1',
      readReply: async () => {
        const r = idx < replies.length ? replies[idx] : null;
        idx += 1;
        return r;
      },
    };
    return { relay: new F0Relay(store, bridge, { maxPolls: 5, delayMs: 1 }), bridge, store };
  }

  it('answered quando bridge responde', async () => {
    const { relay, store } = makeRelay(['sim']);
    const result = await relay.runOnce('F-001', 'bloco');
    expect(result).toBe('answered');
    expect(store.get('F-001')?.state).toBe('READY');
    expect(store.get('F-001')?.f0Status).toBe('answered');
  });

  it('stalled quando bridge nunca responde', async () => {
    const { relay, store } = makeRelay([]);
    const result = await relay.runOnce('F-001', 'bloco');
    expect(result).toBe('stalled');
    expect(store.get('F-001')?.state).toBe('STALLED');
  });
});
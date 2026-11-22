import { describe, it, expect } from 'vitest';
import type { StepResult } from '@specs/shared';
import { MockBoardAdapter } from '@specs/board-adapters';
import { Store } from '../src/store.js';
import { Queue } from '../src/queue.js';
import { F0Relay } from '../src/f0.js';
import { SpecsOrchestrator } from '../src/orchestrator.js';

// Loop completo do Modo 2 com board mock: ingest → F0 answered → build → proof → delivery → DONE.
describe('loop completo (Modo 2) com MockBoardAdapter', () => {
  it('roda o ciclo de ponta a ponta e posta delivery summary', async () => {
    const store = new Store();
    const queue = new Queue(store);
    const board = new MockBoardAdapter([
      { id: '1', title: 'Login de usuário', description: '', acs: ['AC-001', 'AC-002'], designRefs: ['https://figma.com/f/x'], status: 'ready' },
      { id: '2', title: 'Não pronto', description: '', acs: [], designRefs: [], status: 'todo' },
    ]);
    const bridge = { post: async () => 'c1', readReply: async () => 'sim' };
    const f0 = new F0Relay(store, bridge, { maxPolls: 3, delayMs: 1 });
    const driver = {
      name: 'fake',
      available: () => true,
      runStep: async (): Promise<StepResult> => ({ ok: true, summary: 'ok' }),
    };
    const orc = new SpecsOrchestrator({ store, queue, f0, board, driver, specRead: { entries: [], immutableBlocked: ['.env'] }, softCap: 0, projectRoot: '/tmp' });

    const { ingested, processed } = await orc.runCycle();
    expect(ingested.length).toBe(1);

    const feature = store.all()[0];
    expect(feature?.boardTaskId).toBe('1');
    expect(feature?.state).toBe('DONE');
    expect(board.comments.length).toBe(1);
    expect(board.comments[0]?.body).toContain('# Delivery');
    expect(board.comments[0]?.body).toContain('AC-001');
    expect(processed.length).toBe(1);
  });
});
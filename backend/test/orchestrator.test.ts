import { describe, it, expect } from 'vitest';
import type { BoardAdapter, BoardTask, AgentDriver, SpecRead, StepResult } from '@specs/shared';
import { Store } from '../src/store.js';
import { Queue } from '../src/queue.js';
import { F0Relay } from '../src/f0.js';
import { SpecsOrchestrator } from '../src/orchestrator.js';

const specRead: SpecRead = { entries: [], immutableBlocked: ['.env'] };

function makeBoard(tasks: BoardTask[]): { adapter: BoardAdapter; posted: string[] } {
  const posted: string[] = [];
  const adapter: BoardAdapter = {
    name: 'fake',
    listReady: async () => tasks,
    postComment: async (_taskId, body) => {
      posted.push(body);
    },
    readLastReply: async () => null,
    updateStatus: async () => {},
  };
  return { adapter, posted };
}

function makeDriver(): { driver: AgentDriver; steps: number } {
  const state = { steps: 0 };
  const driver: AgentDriver = {
    name: 'fake',
    available: () => true,
    runStep: async (): Promise<StepResult> => {
      state.steps += 1;
      return { ok: true, summary: 'ok' };
    },
  };
  return { driver, steps: state.steps };
}

function makeEnv(replies: string[]) {
  const store = new Store();
  const queue = new Queue(store);
  let idx = 0;
  const bridge = {
    post: async () => 'c1',
    readReply: async () => {
      const r = idx < replies.length ? replies[idx] : null;
      idx += 1;
      return r;
    },
  };
  const f0 = new F0Relay(store, bridge, { maxPolls: 5, delayMs: 1 });
  return { store, queue, f0, bridge };
}

describe('SpecsOrchestrator', () => {
  it('ingest cria features a partir de tasks prontas', async () => {
    const env = makeEnv([]);
    const { adapter } = makeBoard([{ id: '10', title: 'Login', description: '', acs: ['AC-001'], designRefs: [], status: 'ready' }]);
    const orc = new SpecsOrchestrator({ store: env.store, queue: env.queue, f0: env.f0, board: adapter, driver: makeDriver().driver, specRead, softCap: 0, projectRoot: '/tmp' });
    const created = await orc.ingest();
    expect(created.length).toBe(1);
    expect(env.store.get(created[0])?.boardTaskId).toBe('10');
    expect(env.store.events.some((e) => e.type === 'mapped')).toBe(true);
  });

  it('ingest não duplica tasks já mapeadas', async () => {
    const env = makeEnv([]);
    const { adapter } = makeBoard([{ id: '10', title: 'Login', description: '', acs: ['AC-001'], designRefs: [], status: 'ready' }]);
    const orc = new SpecsOrchestrator({ store: env.store, queue: env.queue, f0: env.f0, board: adapter, driver: makeDriver().driver, specRead, softCap: 0, projectRoot: '/tmp' });
    await orc.ingest();
    const again = await orc.ingest();
    expect(again.length).toBe(0);
  });

  it('runF0 retorna answered quando bridge responde', async () => {
    const env = makeEnv(['sim']);
    const { adapter } = makeBoard([]);
    env.store.add({ id: 'F-001', boardTaskId: '10', title: 'T', state: 'CLAIMED', acs: ['AC-001'], designRefs: [] });
    const orc = new SpecsOrchestrator({ store: env.store, queue: env.queue, f0: env.f0, board: adapter, driver: makeDriver().driver, specRead, softCap: 0, projectRoot: '/tmp' });
    const r = await orc.runF0('F-001', [{ acId: 'AC-001', vague: true }]);
    expect(r).toBe('answered');
    expect(env.store.get('F-001')?.state).toBe('READY');
  });

  it('processFeature completa o loop e posta delivery', async () => {
    const env = makeEnv(['sim']);
    const { adapter, posted } = makeBoard([]);
    const driver = makeDriver();
    env.store.add({ id: 'F-001', boardTaskId: '10', title: 'Login', state: 'AVAILABLE', acs: ['AC-001'], designRefs: [] });
    const orc = new SpecsOrchestrator({ store: env.store, queue: env.queue, f0: env.f0, board: adapter, driver: driver.driver, specRead, softCap: 0, projectRoot: '/tmp' });
    const r = await orc.processFeature('F-001', 'devA');
    expect(r).toBe('done');
    expect(env.store.get('F-001')?.state).toBe('DONE');
    expect(posted.length).toBe(1);
    expect(posted[0]).toContain('# Delivery');
  });

  it('processFeature stalled quando F0 não responde', async () => {
    const env = makeEnv([]);
    const { adapter } = makeBoard([]);
    env.store.add({ id: 'F-001', boardTaskId: '10', title: 'Login', state: 'AVAILABLE', acs: ['AC-001'], designRefs: [] });
    const orc = new SpecsOrchestrator({ store: env.store, queue: env.queue, f0: env.f0, board: adapter, driver: makeDriver().driver, specRead, softCap: 0, projectRoot: '/tmp' });
    const r = await orc.processFeature('F-001', 'devA');
    expect(r).toBe('stalled');
  });
});
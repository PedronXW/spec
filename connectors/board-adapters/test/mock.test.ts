import { describe, it, expect } from 'vitest';
import { MockBoardAdapter } from '../src/mock.js';
import type { BoardTask } from '@specs/shared';

describe('MockBoardAdapter', () => {
  const readyTask: BoardTask = {
    id: '1',
    title: 'T1',
    description: 'd',
    acs: ['AC-001'],
    designRefs: [],
    status: 'ready',
  };
  const otherTask: BoardTask = {
    id: '2',
    title: 'T2',
    description: 'd',
    acs: [],
    designRefs: [],
    status: 'in-progress',
  };

  it('listReady retorna só as ready', async () => {
    const adapter = new MockBoardAdapter([readyTask, otherTask]);
    const tasks = await adapter.listReady();
    expect(tasks).toEqual([readyTask]);
  });

  it('postComment grava; readLastReply retorna reply quando addReply chamado, null antes', async () => {
    const adapter = new MockBoardAdapter();
    await adapter.postComment('1', 'hello');
    expect(adapter.comments).toEqual([{ taskId: '1', body: 'hello' }]);
    expect(await adapter.readLastReply('1', 'c0')).toBeNull();
    adapter.addReply('1', 'reply');
    expect(await adapter.readLastReply('1', 'c0')).toBe('reply');
  });

  it('updateStatus muda a task e registra statusUpdates', async () => {
    const adapter = new MockBoardAdapter([readyTask]);
    await adapter.updateStatus('1', 'done');
    expect(adapter.tasks[0]?.status).toBe('done');
    expect(adapter.statusUpdates).toEqual([{ taskId: '1', status: 'done' }]);
  });
});

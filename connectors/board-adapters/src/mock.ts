import type { BoardAdapter, BoardTask } from '@specs/shared';

export class MockBoardAdapter implements BoardAdapter {
  readonly name = 'mock';
  readonly tasks: BoardTask[] = [];
  readonly comments: Array<{ taskId: string; body: string }> = [];
  readonly statusUpdates: Array<{ taskId: string; status: string }> = [];
  private readonly replies = new Map<string, string[]>();

  constructor(initial: BoardTask[] = []) {
    this.tasks.push(...initial);
  }

  seed(task: BoardTask): void {
    this.tasks.push(task);
  }

  addReply(taskId: string, body: string): void {
    const list = this.replies.get(taskId) ?? [];
    list.push(body);
    this.replies.set(taskId, list);
  }

  async listReady(): Promise<BoardTask[]> {
    return this.tasks.filter((task) => task.status === 'ready');
  }

  async postComment(taskId: string, body: string): Promise<void> {
    this.comments.push({ taskId, body });
  }

  async readLastReply(taskId: string, commentId: string): Promise<string | null> {
    const list = this.replies.get(taskId);
    if (!list || list.length === 0) return null;
    const index = Number(commentId.slice(1));
    if (Number.isNaN(index) || index < 0) return null;
    const after = list.slice(index);
    return after.length > 0 ? (after[after.length - 1] ?? null) : null;
  }

  async updateStatus(taskId: string, status: string): Promise<void> {
    const task = this.tasks.find((t) => t.id === taskId);
    if (task) task.status = status;
    this.statusUpdates.push({ taskId, status });
  }
}

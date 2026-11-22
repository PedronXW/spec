import type { BoardAdapter, BoardTask } from '@specs/shared';

export interface GithubConfig {
  owner: string;
  repo: string;
  token: string;
  readyLabel?: string;
  statusLabelPrefix?: string;
}

export type HttpFn = (url: string, init?: RequestInit) => Promise<Response>;

export class BoardAdapterError extends Error {}

const AC_RE = /\bAC-\d+\b/g;
const DESIGN_URL_RE = /https:\/\/[^\s)]+/g;

export function parseAcs(body: string): string[] {
  const found = new Set<string>();
  const lines = body.split('\n');
  let inCriteria = false;
  for (const line of lines) {
    const trimmed = line.trim();
    if (/^##\s*Critérios/i.test(trimmed) || /^ACs:/i.test(trimmed)) {
      inCriteria = true;
      continue;
    }
    if (inCriteria && /^##/.test(trimmed)) {
      inCriteria = false;
    }
    if (inCriteria) {
      const m = trimmed.match(AC_RE);
      if (m) for (const ac of m) found.add(ac);
    }
  }
  for (const m of body.match(AC_RE) ?? []) found.add(m);
  return [...found];
}

export function parseDesignRefs(body: string): string[] {
  const found = new Set<string>();
  for (const url of body.match(DESIGN_URL_RE) ?? []) {
    if (url.includes('figma.com')) found.add(url);
  }
  return [...found];
}

export class GitHubIssuesAdapter implements BoardAdapter {
  readonly name = 'github-issues';

  constructor(
    private readonly config: GithubConfig,
    private readonly httpFn: HttpFn = globalThis.fetch,
  ) {}

  private async api(path: string, init?: RequestInit): Promise<unknown> {
    const url = `https://api.github.com/repos/${this.config.owner}/${this.config.repo}/${path}`;
    const res = await this.httpFn(url, {
      ...init,
      headers: {
        Authorization: `Bearer ${this.config.token}`,
        Accept: 'application/vnd.github+json',
        'User-Agent': 'specs',
        ...init?.headers,
      },
    });
    if (!res.ok) {
      throw new BoardAdapterError(`GitHub API ${res.status} on ${path}`);
    }
    return res.json();
  }

  async listReady(): Promise<BoardTask[]> {
    const data = (await this.api(
      'issues?state=open&sort=updated&per_page=50',
    )) as Array<{
      number: number;
      title: string;
      body: string | null;
      labels: Array<{ name: string }>;
    }>;
    const readyLabel = this.config.readyLabel;
    const tasks: BoardTask[] = [];
    for (const issue of data) {
      const body = issue.body ?? '';
      const labels = issue.labels.map((l) => l.name);
      const isReady = readyLabel
        ? labels.includes(readyLabel)
        : body.length > 0;
      if (!isReady) continue;
      tasks.push({
        id: String(issue.number),
        title: issue.title,
        description: body,
        acs: parseAcs(body),
        designRefs: parseDesignRefs(body),
        status: labels.join(','),
      });
    }
    return tasks;
  }

  async postComment(taskId: string, body: string): Promise<void> {
    await this.api(`issues/${taskId}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ body }),
    });
  }

  async readLastReply(taskId: string, commentId: string): Promise<string | null> {
    const data = (await this.api(
      `issues/${taskId}/comments?per_page=100`,
    )) as Array<{ id: number; body: string; user: { login: string } | null }>;
    const after = Number(commentId);
    for (const comment of data) {
      if (comment.id > after && comment.user?.login !== 'github-actions[bot]') {
        return comment.body;
      }
    }
    return null;
  }

  async updateStatus(taskId: string, status: string): Promise<void> {
    if (status === 'done') {
      await this.api(`issues/${taskId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state: 'closed' }),
      });
      return;
    }
    if (status.startsWith('label:')) {
      const label = status.slice('label:'.length);
      await this.api(`issues/${taskId}/labels`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ labels: [label] }),
      });
      return;
    }
    if (status === 'open') {
      await this.api(`issues/${taskId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state: 'open' }),
      });
    }
  }
}
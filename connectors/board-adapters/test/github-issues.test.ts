import { describe, it, expect } from 'vitest';
import {
  GitHubIssuesAdapter,
  BoardAdapterError,
  parseAcs,
  parseDesignRefs,
} from '../src/github-issues.js';
import type { HttpFn } from '../src/github-issues.js';

describe('parseAcs', () => {
  it('extrai ACs de um checklist', () => {
    const body = '## Critérios\n- [ ] AC-001 implementar\n- [ ] AC-002 testar\n';
    expect(parseAcs(body)).toEqual(['AC-001', 'AC-002']);
  });

  it('extrai ACs de uma seção ACs:', () => {
    const body = 'ACs:\n- AC-010\n- AC-011\n';
    expect(parseAcs(body)).toEqual(['AC-010', 'AC-011']);
  });

  it('extrai AC- citado no texto', () => {
    expect(parseAcs('refere-se a AC-020 no corpo')).toEqual(['AC-020']);
  });

  it('deduplica ACs repetidas', () => {
    const body = '## Critérios\n- [ ] AC-001\n- [ ] AC-001\nAC-001';
    expect(parseAcs(body)).toEqual(['AC-001']);
  });
});

describe('parseDesignRefs', () => {
  it('extrai URLs do figma', () => {
    const body = 'design: https://www.figma.com/file/abc/def';
    expect(parseDesignRefs(body)).toEqual(['https://www.figma.com/file/abc/def']);
  });

  it('ignora URLs que não são do figma', () => {
    expect(parseDesignRefs('veja https://example.com/x')).toEqual([]);
  });

  it('retorna [] sem URL', () => {
    expect(parseDesignRefs('sem links')).toEqual([]);
  });
});

describe('GitHubIssuesAdapter', () => {
  const config = {
    owner: 'acme',
    repo: 'repo',
    token: 'tok',
    readyLabel: 'ready',
  };

  it('listReady filtra por readyLabel e mapeia', async () => {
    const httpFn: HttpFn = async () =>
      ({
        ok: true,
        json: async () => [
          {
            number: 1,
            title: 'T1',
            body: 'AC-001\n- [ ] AC-002',
            labels: [{ name: 'ready' }],
          },
          {
            number: 2,
            title: 'T2',
            body: 'AC-003',
            labels: [{ name: 'other' }],
          },
        ],
      }) as Response;
    const adapter = new GitHubIssuesAdapter(config, httpFn);
    const tasks = await adapter.listReady();
    expect(tasks).toHaveLength(1);
    expect(tasks[0]).toMatchObject({
      id: '1',
      title: 'T1',
      acs: ['AC-001', 'AC-002'],
      status: 'ready',
    });
  });

  it('postComment envia URL, body e header Authorization', async () => {
    let capturedUrl = '';
    let capturedInit: RequestInit | undefined;
    const httpFn: HttpFn = async (url, init) => {
      capturedUrl = url;
      capturedInit = init;
      return { ok: true, json: async () => ({}) } as Response;
    };
    const adapter = new GitHubIssuesAdapter(config, httpFn);
    await adapter.postComment('5', 'hello');
    expect(capturedUrl).toContain('/issues/5/comments');
    expect(capturedInit?.method).toBe('POST');
    expect(capturedInit?.body).toBe(JSON.stringify({ body: 'hello' }));
    const headers = capturedInit?.headers as Record<string, string>;
    expect(headers.Authorization).toBe('Bearer tok');
  });

  it('readLastReply retorna null sem comentários novos', async () => {
    const httpFn: HttpFn = async () =>
      ({
        ok: true,
        json: async () => [{ id: 1, body: 'old', user: { login: 'pm' } }],
      }) as Response;
    const adapter = new GitHubIssuesAdapter(config, httpFn);
    expect(await adapter.readLastReply('5', '1')).toBeNull();
  });

  it('readLastReply retorna body quando há comentário pós commentId', async () => {
    const httpFn: HttpFn = async () =>
      ({
        ok: true,
        json: async () => [
          { id: 1, body: 'old', user: { login: 'pm' } },
          { id: 2, body: 'new reply', user: { login: 'pm' } },
        ],
      }) as Response;
    const adapter = new GitHubIssuesAdapter(config, httpFn);
    expect(await adapter.readLastReply('5', '1')).toBe('new reply');
  });

  it('updateStatus com done chama PATCH com state closed', async () => {
    let capturedInit: RequestInit | undefined;
    const httpFn: HttpFn = async (_url, init) => {
      capturedInit = init;
      return { ok: true, json: async () => ({}) } as Response;
    };
    const adapter = new GitHubIssuesAdapter(config, httpFn);
    await adapter.updateStatus('5', 'done');
    expect(capturedInit?.method).toBe('PATCH');
    expect(capturedInit?.body).toBe(JSON.stringify({ state: 'closed' }));
  });

  it('lança BoardAdapterError quando a API falha', async () => {
    const httpFn: HttpFn = async () =>
      ({ ok: false, status: 401, json: async () => ({}) }) as Response;
    const adapter = new GitHubIssuesAdapter(config, httpFn);
    await expect(adapter.listReady()).rejects.toThrow(BoardAdapterError);
  });
});
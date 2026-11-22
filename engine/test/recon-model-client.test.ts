import { describe, it, expect } from 'vitest';
import { ModelClientError, OpenAICompatibleClient } from '../src/recon/model-client.js';

describe('OpenAICompatibleClient', () => {
  it('chama /chat/completions e retorna o conteúdo da resposta', async () => {
    let capturedUrl = '';
    let capturedInit: RequestInit | undefined;
    const httpFn = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedUrl = url;
      capturedInit = init;
      return {
        ok: true,
        status: 200,
        json: async (): Promise<unknown> => ({ choices: [{ message: { content: 'olá' } }] }),
      } as Response;
    };
    const client = new OpenAICompatibleClient({
      apiKey: 'sk-test',
      baseUrl: 'https://api.example.com/v1',
      model: 'm1',
      httpFn,
    });
    const result = await client.complete({ prompt: 'opa' });
    expect(result).toBe('olá');
    expect(capturedUrl).toBe('https://api.example.com/v1/chat/completions');
    expect(capturedInit?.method).toBe('POST');
    expect(capturedInit?.headers).toMatchObject({ Authorization: 'Bearer sk-test' });
    const body = JSON.parse(String(capturedInit?.body)) as {
      model: string;
      messages: Array<{ role: string; content: string }>;
      temperature: number;
    };
    expect(body.model).toBe('m1');
    expect(body.messages).toEqual([{ role: 'user', content: 'opa' }]);
    expect(body.temperature).toBe(0);
  });

  it('usa defaults de base URL e modelo', async () => {
    let url = '';
    const httpFn = async (u: string): Promise<Response> => {
      url = u;
      return { ok: true, status: 200, json: async (): Promise<unknown> => ({ choices: [] }) } as Response;
    };
    const client = new OpenAICompatibleClient({ apiKey: 'sk-test', httpFn });
    await client.complete({ prompt: 'opa' });
    expect(url).toBe('https://api.openai.com/v1/chat/completions');
  });

  it('lança ModelClientError quando a resposta não é ok', async () => {
    const httpFn = async (): Promise<Response> =>
      ({ ok: false, status: 401, text: async () => 'x' }) as Response;
    const client = new OpenAICompatibleClient({ apiKey: 'sk-test', httpFn });
    await expect(client.complete({ prompt: 'opa' })).rejects.toBeInstanceOf(ModelClientError);
    await expect(client.complete({ prompt: 'opa' })).rejects.toThrow('HTTP 401');
  });
});
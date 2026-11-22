// ---------------------------------------------------------------------------
// Cliente de modelo plugável — Noop por padrão, OpenAI-compatible real via fetch.
// ---------------------------------------------------------------------------

export interface ModelRequest {
  prompt: string;
}

export interface ModelClient {
  complete(req: ModelRequest): Promise<string>;
}

export class NoopModelClient implements ModelClient {
  async complete(_req: ModelRequest): Promise<string> {
    return '';
  }
}

export interface ModelClientFactory {
  (key: string): ModelClient;
}

export interface OpenAiOptions {
  apiKey: string;
  baseUrl?: string;
  model?: string;
  httpFn?: (url: string, init?: RequestInit) => Promise<Response>;
}

export class ModelClientError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'ModelClientError';
  }
}

export class OpenAICompatibleClient implements ModelClient {
  constructor(private opts: OpenAiOptions) {}

  async complete(req: ModelRequest): Promise<string> {
    const baseUrl = this.opts.baseUrl ?? 'https://api.openai.com/v1';
    const model = this.opts.model ?? 'gpt-4o-mini';
    const httpFn = this.opts.httpFn ?? globalThis.fetch;
    const res = await httpFn(`${baseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${this.opts.apiKey}`,
      },
      body: JSON.stringify({
        model,
        messages: [{ role: 'user', content: req.prompt }],
        temperature: 0,
      }),
    });
    if (!res.ok) {
      throw new ModelClientError(`HTTP ${res.status}: ${await res.text()}`);
    }
    const data = (await res.json()) as { choices?: Array<{ message?: { content?: string } }> };
    return data.choices?.[0]?.message?.content ?? '';
  }
}

export const defaultModelClientFactory: ModelClientFactory = (key: string): ModelClient => {
  if (key === '') {
    return new NoopModelClient();
  }
  return new OpenAICompatibleClient({
    apiKey: key,
    baseUrl: process.env.SPECS_LLM_BASE_URL,
    model: process.env.SPECS_LLM_MODEL,
  });
};
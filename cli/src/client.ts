// specs CLI — cliente HTTP do modo remote (autenticado na API).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { homedir } from 'node:os';

export interface SpecsConfig {
  baseUrl: string;
  token?: string;
}

export interface User {
  id: string;
  email: string;
  role?: string;
  memberships?: { orgId: string; role: string }[];
}

export interface Feature {
  fid: string;
  id?: string;
  title?: string;
  status?: string;
  kind?: string;
  acs?: unknown[];
  events?: unknown[];
}

export interface OrgProject {
  id: string;
  slug?: string;
  name?: string;
  artifactPreset?: string;
  status?: string;
}

export interface OrgView {
  org: { name?: string; id?: string; slug?: string };
  projects: OrgProject[];
  membership?: unknown;
}

export interface Notification {
  type?: string;
  message?: string;
}

export class ApiError extends Error {
  readonly status: number;
  readonly reason: string;
  constructor(status: number, reason: string) {
    super(reason);
    this.name = 'ApiError';
    this.status = status;
    this.reason = reason;
  }
}

export class SpecsClient {
  constructor(private cfg: SpecsConfig) {}

  get token(): string | undefined {
    return this.cfg.token;
  }

  get baseUrl(): string {
    return this.cfg.baseUrl;
  }

  async login(email: string, password: string): Promise<{ token: string; user: User }> {
    const data = (await this.req('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })) as { token: string; user: User };
    this.cfg.token = data.token;
    return data;
  }

  async me(): Promise<User> {
    const data = (await this.req('/auth/me')) as { user: User };
    return data.user;
  }

  async org(slug: string): Promise<OrgView> {
    return (await this.req(`/orgs/${encodeURIComponent(slug)}`)) as OrgView;
  }

  async features(projectId: string): Promise<Feature[]> {
    return (await this.req(`/projects/${encodeURIComponent(projectId)}/features`)) as Feature[];
  }

  async createFeature(projectId: string, title: string, story?: string): Promise<Feature> {
    return (await this.req(`/projects/${encodeURIComponent(projectId)}/features`, {
      method: 'POST',
      body: JSON.stringify({ title, story }),
    })) as Feature;
  }

  async feature(id: string): Promise<Feature> {
    return (await this.req(`/features/${encodeURIComponent(id)}`)) as Feature;
  }

  async addAc(id: string, label: string, description: string): Promise<unknown> {
    return this.req(`/features/${encodeURIComponent(id)}/acs`, {
      method: 'POST',
      body: JSON.stringify({ label, description }),
    });
  }

  async start(id: string): Promise<{ ok: boolean }> {
    return (await this.req(`/features/${encodeURIComponent(id)}/start`, { method: 'POST' })) as { ok: boolean };
  }

  async buildOk(id: string): Promise<{ ok: boolean }> {
    return (await this.req(`/features/${encodeURIComponent(id)}/build-report`, {
      method: 'POST',
      body: JSON.stringify({ ok: true }),
    })) as { ok: boolean };
  }

  async approve(id: string, reviewer?: string): Promise<{ ok: boolean }> {
    return (await this.req(`/features/${encodeURIComponent(id)}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reviewer }),
    })) as { ok: boolean };
  }

  async deliver(id: string, sha: string): Promise<{ ok: boolean }> {
    return (await this.req(`/features/${encodeURIComponent(id)}/deliver`, {
      method: 'POST',
      body: JSON.stringify({ sha }),
    })) as { ok: boolean };
  }

  async notifications(): Promise<Notification[]> {
    return (await this.req('/notifications')) as Notification[];
  }

  private async req(path: string, opts: RequestInit = {}): Promise<unknown> {
    const headers = new Headers(opts.headers);
    if (this.cfg.token) headers.set('Authorization', `Bearer ${this.cfg.token}`);
    if (opts.body !== undefined) headers.set('content-type', 'application/json');
    const res = await fetch(`${this.cfg.baseUrl}${path}`, { ...opts, headers });
    let body: unknown = null;
    const text = await res.text();
    if (text) {
      try {
        body = JSON.parse(text) as unknown;
      } catch {
        body = text;
      }
    }
    if (!res.ok) {
      const reason =
        typeof body === 'object' && body !== null
          ? ((body as { reason?: string }).reason ?? res.statusText)
          : res.statusText;
      throw new ApiError(res.status, reason);
    }
    return body;
  }
}

function configPath(): string {
  return join(homedir(), '.specs', 'config.json');
}

export function loadConfig(): SpecsConfig {
  const baseUrl = process.env.SPECS_API ?? 'http://127.0.0.1:7373';
  let token: string | undefined = process.env.SPECS_TOKEN;
  const file = configPath();
  if (token === undefined && existsSync(file)) {
    try {
      const parsed = JSON.parse(readFileSync(file, 'utf8')) as { token?: string };
      token = parsed.token;
    } catch {
      // configuração inválida → ignora e segue sem token
    }
  }
  return { baseUrl, token };
}

export function saveConfig(cfg: SpecsConfig): void {
  const file = configPath();
  mkdirSync(join(homedir(), '.specs'), { recursive: true });
  writeFileSync(file, JSON.stringify({ token: cfg.token, baseUrl: cfg.baseUrl }, null, 2));
}
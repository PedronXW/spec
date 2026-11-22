import { describe, it, expect } from 'vitest';
import { NoopModelClient, OpenAICompatibleClient, defaultModelClientFactory } from '../src/recon/model-client.js';
import { AGENTS, buildExtraction, ReconPipeline } from '../src/recon/pipeline.js';
import type { ReconContext } from '../src/recon/pipeline.js';

const ctx: ReconContext = {
  projectRoot: '/tmp/proj',
  tree: ['src/', 'src/app.ts', 'tests/'],
  configKeys: { packageJson: ['scripts', 'deps'] },
  commands: { test: 'npm test', lint: 'npm run lint' },
  specread: ['src/**', 'README.md'],
};

describe('NoopModelClient', () => {
  it('retorna string vazia', async () => {
    expect(await new NoopModelClient().complete({ prompt: 'x' })).toBe('');
  });
});

describe('defaultModelClientFactory', () => {
  it('chave vazia → NoopModelClient', () => {
    expect(defaultModelClientFactory('')).toBeInstanceOf(NoopModelClient);
  });
  it('chave não-vazia → OpenAICompatibleClient real', () => {
    expect(defaultModelClientFactory('k')).toBeInstanceOf(OpenAICompatibleClient);
  });
});

describe('buildExtraction', () => {
  it('inclui árvore, chaves, comandos e regra de segredos', () => {
    const prompt = buildExtraction(ctx, 'stack');
    expect(prompt).toContain('src/app.ts');
    expect(prompt).toContain('configKeys' in {} ? 'packageJson' : 'packageJson');
    expect(prompt).toContain('npm test');
    expect(prompt).toContain('NUNCA abra .env');
    expect(prompt).toContain('specread');
  });
});

describe('ReconPipeline', () => {
  it('com client fake gera seções, profile JSON e hypothesis', async () => {
    const client = { complete: async ({ prompt }: { prompt: string }) => `seção-${prompt.includes("'stack'") ? 'stack' : 'outro'}` };
    const pipe = new ReconPipeline(client);
    const res = await pipe.run(ctx, ['stack', 'docs']);
    expect(res.hypothesis).toBe(true);
    expect(res.sections.length).toBe(2);
    expect(res.sections[0]?.agent).toBe('stack');
    const parsed = JSON.parse(res.profile) as { hypothesis: boolean; sections: unknown[] };
    expect(parsed.hypothesis).toBe(true);
  });

  it('com NoopModelClient usa placeholder não-vazio', async () => {
    const pipe = new ReconPipeline(new NoopModelClient());
    const res = await pipe.run(ctx, ['compliance']);
    expect(res.sections[0]?.text).toContain('valide manualmente');
  });

  it('AGENTS tem 6 membros', () => {
    expect(AGENTS).toHaveLength(6);
  });
});
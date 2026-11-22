import type { ModelClient } from './model-client.js';

// ---------------------------------------------------------------------------
// Recon full — pipeline de 6 agentes especializados com extração zero-conteúdo.
// Resultado é um rascunho (hypothesis) para validação humana.
// ---------------------------------------------------------------------------

export type ReconAgent = 'stack' | 'architecture' | 'tests' | 'conventions' | 'docs' | 'compliance';

export const AGENTS: ReconAgent[] = ['stack', 'architecture', 'tests', 'conventions', 'docs', 'compliance'];

export interface ReconContext {
  projectRoot: string;
  tree: string[];
  configKeys: Record<string, string[]>;
  commands: { test?: string; lint?: string };
  specread: string[];
}

export interface ReconSection {
  agent: ReconAgent;
  text: string;
}

export interface ReconResult {
  profile: string;
  sections: ReconSection[];
  hypothesis: true;
}

const AGENT_LABEL: Record<ReconAgent, string> = {
  stack: 'stack',
  architecture: 'arquitetura',
  tests: 'testes',
  conventions: 'convenções',
  docs: 'documentação',
  compliance: 'compliance',
};

export function buildExtraction(ctx: ReconContext, agent: ReconAgent): string {
  const lines: string[] = [
    `Você é o agente de recon '${agent}' (${AGENT_LABEL[agent]}).`,
    'Analise a ESTRUTURA derivada abaixo (nunca leia corpo de arquivo):',
    '',
    'Árvore (caminhos):',
    ...ctx.tree.map((p) => `- ${p}`),
    '',
    'Chaves de config (sem valores):',
    ...Object.entries(ctx.configKeys).map(([k, v]) => `- ${k}: ${v.join(', ')}`),
    '',
    `Comandos: test=${ctx.commands.test ?? '(não detectado)'} lint=${ctx.commands.lint ?? '(não detectado)'}`,
    '',
    'REGRAS DE SEGURANÇA: leia somente o que está em specread; NUNCA abra .env ou arquivos de segredo.',
    `specread: ${ctx.specread.join(', ') || '(vazio — nada legível)'}`,
    '',
    'Produza um resumo curto da sua seção (nossa schema de perfil de projeto).',
  ];
  return lines.join('\n');
}

export class ReconPipeline {
  constructor(private readonly client: ModelClient) {}

  async run(ctx: ReconContext, agents: ReconAgent[] = AGENTS): Promise<ReconResult> {
    const sections: ReconSection[] = [];
    for (const agent of agents) {
      const prompt = buildExtraction(ctx, agent);
      const text = await this.client.complete({ prompt });
      sections.push({ agent, text: text || '(não analisado — valide manualmente)' });
    }
    const profile = JSON.stringify({ hypothesis: true, sections });
    return { profile, sections, hypothesis: true };
  }
}
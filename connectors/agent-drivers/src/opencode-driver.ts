import { execFile, spawnSync } from 'node:child_process';
import { promisify } from 'node:util';
import type { AgentContext, AgentDriver, PipelineStep, StepResult } from '@specs/shared';

// ---------------------------------------------------------------------------
// Driver de agente "opencode" — executa passos do pipeline via CLI do opencode
// ---------------------------------------------------------------------------

export interface ExecFn {
  (cmd: string, args: string[], opts: { cwd: string; timeoutMs: number }): Promise<{
    exitCode: number;
    output: string;
  }>;
}

const execFileAsync = promisify(execFile);

const defaultExecFn: ExecFn = async (cmd, args, opts) => {
  try {
    const { stdout, stderr } = await execFileAsync(cmd, args, {
      cwd: opts.cwd,
      timeout: opts.timeoutMs,
      shell: false,
    });
    return { exitCode: 0, output: `${stdout}${stderr}`.trim() };
  } catch (err) {
    return { exitCode: 1, output: String(err) };
  }
};

export class OpenCodeDriver implements AgentDriver {
  readonly name = 'opencode';
  private readonly execFn: ExecFn;
  private readonly detectFn?: () => boolean;

  constructor(opts?: { execFn?: ExecFn; detectFn?: () => boolean }) {
    this.execFn = opts?.execFn ?? defaultExecFn;
    this.detectFn = opts?.detectFn;
  }

  available(): boolean {
    if (this.detectFn) return this.detectFn();
    const res = spawnSync('opencode', ['--version'], { stdio: 'ignore' });
    return res.status === 0;
  }

  async runStep(step: PipelineStep, ctx: AgentContext, instructions: string): Promise<StepResult> {
    const prompt = buildPrompt(step, ctx, instructions);
    const { exitCode, output } = await this.execFn('opencode', ['run', prompt], {
      cwd: ctx.worktreePath,
      timeoutMs: 600_000,
    });
    return {
      ok: exitCode === 0,
      exitCode,
      output,
      summary: exitCode === 0 ? 'etapa concluída' : 'etapa falhou',
    };
  }
}

export function buildPrompt(step: PipelineStep, ctx: AgentContext, instructions: string): string {
  const lines: string[] = [];

  lines.push('Você é um agente de implementação do Specs. Trabalhe DENTRO da worktree indicada.');
  lines.push('');
  lines.push(`Worktree: ${ctx.worktreePath}`);
  lines.push(`Spec: ${ctx.specPath}`);
  lines.push('');

  lines.push('Critérios de aceite (ACs):');
  for (const ac of ctx.acs) lines.push(`- ${ac}`);
  lines.push('');

  if (ctx.designRefs.length > 0) {
    lines.push('Referências de design:');
    for (const ref of ctx.designRefs) lines.push(`- ${ref}`);
    lines.push('');
  }

  lines.push('Arquivos permitidos para LEITURA (specread) — NUNCA leia fora desta lista:');
  for (const entry of ctx.specread.entries) lines.push(`- ${entry}`);
  lines.push('');

  if (ctx.projectProfilePath) {
    lines.push(`Perfil do projeto: ${ctx.projectProfilePath}`);
    lines.push('');
  }

  lines.push(`Passo atual: ${step}`);
  switch (step) {
    case 'tests':
      lines.push('Escreva os TESTES ANTES do código (TDD). Garanta que os testes cobrem os ACs.');
      break;
    case 'implement':
      lines.push('Implemente até que os testes passem. Não deixe testes quebrados.');
      break;
    case 'docs':
      lines.push('Documente citando os ACs correspondentes.');
      break;
    case 'review':
      lines.push('Revise o diff da worktree e aponte problemas.');
      break;
  }
  lines.push('');

  lines.push('REGRAS DE SEGURANÇA:');
  lines.push('- NÃO leia arquivos fora do specread.');
  lines.push('- NUNCA abra .env ou segredos.');
  lines.push('');

  lines.push('Instruções adicionais:');
  lines.push(instructions);

  return lines.join('\n');
}
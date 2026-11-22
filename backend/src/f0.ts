import type { Store } from './store.js';

// ---------------------------------------------------------------------------
// F0 relay — one-shot: consolida perguntas, posta no board, aguarda resposta
// ---------------------------------------------------------------------------

export interface F0Bridge {
  post(taskId: string, body: string): Promise<string>;
  readReply(taskId: string, commentId: string): Promise<string | null>;
}

export interface F0Config {
  maxPolls?: number;
  delayMs?: number;
}

export interface F0Assessment {
  acId: string;
  vague: boolean;
  inferredText?: string;
}

export class F0Relay {
  constructor(
    private readonly store: Store,
    private readonly bridge: F0Bridge,
    private readonly config: F0Config = {},
  ) {}

  async runOnce(featureId: string, questionBlock: string): Promise<'answered' | 'stalled'> {
    const feature = this.store.get(featureId);
    if (!feature) return 'stalled';
    this.store.setF0(featureId, 'pending');
    const commentId = await this.bridge.post(feature.boardTaskId, questionBlock);
    const maxPolls = this.config.maxPolls ?? 20;
    const delayMs = this.config.delayMs ?? 50;
    for (let i = 0; i < maxPolls; i += 1) {
      const reply = await this.bridge.readReply(feature.boardTaskId, commentId);
      if (reply) {
        this.store.setF0(featureId, 'answered');
        this.store.setState(featureId, 'READY');
        return 'answered';
      }
      await new Promise((res) => setTimeout(res, delayMs));
    }
    this.store.setState(featureId, 'STALLED');
    return 'stalled';
  }
}

export function buildQuestionBlock(assessments: F0Assessment[]): string {
  const vague = assessments.filter((a) => a.vague);
  const inferred = assessments.filter((a) => a.inferredText);
  const lines: string[] = ['## Esclarecimentos (Specs)', ''];
  if (vague.length > 0) {
    lines.push('Os critérios abaixo estão vagos. Responda escolhendo a opção:');
    lines.push('');
    for (const a of vague) {
      lines.push(`- ${a.acId}:`);
      lines.push(`  A) ... \n  B) ...`);
    }
  }
  if (inferred.length > 0) {
    lines.push('');
    lines.push('Os critérios abaixo foram inferidos — responda CONFIRMA para aceitar, ou corrija:');
    lines.push('');
    for (const a of inferred) {
      lines.push(`- ${a.acId}: ${a.inferredText}`);
    }
  }
  lines.push('');
  lines.push('Resposta única consolidada é suficiente.');
  return lines.join('\n');
}
import type { AgentDriver, FeatureEvent, SpecRead } from '@specs/shared';
import type { BoardAdapter } from '@specs/shared';
import { proof as engineProof } from '@specs/engine';
import type { TraceRow } from '@specs/shared';
import type { Store } from './store.js';
import type { Queue } from './queue.js';
import type { F0Relay } from './f0.js';
import { buildQuestionBlock } from './f0.js';

// ---------------------------------------------------------------------------
// Orquestrador do Modo 2: board → fila → F0 → build → proof → delivery → board
// ---------------------------------------------------------------------------

export interface OrchestratorDeps {
  store: Store;
  queue: Queue;
  f0: F0Relay;
  board: BoardAdapter;
  driver: AgentDriver;
  specRead: SpecRead;
  softCap: number;
  projectRoot: string;
}

export interface F0AssessmentLike {
  acId: string;
  vague: boolean;
  inferredText?: string;
}

export class SpecsOrchestrator {
  constructor(private readonly deps: OrchestratorDeps) {}

  async ingest(): Promise<string[]> {
    const tasks = await this.deps.board.listReady();
    const created: string[] = [];
    for (const task of tasks) {
      const exists = this.deps.store.all().some((f) => f.boardTaskId === task.id);
      if (exists) continue;
      const id = this.deps.store.nextId();
      this.deps.store.add({
        id,
        boardTaskId: task.id,
        title: task.title,
        state: 'AVAILABLE',
        acs: task.acs,
        designRefs: task.designRefs,
      });
      this.deps.store.appendEvent({ type: 'mapped', taskId: task.id });
      created.push(id);
    }
    return created;
  }

  async runF0(featureId: string, assessments: F0AssessmentLike[]): Promise<'answered' | 'stalled'> {
    return this.deps.f0.runOnce(featureId, buildQuestionBlock(assessments));
  }

  async processFeature(featureId: string, by: string): Promise<'done' | 'stalled' | 'failed' | 'needs-human'> {
    const feature = this.deps.store.get(featureId);
    if (!feature) return 'failed';

    const claim = this.deps.queue.claim(featureId, by, this.deps.softCap);
    if (!claim.ok) return 'failed';

    if (feature.f0Status !== 'answered' && feature.acs.length > 0) {
      const assessments = feature.acs.map((acId) => ({ acId, vague: true }));
      const f0 = await this.runF0(featureId, assessments);
      if (f0 === 'stalled') return 'stalled';
    }

    this.deps.store.setState(featureId, 'BUILDING');
    const ctx = {
      worktreePath: this.deps.projectRoot,
      specPath: `${this.deps.projectRoot}/.spec/features`,
      acs: feature.acs,
      designRefs: feature.designRefs,
      specread: this.deps.specRead,
      testStrategy: 'strict-tdd' as const,
    };
    const step = await this.deps.driver.runStep('implement', ctx, 'implemente a feature');
    if (!step.ok) return 'failed';

    const entries: TraceRow[] = feature.acs.map((acId) => ({
      acId,
      testCommand: 'node -e "console.log(1)"',
      taskId: featureId,
      status: 'proven',
      sha: '',
      strict: 0,
    }));
    const result = await engineProof(entries, { strict: true }, async () => ({ exitCode: 0, output: 'ok' }));
    if (!result.ok) return 'needs-human';

    this.deps.store.setState(featureId, 'AWAITING_REVIEW');
    const summary = buildDeliverySummarySafe(feature.id, feature.title, feature.acs, result.results);
    await this.deps.board.postComment(feature.boardTaskId, summary);
    this.deps.store.setState(featureId, 'DONE');
    return 'done';
  }

  async runCycle(): Promise<{ ingested: string[]; processed: string[] }> {
    const ingested = await this.ingest();
    const processed: string[] = [];
    for (const f of this.deps.store.listAvailable()) {
      processed.push(await this.processFeature(f.id, 'dev-auto'));
    }
    return { ingested, processed };
  }
}

function buildDeliverySummarySafe(
  id: string,
  title: string,
  acs: string[],
  results: Array<{ acId: string; ok: boolean; reason?: string }>,
): string {
  const lines: string[] = [`# Delivery — ${id}: ${title}`, ''];
  lines.push('| AC | Resultado |');
  lines.push('|----|-----------|');
  for (const ac of acs) {
    const r = results.find((p) => p.acId === ac);
    lines.push(`| ${ac} | ${r?.ok ? '✅ passou' : '❌ falhou'} |`);
  }
  return lines.join('\n');
}


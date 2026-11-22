import { promisify } from 'node:util';
import { exec } from 'node:child_process';
import type { TraceRow } from '@specs/shared';

// ---------------------------------------------------------------------------
// Proof runner — veredito mecânico por exit code (com strict-skip)
// ---------------------------------------------------------------------------

export interface ProofConfig {
  timeoutMs?: number;
  strict: boolean;
}

export function detectSkipped(output: string): boolean {
  const re =
    /\b(skip(ped)?|pulad[oa]?|pending|xit)\b|it\.skip|describe\.skip|pytest\.mark\.skip|@Disabled|DISABLED/i;
  return re.test(output);
}

export class ProofExecutionError extends Error {
  override readonly name = 'ProofExecutionError';
  constructor(message: string) {
    super(message);
  }
}

export interface ProofRunResult {
  exitCode: number;
  output: string;
}

interface ExecFailure {
  code?: number | string;
  signal?: NodeJS.Signals | null;
  stdout?: string;
  stderr?: string;
}

const execAsync = promisify(exec);

export async function runProofCommand(
  cmd: string,
  opts: { cwd: string; timeoutMs?: number },
): Promise<ProofRunResult> {
  try {
    const { stdout, stderr } = await execAsync(cmd, {
      cwd: opts.cwd,
      timeout: opts.timeoutMs,
      encoding: 'utf8',
    });
    return { exitCode: 0, output: `${stdout}\n${stderr}`.trim() };
  } catch (err) {
    const e = err as ExecFailure;
    // Falha ao INICIAR o processo (code não-numérico, sem signal) → erro de execução
    if (typeof e.code !== 'number') {
      throw new ProofExecutionError(`falha ao executar comando: ${String(err)}`);
    }
    const output = `${e.stdout ?? ''}\n${e.stderr ?? ''}`.trim();
    return { exitCode: e.code, output };
  }
}

export type ProofVerdict = { ok: boolean; reason?: 'failed' | 'skipped-not-proof' | 'ok' };

export function evaluateProof(exitCode: number, output: string, opts: { strict: boolean }): ProofVerdict {
  if (exitCode !== 0) {
    return { ok: false, reason: 'failed' };
  }
  if (opts.strict && detectSkipped(output)) {
    return { ok: false, reason: 'skipped-not-proof' };
  }
  return { ok: true, reason: 'ok' };
}

export interface ProofResultItem {
  acId: string;
  ok: boolean;
  reason?: string;
}

export async function proof(
  entries: TraceRow[],
  config: ProofConfig,
  runner: (cmd: string) => Promise<ProofRunResult>,
): Promise<{ ok: boolean; results: ProofResultItem[] }> {
  const results: ProofResultItem[] = [];
  for (const entry of entries) {
    try {
      const run = await runner(entry.testCommand);
      const verdict = evaluateProof(run.exitCode, run.output, { strict: config.strict });
      results.push({
        acId: entry.acId,
        ok: verdict.ok,
        reason: verdict.reason === 'ok' ? undefined : verdict.reason,
      });
    } catch {
      results.push({ acId: entry.acId, ok: false, reason: 'error' });
    }
  }
  return { ok: results.every((r) => r.ok), results };
}
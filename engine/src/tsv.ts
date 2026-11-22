import type {
  AssumptionRow,
  CriteriaRow,
  Phase,
  PhaseRow,
  PhaseStatus,
  ReviewRow,
  TraceRow,
} from '@specs/shared';
import { PHASES } from '@specs/shared';

// ---------------------------------------------------------------------------
// Erros
// ---------------------------------------------------------------------------

export class TsvFieldError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'TsvFieldError';
  }
}

// ---------------------------------------------------------------------------
// Parser/serializer base
// ---------------------------------------------------------------------------

export function parseTsv<T>(content: string): string[][] {
  return content
    .split('\n')
    .map((line) => line.split('\t'))
    .filter((row) => row.some((cell) => cell !== ''));
}

export function serializeTsv(rows: string[][]): string {
  return rows.map((row) => row.join('\t')).join('\n');
}

export function validateNoTabs(value: string): boolean {
  if (value.includes('\t') || value.includes('\n')) {
    throw new TsvFieldError(`campo contém tab ou newline: ${JSON.stringify(value)}`);
  }
  return true;
}

// ---------------------------------------------------------------------------
// Registros
// ---------------------------------------------------------------------------

function isCommentRow(row: string[]): boolean {
  const first = row[0];
  return first !== undefined && first.startsWith('#');
}

function isPhase(value: string): value is Phase {
  return (PHASES as readonly string[]).includes(value);
}

export function parseCriteria(rows: string[][]): CriteriaRow[] {
  const result: CriteriaRow[] = [];
  for (const row of rows) {
    if (isCommentRow(row) || row.length !== 4) continue;
    const acId = row[0];
    const storyId = row[1];
    const description = row[2];
    const owner = row[3];
    if (acId === undefined || storyId === undefined || description === undefined || owner === undefined) continue;
    if (!/^AC-/.test(acId)) continue;
    result.push({ acId, storyId, description, owner });
  }
  return result;
}

export function parseTrace(rows: string[][]): TraceRow[] {
  const result: TraceRow[] = [];
  for (const row of rows) {
    if (isCommentRow(row) || row.length < 5 || row.length > 6) continue;
    const acId = row[0];
    const testCommand = row[1];
    const taskId = row[2];
    const status = row[3];
    const sha = row[4];
    if (acId === undefined || testCommand === undefined || taskId === undefined || status === undefined || sha === undefined) continue;
    if (!/^AC-/.test(acId)) continue;
    result.push({
      acId,
      testCommand,
      taskId,
      status: status as TraceRow['status'],
      sha,
      strict: row[5] === '1' ? 1 : 0,
    });
  }
  return result;
}

export function parseAssumptions(rows: string[][]): AssumptionRow[] {
  const result: AssumptionRow[] = [];
  for (const row of rows) {
    if (isCommentRow(row) || row.length !== 4) continue;
    const id = row[0];
    const kind = row[1];
    const status = row[2];
    const text = row[3];
    if (id === undefined || kind === undefined || status === undefined || text === undefined) continue;
    if (!/^[AQ]-/.test(id)) continue;
    result.push({
      id,
      kind: kind as AssumptionRow['kind'],
      status: status as AssumptionRow['status'],
      text,
    });
  }
  return result;
}

export function parseReviews(rows: string[][]): ReviewRow[] {
  const result: ReviewRow[] = [];
  for (const row of rows) {
    if (isCommentRow(row) || row.length !== 8) continue;
    const taskId = row[0];
    const status = row[1];
    const reviewer = row[2];
    const sha = row[3];
    const when = row[4];
    const auto = row[5];
    const deep = row[6];
    const fixes = row[7];
    if (
      taskId === undefined ||
      status === undefined ||
      reviewer === undefined ||
      sha === undefined ||
      when === undefined ||
      auto === undefined ||
      deep === undefined ||
      fixes === undefined
    ) {
      continue;
    }
    if (!/^T-/.test(taskId)) continue;
    result.push({
      taskId,
      status: status as ReviewRow['status'],
      reviewer,
      sha,
      when,
      auto: auto as ReviewRow['auto'],
      deep: deep as ReviewRow['deep'],
      fixes: Number(fixes),
    });
  }
  return result;
}

export function parsePhase(rows: string[][]): PhaseRow[] {
  const result: PhaseRow[] = [];
  for (const row of rows) {
    if (isCommentRow(row) || row.length !== 2) continue;
    const phase = row[0];
    const status = row[1];
    if (phase === undefined || status === undefined) continue;
    if (!isPhase(phase)) continue;
    result.push({ phase, status: status as PhaseStatus });
  }
  return result;
}

import { mkdirSync, writeFileSync, readFileSync, existsSync, readdirSync } from 'node:fs';
import { join, basename } from 'node:path';
import type { AssumptionRow, CriteriaRow, PhaseRow, TestStrategyLevel } from '@specs/shared';
import { parseTsv, serializeTsv, parseCriteria, parseAssumptions, parsePhase, parseTrace } from './tsv.js';
import { gateSpec } from './gates.js';
import { resolveStrategy } from './strategy.js';
import { assessAc } from './f0.js';

// ---------------------------------------------------------------------------
// Workspace de specs — domínio de features em disco (.spec/)
// ---------------------------------------------------------------------------

export class ProjectError extends Error {
  override readonly name = 'ProjectError';

  constructor(message: string) {
    super(message);
  }
}

export interface FeatureInput {
  specMarkdown: string;
  criteria: Array<Pick<CriteriaRow, 'acId' | 'storyId' | 'description'>>;
  assumptions: Array<Pick<AssumptionRow, 'id' | 'kind' | 'status' | 'text'>>;
}

export interface FeatureView {
  fid: string;
  fdir: string;
  specMarkdown: string;
  criteria: Array<Pick<CriteriaRow, 'acId' | 'storyId' | 'description'>>;
  acViolations: Array<{ ac: string; reason: string }>;
  assumptionsOpen: AssumptionRow[];
  phases: PhaseRow[];
  strategy: TestStrategyLevel;
  total: number;
  proven: number;
  pct: number;
}

// ---------------------------------------------------------------------------
// Estrutura do workspace
// ---------------------------------------------------------------------------

export function ensureProject(root: string): void {
  const specDir = join(root, '.spec');
  for (const dir of ['features', 'trees', 'locks']) {
    mkdirSync(join(specDir, dir), { recursive: true });
  }
  const gitignorePath = join(specDir, '.gitignore');
  if (!existsSync(gitignorePath)) {
    writeFileSync(gitignorePath, 'locks/\ntrees/\n', 'utf8');
  }
}

export function slugify(name: string): string {
  const normalized = name
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  return normalized === '' ? 'feature' : normalized;
}

export function nextFeatureId(root: string): string {
  const featuresDir = join(root, '.spec', 'features');
  let max = 0;
  if (existsSync(featuresDir)) {
    for (const entry of readdirSync(featuresDir)) {
      const match = /^F-(\d+)/.exec(entry);
      if (match !== null) {
        const n = Number(match[1]);
        if (n > max) max = n;
      }
    }
  }
  return `F-${String(max + 1).padStart(3, '0')}`;
}

export function featureDir(root: string, fid: string): string {
  const featuresDir = join(root, '.spec', 'features');
  if (!existsSync(featuresDir)) {
    throw new ProjectError(`feature ${fid} não encontrada em ${featuresDir}`);
  }
  const prefix = `${fid}-`;
  for (const entry of readdirSync(featuresDir)) {
    if (entry.startsWith(prefix)) {
      return join(featuresDir, entry);
    }
  }
  throw new ProjectError(`feature ${fid} não encontrada em ${featuresDir}`);
}

// ---------------------------------------------------------------------------
// Criação de features
// ---------------------------------------------------------------------------

function isValidCustomId(id: string): boolean {
  if (/^\d/.test(id)) return false;
  if (id.startsWith('-') || id.endsWith('-')) return false;
  if (!/^[A-Za-z0-9_-]+$/.test(id)) return false;
  if (/^F-\d/.test(id)) return false;
  return true;
}

export function createFeature(root: string, name: string, opts?: { slug?: string; id?: string }): string {
  ensureProject(root);
  const fid = opts?.id !== undefined ? opts.id : nextFeatureId(root);
  if (opts?.id !== undefined && !isValidCustomId(opts.id)) {
    throw new ProjectError(`id inválido para feature: ${opts.id}`);
  }
  const slug = opts?.slug !== undefined ? opts.slug : slugify(name);
  const featuresDir = join(root, '.spec', 'features');
  const fdir = join(featuresDir, `${fid}-${slug}`);
  for (const entry of readdirSync(featuresDir)) {
    if (entry.startsWith(`${fid}-`)) {
      throw new ProjectError(`feature ${fid} já existe`);
    }
  }
  mkdirSync(fdir, { recursive: true });
  writeFileSync(join(fdir, 'spec.md'), '', 'utf8');
  writeFileSync(join(fdir, 'criteria.reg'), '', 'utf8');
  writeFileSync(join(fdir, 'trace.tsv'), '', 'utf8');
  writeFileSync(join(fdir, 'assumptions.reg'), '', 'utf8');
  writeFileSync(join(fdir, 'state.tsv'), '', 'utf8');
  writeFileSync(join(fdir, 'reviews.reg'), '', 'utf8');
  writeFileSync(join(fdir, 'phase.tsv'), '', 'utf8');
  mkdirSync(join(fdir, 'tasks'), { recursive: true });
  return fid;
}

// ---------------------------------------------------------------------------
// Leitura/escrita de features
// ---------------------------------------------------------------------------

function resolveFeatureDir(root: string, fidOrPath: string): string {
  if (existsSync(fidOrPath)) {
    return fidOrPath;
  }
  return featureDir(root, fidOrPath);
}

function fidFromDir(fdir: string): string {
  const base = basename(fdir);
  const auto = /^F-\d+/.exec(base);
  if (auto !== null) {
    return auto[0];
  }
  const lastDash = base.lastIndexOf('-');
  if (lastDash > 0) {
    return base.slice(0, lastDash);
  }
  return base;
}

function assessViolations(criteria: CriteriaRow[]): Array<{ ac: string; reason: string }> {
  const violations: Array<{ ac: string; reason: string }> = [];
  for (const c of criteria) {
    const assessment = assessAc(c.description, c.acId);
    const reasons: string[] = [];
    if (assessment.vague) reasons.push('vago');
    if (!assessment.measurable) reasons.push('nao-mensuravel');
    if (reasons.length > 0) {
      violations.push({ ac: c.acId, reason: reasons.join(', ') });
    }
  }
  return violations;
}

export function loadFeature(root: string, fidOrPath: string): FeatureView {
  const fdir = resolveFeatureDir(root, fidOrPath);
  const fid = fidFromDir(fdir);
  const specMarkdown = readFileSync(join(fdir, 'spec.md'), 'utf8');
  const criteria = parseCriteria(parseTsv(readFileSync(join(fdir, 'criteria.reg'), 'utf8')));
  const assumptions = parseAssumptions(parseTsv(readFileSync(join(fdir, 'assumptions.reg'), 'utf8')));
  const phases = parsePhase(parseTsv(readFileSync(join(fdir, 'phase.tsv'), 'utf8')));
  const trace = parseTrace(parseTsv(readFileSync(join(fdir, 'trace.tsv'), 'utf8')));
  const total = criteria.length;
  const proven = trace.filter((t) => t.status === 'proven').length;
  const pct = total === 0 ? 0 : Math.round((proven / total) * 100);
  return {
    fid,
    fdir,
    specMarkdown,
    criteria: criteria.map((c) => ({ acId: c.acId, storyId: c.storyId, description: c.description })),
    acViolations: assessViolations(criteria),
    assumptionsOpen: assumptions.filter((a) => a.status === 'open' || a.status === 'aberto'),
    phases,
    strategy: resolveStrategy('feature'),
    total,
    proven,
    pct,
  };
}

export function saveFeature(root: string, fid: string, input: FeatureInput): FeatureView {
  const fdir = featureDir(root, fid);
  const criteria: CriteriaRow[] = input.criteria.map((c) => ({
    acId: c.acId,
    storyId: c.storyId,
    description: c.description,
    owner: 'T-SPEC',
  }));
  const assumptions: AssumptionRow[] = input.assumptions.map((a) => ({
    id: a.id,
    kind: a.kind,
    status: a.status,
    text: a.text,
  }));
  gateSpec({
    specMarkdown: input.specMarkdown,
    criteriaAcIds: criteria.map((c) => c.acId),
    assumptions,
  });
  writeFileSync(join(fdir, 'spec.md'), input.specMarkdown, 'utf8');
  writeFileSync(
    join(fdir, 'criteria.reg'),
    serializeTsv(criteria.map((c) => [c.acId, c.storyId, c.description, c.owner])),
    'utf8',
  );
  writeFileSync(
    join(fdir, 'assumptions.reg'),
    serializeTsv(assumptions.map((a) => [a.id, a.kind, a.status, a.text])),
    'utf8',
  );
  return loadFeature(root, fid);
}

// ---------------------------------------------------------------------------
// Saúde da spec (prova mecânica)
// ---------------------------------------------------------------------------

export function specHealth(
  root: string,
  fid: string,
  proofResults: Array<{ acId: string; ok: boolean }>,
): { total: number; proven: number; pct: number; perAc: Array<{ acId: string; proven: boolean }> } {
  const total = proofResults.length;
  const proven = proofResults.filter((r) => r.ok).length;
  const pct = total === 0 ? 0 : Math.round((proven / total) * 100);
  const perAc = proofResults.map((r) => ({ acId: r.acId, proven: r.ok }));
  return { total, proven, pct, perAc };
}
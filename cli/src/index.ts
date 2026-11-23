// specs CLI — implementação dos subcomandos (M0).
import { parseArgs } from 'node:util';
import { existsSync, mkdirSync, readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { execSync, spawnSync } from 'node:child_process';
import { join, resolve, basename } from 'node:path';
import { createServer } from 'node:http';
import type { Server } from 'node:http';
import { createHash } from 'node:crypto';
import { UI_HTML } from './ui.js';
import {
  requirePreviousDone,
  gateSpec,
  gateTests,
  gateDocs,
  gateReview,
  gateCommit,
  proof,
  parseTsv,
  parseCriteria,
  parseTrace,
  parseAssumptions,
  parsePhase,
  serializeTsv,
  detectSkipped,
  evaluateProof,
  scrubText,
  verifyNoSecretLeak,
  resolveStrategy,
  buildStallReport,
  decideEscalation,
  assessAc,
  consolidateQuestions,
  createFeature,
  loadFeature,
  saveFeature,
  specHealth,
  ensureProject,
  analyze,
  toRules,
} from '@specs/engine';
import type { Phase, PhaseStatus, AssumptionRow, CriteriaRow } from '@specs/shared';
import { SpecsClient, loadConfig, saveConfig } from './client.js';

export const VERSION = '0.1.0';

const SPEC_DIR = '.spec';
const FEATURES_DIR = `${SPEC_DIR}/features`;

// ---------------------------------------------------------------------------
// helpers
// ---------------------------------------------------------------------------

class UsageError extends Error {
  exitCode = 2;
}

class ExecError extends Error {
  exitCode = 1;
}

function findProjectRoot(start: string): string | null {
  let dir = resolve(start);
  while (true) {
    if (existsSync(join(dir, SPEC_DIR))) return dir;
    const parent = resolve(dir, '..');
    if (parent === dir) return null;
    dir = parent;
  }
}

function requireProject(): string {
  const root = findProjectRoot(process.cwd());
  if (!root) throw new ExecError('nenhum projeto .spec/ neste diretório ou ancestrais (rode: specs init)');
  return root;
}

function featureDir(root: string, q: string): string {
  const fd = join(root, FEATURES_DIR, q);
  if (existsSync(fd)) return fd;
  const base = q.replace(/\/$/, '');
  const entries = existsSync(join(root, FEATURES_DIR)) ? readdirSafe(join(root, FEATURES_DIR)) : [];
  for (const e of entries) {
    if (e === base || e.startsWith(`${base}-`)) return join(root, FEATURES_DIR, e);
  }
  throw new ExecError(`feature não encontrada: ${q}`);
}

function readdirSafe(dir: string): string[] {
  try {
    return readdirSync(dir);
  } catch {
    return [];
  }
}

function featureId(fdir: string): string {
  return basename(fdir);
}

function readRows(file: string): string[][] {
  if (!existsSync(file)) return [];
  return parseTsv(readFileSync(file, 'utf8'));
}

function readAssumptions(fdir: string): AssumptionRow[] {
  return parseAssumptions(readRows(join(fdir, 'assumptions.reg')));
}

function acIdsFromCriteria(fdir: string): string[] {
  return parseCriteria(readRows(join(fdir, 'criteria.reg'))).map((r) => r.acId);
}

function phaseStatus(fdir: string, phase: string): PhaseStatus {
  const rows = parsePhase(readRows(join(fdir, 'phase.tsv')));
  const row = rows.find((r) => r.phase === phase);
  return row?.status ?? 'pending';
}

function setPhase(fdir: string, phase: string, status: PhaseStatus): void {
  const file = join(fdir, 'phase.tsv');
  const rows = parsePhase(readRows(file));
  const existing = rows.find((r) => r.phase === phase);
  if (existing) existing.status = status;
  else rows.push({ phase: phase as Phase, status });
  writeFileSync(file, serializeTsv(rows.map((r) => [r.phase, r.status])));
}

// ---------------------------------------------------------------------------
// init
// ---------------------------------------------------------------------------

function cmdInit(noConstitution: boolean): void {
  if (existsSync(join(process.cwd(), SPEC_DIR))) {
    console.log('specs: .spec/ já existe — nada a criar');
    return;
  }
  mkdirSync(join(process.cwd(), FEATURES_DIR), { recursive: true });
  mkdirSync(join(process.cwd(), `${SPEC_DIR}/trees`), { recursive: true });
  mkdirSync(join(process.cwd(), `${SPEC_DIR}/locks`), { recursive: true });
  writeFileSync(join(process.cwd(), `${SPEC_DIR}/.gitignore`), 'trees/\nlocks/\n');
  if (noConstitution) {
    writeFileSync(join(process.cwd(), `${SPEC_DIR}/constitution.md`), '# Constituição do projeto\n\n> Vazio por opção (--no-constitution).\n');
  } else {
    writeFileSync(
      join(process.cwd(), `${SPEC_DIR}/constitution.md`),
      '# Constituição do projeto\n\n## C-CORE-001 — Sem credenciais no repositório\n- scan: grep -rnE --exclude-dir=.spec --exclude-dir=.git "(secret|password|token)[[:space:]]*[:=]" .\n\n## C-CORE-002 — Sem TODO sem-dono\n- scan: grep -rnE --exclude-dir=.spec --exclude-dir=.git "TODO|FIXME|XXX" .\n',
    );
  }
  writeFileSync(
    join(process.cwd(), `${SPEC_DIR}/lessons.md`),
    '# Lições aprendidas (com lastro)\n\n> Só entra lição ancorada em falha real.\n',
  );
  console.log('specs: projeto iniciado em .spec');
}

// ---------------------------------------------------------------------------
// new
// ---------------------------------------------------------------------------

function slugify(s: string): string {
  let out = s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-/, '')
    .replace(/-$/, '');
  if (!out) out = 'feature';
  return out;
}

function nextFeatureId(root: string): string {
  let max = 0;
  for (const e of readdirSafe(join(root, FEATURES_DIR))) {
    const m = /^F-(\d+)/.exec(e);
    if (m && Number(m[1]) > max) max = Number(m[1]);
  }
  return `F-${String(max + 1).padStart(3, '0')}`;
}

function idValid(id: string): boolean {
  if (!id) return false;
  if (/^-|-$/.test(id)) return false;
  if (/^\d/.test(id)) return false;
  if (/[^A-Za-z0-9_-]/.test(id)) return false;
  if (/^F-\d/.test(id)) return false;
  return true;
}

function cmdNew(root: string, args: string[]): void {
  const opts = parseArgs({ args, options: { id: { type: 'string' } }, allowPositionals: true });
  const nome = opts.positionals[0];
  if (!nome) throw new UsageError('use: specs new <nome da feature> [<slug>] [--id <id>]');
  const slug = opts.positionals[1] ?? slugify(nome);
  const customId = opts.values.id;
  if (customId !== undefined && !idValid(customId)) throw new UsageError(`id inválido: ${customId}`);
  const fid = customId ?? nextFeatureId(root);
  const fdir = join(root, FEATURES_DIR, `${fid}-${slug}`);
  if (existsSync(fdir)) throw new ExecError(`feature já existe: ${fdir}`);
  mkdirSync(join(fdir, 'tasks'), { recursive: true });
  writeFileSync(join(fdir, 'spec.md'), `# ${fid} — ${nome}\n\n## Histórias\n- U-001 — ...\n\n## Critérios\n- AC-001 — [U-001]\n`);
  writeFileSync(join(fdir, 'criteria.reg'), '#AC-id\tU-id\tdescricao\tT-id\n');
  writeFileSync(join(fdir, 'trace.tsv'), '#AC-id\tcomando-teste\tT-id\tstatus\tsha\tstrict\n');
  writeFileSync(join(fdir, 'assumptions.reg'), '#id\ttipo\tstatus\ttexto\n');
  writeFileSync(join(fdir, 'state.tsv'), '#T-id\tstatus\tbranch\tsha\n');
  writeFileSync(join(fdir, 'reviews.reg'), '#T-id\tstatus\treviewer\tsha\twhen\tauto\tdeep\tfixes\n');
  writeFileSync(join(fdir, 'phase.tsv'), '#fase\tstatus\nspec\tpending\ntests\tpending\nimplement\tpending\ndocs\tpending\nreview\tpending\ncommit\tpending\n');
  console.log(`specs: criada feature ${fid}-${slug} em ${fdir}`);
}

// ---------------------------------------------------------------------------
// status
// ---------------------------------------------------------------------------

function cmdStatus(root: string, f: string | undefined): void {
  const dirs = f
    ? [featureDir(root, f)]
    : readdirSafe(join(root, FEATURES_DIR)).map((e) => join(root, FEATURES_DIR, e));
  for (const fd of dirs) {
    const fid = featureId(fd);
    const phases = parsePhase(readRows(join(fd, 'phase.tsv')));
    console.log(`${fid}\t${phases.map((p) => `${p.phase}:${p.status}`).join(',')}`);
  }
}

// ---------------------------------------------------------------------------
// gate
// ---------------------------------------------------------------------------

function cmdGate(root: string, args: string[]): number {
  const f = args[0];
  if (!f) throw new UsageError('use: specs gate <f> [fase]');
  const fdir = featureDir(root, f);
  const fid = featureId(fdir);
  const fase = (args[1] ?? firstPending(fdir)) as Phase | undefined;
  if (!fase) {
    console.log(`#gate\t${fid}\ttodas-done`);
    return 0;
  }
  requirePreviousDone(fase, (p) => phaseStatus(fdir, p));
  let result: { ok: boolean; errors: string[] };
  switch (fase) {
    case 'spec':
      result = gateSpec({
        specMarkdown: readFileSync(join(fdir, 'spec.md'), 'utf8'),
        criteriaAcIds: acIdsFromCriteria(fdir),
        assumptions: readAssumptions(fdir),
      });
      break;
    case 'tests':
      result = gateTests(
        (ac) => readRows(join(fdir, 'trace.tsv')).some((r) => r[0] === ac && r[1]),
        acIdsFromCriteria(fdir),
      );
      break;
    case 'docs': {
      const docs = join(root, 'docs', 'features', `${fid}.md`);
      const content = existsSync(docs) ? readFileSync(docs, 'utf8') : '';
      result = gateDocs(acIdsFromCriteria(fdir), (ac) => content.includes(ac));
      break;
    }
    case 'review': {
      const rows = readRows(join(fdir, 'reviews.reg'));
      const deep = rows.find((r) => r[0] === 'T-SPEC')?.[6] ?? 'not-run';
      const constitutionOk = scanConstitution(root);
      result = gateReview(deep, constitutionOk);
      break;
    }
    case 'commit': {
      const rows = readRows(join(fdir, 'reviews.reg'));
      const approved = (rows.find((r) => r[0] === 'T-SPEC')?.[1] ?? '') === 'approved';
      result = gateCommit(approved);
      break;
    }
    default:
      throw new UsageError(`fase desconhecida: ${fase}`);
  }
  if (result.ok) {
    setPhase(fdir, fase, 'done');
    console.log(`#gate\t${fid}\t${fase}\tPASS`);
    return 0;
  }
  setPhase(fdir, fase, 'blocked');
  for (const e of result.errors) console.error(`specs: ${e}`);
  console.log(`#gate\t${fid}\t${fase}\tFAIL`);
  return 1;
}

function firstPending(fdir: string): Phase | undefined {
  for (const p of ['spec', 'tests', 'implement', 'docs', 'review', 'commit'] as Phase[]) {
    if (phaseStatus(fdir, p) !== 'done') return p;
  }
  return undefined;
}

// ---------------------------------------------------------------------------
// prove / proof
// ---------------------------------------------------------------------------

function cmdProve(root: string, args: string[]): void {
  const opts = parseArgs({ args, options: { strict: { type: 'boolean', default: false } }, allowPositionals: true });
  const [f, acId, command, tid] = opts.positionals;
  if (!f || !acId || !command || !tid) throw new UsageError('use: specs prove [--strict] <f> <AC-id> <comando> <T-id>');
  const fdir = featureDir(root, f);
  const traceFile = join(fdir, 'trace.tsv');
  const rows = readRows(traceFile);
  const sha = acId.trim();
  const strict = opts.values.strict ? '1' : '0';
  const existing = rows.findIndex((r) => r[0] === acId);
  const line = [acId, command, tid, 'proven', sha, strict];
  if (existing >= 0) rows[existing] = line;
  else rows.push(line);
  writeFileSync(traceFile, serializeTsv(rows));
  console.log(`specs: prova registrada para ${acId}`);
}

function cmdProof(root: string, f: string | undefined, strict: boolean): number {
  const dirs = f
    ? [featureDir(root, f)]
    : readdirSafe(join(root, FEATURES_DIR)).map((e) => join(root, FEATURES_DIR, e));
  let overall = true;
  for (const fd of dirs) {
    const trace = parseTrace(readRows(join(fd, 'trace.tsv')));
    for (const t of trace) {
      if (!t.testCommand) {
        console.log(`  FAIL ${t.acId} (sem comando de teste)`);
        overall = false;
        continue;
      }
      let exitCode = 0;
      let output = '';
      try {
        output = execSync(t.testCommand, { cwd: root, encoding: 'utf8', timeout: 300_000 });
      } catch (e) {
        const err = e as { status?: number; stdout?: string; stderr?: string };
        exitCode = err.status ?? 1;
        output = `${err.stdout ?? ''}\n${err.stderr ?? ''}`;
      }
      const verdict = evaluateProof(exitCode, output, { strict });
      console.log(`  ${verdict.ok ? 'PASS' : 'FAIL'} ${t.acId}${verdict.reason && verdict.reason !== 'ok' ? ` (${verdict.reason})` : ''}`);
      if (!verdict.ok) overall = false;
    }
  }
  console.log(`specs: PROVA VERDITO: ${overall ? 'PASS' : 'FAIL'}`);
  return overall ? 0 : 1;
}

// ---------------------------------------------------------------------------
// reconcile
// ---------------------------------------------------------------------------

function cmdReconcile(root: string, f: string | undefined): number {
  const dirs = f
    ? [featureDir(root, f)]
    : readdirSafe(join(root, FEATURES_DIR)).map((e) => join(root, FEATURES_DIR, e));
  let drift = false;
  for (const fd of dirs) {
    const fid = featureId(fd);
    const spec = readFileSync(join(fd, 'spec.md'), 'utf8');
    const specAcs = new Set(spec.match(/\bAC-\d+/g) ?? []);
    const regAcs = new Set(acIdsFromCriteria(fd));
    for (const ac of specAcs) if (!regAcs.has(ac)) { console.log(`specs: ${fid} — DRIFT: ${ac} citado na spec mas não registrado`); drift = true; }
    for (const ac of regAcs) if (!specAcs.has(ac)) { console.log(`specs: ${fid} — DRIFT: ${ac} registrado mas ausente da spec`); drift = true; }
  }
  console.log(`#verdict\treconcile\t${drift ? 'DRIFT' : 'PASS'}`);
  return drift ? 1 : 0;
}

// ---------------------------------------------------------------------------
// constitution
// ---------------------------------------------------------------------------

function scanConstitution(root: string): boolean {
  const file = join(root, `${SPEC_DIR}/constitution.md`);
  if (!existsSync(file)) return false;
  const lines = readFileSync(file, 'utf8').split('\n');
  let ok = true;
  for (const line of lines) {
    const m = /^\s*(?:-?\s*)?`?scan:\s*(.+)$/.exec(line.trim());
    if (!m) continue;
    const cmd = m[1]?.replace(/`/g, '').trim();
    if (!cmd) continue;
    const res = spawnSync(cmd, { cwd: root, encoding: 'utf8', shell: true });
    if (res.status === 127) {
      // comando não existe → não verificável
      ok = false;
    } else if ((res.stdout ?? '').trim() !== '') {
      // saída não-vazia → violação
      ok = false;
    }
  }
  return ok;
}

function cmdConstitution(root: string, args: string[]): number {
  const sub = args[0] ?? 'scan';
  if (sub !== 'scan') throw new UsageError('use: specs constitution [scan]');
  const ok = scanConstitution(root);
  console.log(`specs: constituição ${ok ? 'respeitada (exit 0)' : 'VIOLADA (exit 1)'}`);
  return ok ? 0 : 1;
}

function cmdRecon(root: string, deep: boolean): number | Promise<number> {
  const profile = analyze(root);
  const rules = toRules(profile);
  console.log('hypothesis\t' + String(profile.hypothesis));
  console.log('stack\t' + profile.stack.join(','));
  console.log('test\t' + (profile.testCommand ?? '-'));
  console.log('lint\t' + (profile.lintCommand ?? '-'));
  console.log('structure\t' + profile.structure.join(','));
  console.log('git\t' + String(profile.gitRepo));
  console.log('#rules');
  for (const r of rules.rules) console.log('- ' + r);
  if (!deep) return 0;
  return runDeepRecon(root, profile);
}

async function runDeepRecon(
  root: string,
  profile: ReturnType<typeof analyze>,
): Promise<number> {
  const { ReconPipeline, defaultModelClientFactory, AGENTS } = await import('@specs/engine');
  const specreadFile = join(root, `${SPEC_DIR}/.specread`);
  const specread = existsSync(specreadFile) ? readFileSync(specreadFile, 'utf8').split('\n').filter((l) => l && !l.startsWith('#')).map((l) => l.trim()) : [];
  const client = defaultModelClientFactory(process.env.SPECS_LLM_KEY ?? '');
  const pipe = new ReconPipeline(client);
  const result = await pipe.run({
    projectRoot: root,
    tree: profile.structure,
    configKeys: {},
    commands: { test: profile.testCommand, lint: profile.lintCommand },
    specread,
  });
  for (const s of result.sections) {
    console.log(`#${s.agent}`);
    console.log(s.text);
  }
  return 0;
}

// ---------------------------------------------------------------------------
// phase / review / commit / lesson
// ---------------------------------------------------------------------------

function cmdPhase(root: string, args: string[]): number {
  const f = args[0];
  if (!f) throw new UsageError('use: specs phase <f> [fase [status]]');
  const fdir = featureDir(root, f);
  const fase = args[1] as Phase | undefined;
  if (fase === undefined) {
    const rows = parsePhase(readRows(join(fdir, 'phase.tsv')));
    for (const r of rows) console.log(`${r.phase}\t${r.status}`);
    return 0;
  }
  const status = (args[2] ?? 'in_progress') as PhaseStatus;
  if (!['pending', 'in_progress', 'done', 'blocked'].includes(status)) {
    throw new UsageError(`status inválido: ${status}`);
  }
  setPhase(fdir, fase, status);
  console.log(`specs: fase ${fase} marcada como ${status}`);
  return 0;
}

function cmdReview(root: string, args: string[]): number {
  const opts = parseArgs({ args, options: { deep: { type: 'string' }, approve: { type: 'boolean', default: false }, reject: { type: 'boolean', default: false } }, allowPositionals: true });
  const [f, tid] = opts.positionals;
  if (!f || !tid) throw new UsageError('use: specs review <f> <T-id> [--deep=<verdict>] [--approve|--reject]');
  const fdir = featureDir(root, f);
  const reviewsFile = join(fdir, 'reviews.reg');
  const rows = readRows(reviewsFile);
  const existing = rows.findIndex((r) => r[0] === tid);
  const deep = opts.values.deep ?? 'not-run';
  const status = opts.values.approve ? 'approved' : opts.values.reject ? 'rejected' : (existing >= 0 ? rows[existing]?.[1] ?? 'open' : 'open');
  const when = new Date().toISOString();
  const line = [tid, status, 'human', '', when, 'not-run', deep, '0'];
  if (existing >= 0) rows[existing] = line;
  else rows.push(line);
  writeFileSync(reviewsFile, serializeTsv(rows));
  console.log(`#review\t${tid}\t${status}\tdeep=${deep}`);
  return 0;
}

function cmdCommit(root: string, args: string[]): number {
  const f = args[0];
  if (!f) throw new UsageError('use: specs commit <f> [--approve]');
  const fdir = featureDir(root, f);
  const fid = featureId(fdir);
  const rows = readRows(join(fdir, 'reviews.reg'));
  const approved = (rows.find((r) => r[0] === 'T-SPEC')?.[1] ?? '') === 'approved';
  const commitGate = gateCommit(approved);
  if (!commitGate.ok) {
    for (const e of commitGate.errors) console.error(`specs: ${e}`);
    return 1;
  }
  const title = readFileSync(join(fdir, 'spec.md'), 'utf8').split('\n')[0]?.replace(/^#\s*/, '') ?? fid;
  try {
    execSync('git add -A', { cwd: root, encoding: 'utf8' });
    execSync(`git commit -m ${JSON.stringify(`spec: ${fid} - ${title}`)}`, { cwd: root, encoding: 'utf8' });
  } catch (e) {
    console.error(`specs: falha no commit: ${String(e)}`);
    return 1;
  }
  console.log(`#commit\t${fid}\tok`);
  return 0;
}

function cmdLesson(root: string, args: string[]): number {
  const sub = args[0];
  const file = args[1];
  if (!file) throw new UsageError('use: specs lesson <arquivo> | add <arquivo>');
  const content = existsSync(file) ? readFileSync(file, 'utf8') : '';
  if (!/^-\s*Ancora:/im.test(content)) {
    console.error('specs: lição sem âncora — recusada (exit 2)');
    return 2;
  }
  if (sub !== 'add') {
    console.log(content);
    return 0;
  }
  const lessonsFile = join(root, `${SPEC_DIR}/lessons.md`);
  const existing = existsSync(lessonsFile) ? readFileSync(lessonsFile, 'utf8') : '';
  const max = Math.max(0, ...Array.from(existing.matchAll(/L-(\d+)/g), (m) => Number(m[1])));
  const id = `L-${String(max + 1).padStart(4, '0')}`;
  const add = `\n## ${id}\n${content.replace(/^## .*\n/, '').trimEnd()}\n`;
  writeFileSync(lessonsFile, existing + add);
  console.log(`specs: lição ${id} anexada`);
  return 0;
}

// ---------------------------------------------------------------------------
// serve (web UI local placeholder)
// ---------------------------------------------------------------------------

function cmdServe(root: string, port: number): Server {
  const server = createServer(async (req, res) => {
    const url = new URL(req.url ?? '/', 'http://specs.local');
    const parts = url.pathname.split('/').filter(Boolean);

    if (req.method === 'GET' && url.pathname === '/health') {
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: true, version: VERSION }));
      return;
    }

    if (req.method === 'GET' && url.pathname === '/features') {
      const entries = readdirSync(join(root, FEATURES_DIR)).filter((e) => e !== 'README.md');
      const list = entries.map((e) => {
        const m = /^F-\d+/.exec(e);
        const fid = m?.[0] ?? e.slice(0, e.lastIndexOf('-'));
        const total = acIdsFromCriteria(join(root, FEATURES_DIR, e)).length;
        return { id: fid, dir: e, total, proven: 0, pct: 0 };
      });
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify(list));
      return;
    }

    if (req.method === 'GET' && parts[0] === 'features' && parts[1] && parts[2] === 'health') {
      try {
        const h = specHealth(root, parts[1] as string, []);
        res.writeHead(200, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ total: h.total, proven: h.proven, pct: h.pct }));
        return;
      } catch {
        res.writeHead(404, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ ok: false, reason: 'not-found' }));
        return;
      }
    }

    if (req.method === 'GET' && parts[0] === 'features' && parts[1]) {
      try {
        const view = loadFeature(root, parts[1] as string);
        res.writeHead(200, { 'content-type': 'application/json' });
        res.end(JSON.stringify(view));
        return;
      } catch (err) {
        res.writeHead(404, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ ok: false, reason: 'not-found', detail: String(err) }));
        return;
      }
    }

    if (req.method === 'POST' && parts[0] === 'features' && parts[1]) {
      let body = '';
      for await (const chunk of req) body += chunk.toString();
      const data = JSON.parse(body || '{}') as {
        specMarkdown?: string;
        criteria?: CriteriaRow[];
        assumptions?: AssumptionRow[];
      };
      try {
        const view = saveFeature(root, parts[1] as string, {
          specMarkdown: data.specMarkdown ?? '',
          criteria: data.criteria ?? [],
          assumptions: data.assumptions ?? [],
        });
        res.writeHead(200, { 'content-type': 'application/json' });
        res.end(JSON.stringify(view));
        return;
      } catch (err) {
        res.writeHead(404, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ ok: false, reason: 'not-found', detail: String(err) }));
        return;
      }
    }

    if (req.method === 'POST' && url.pathname === '/features') {
      let body = '';
      for await (const chunk of req) body += chunk.toString();
      const data = JSON.parse(body || '{}') as {
        name?: string;
        slug?: string;
        id?: string;
        specMarkdown?: string;
        criteria?: CriteriaRow[];
        assumptions?: AssumptionRow[];
      };
      if (!data.name) {
        res.writeHead(400, { 'content-type': 'application/json' });
        res.end(JSON.stringify({ ok: false, reason: 'name obrigatório' }));
        return;
      }
      const fid = createFeature(root, data.name, { slug: data.slug, id: data.id });
      if (data.specMarkdown || data.criteria || data.assumptions) {
        saveFeature(root, fid, {
          specMarkdown: data.specMarkdown ?? '',
          criteria: data.criteria ?? [],
          assumptions: data.assumptions ?? [],
        });
      }
      res.writeHead(201, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: true, id: fid }));
      return;
    }

    if (req.method === 'GET' && url.pathname === '/') {
      res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
      res.end(UI_HTML);
      return;
    }

    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ ok: false, reason: 'not-found' }));
  });
  server.listen(port);
  return server;
}

// ---------------------------------------------------------------------------
// remote (modo autenticado na API)
// ---------------------------------------------------------------------------

async function cmdLogin(args: string[]): Promise<number> {
  const opts = parseArgs({ args, options: { api: { type: 'string' } }, allowPositionals: true });
  const email = opts.positionals[0];
  const password = opts.positionals[1];
  if (!email || !password) throw new UsageError('use: specs login <email> <password> [--api <url>]');
  try {
    const cfg = loadConfig();
    if (opts.values.api) cfg.baseUrl = opts.values.api;
    const client = new SpecsClient(cfg);
    await client.login(email, password);
    saveConfig(cfg);
    console.log('#login ok');
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteOrgs(client: SpecsClient): Promise<number> {
  try {
    const me = await client.me();
    for (const m of me.memberships ?? []) {
      const view = await client.org(m.orgId);
      const name = view.org?.name ?? m.orgId;
      console.log(`${m.orgId}\t${name}\t${view.projects.length}`);
    }
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteFeatures(client: SpecsClient, projectId: string): Promise<number> {
  try {
    const list = await client.features(projectId);
    for (const f of list) console.log(`${f.fid}\t${f.title ?? ''}\t${f.status ?? ''}\t${f.kind ?? ''}`);
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteCreate(client: SpecsClient, projectId: string, title: string): Promise<number> {
  try {
    const f = await client.createFeature(projectId, title);
    console.log(`${f.fid}\t${f.id ?? ''}`);
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteStart(client: SpecsClient, featureId: string): Promise<number> {
  try {
    await client.start(featureId);
    console.log('#start ok');
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteApprove(client: SpecsClient, featureId: string): Promise<number> {
  try {
    await client.approve(featureId);
    console.log('#approve ok');
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteBuildOk(client: SpecsClient, featureId: string): Promise<number> {
  try {
    await client.buildOk(featureId);
    console.log('#build-ok ok');
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteDeliver(client: SpecsClient, featureId: string, sha: string): Promise<number> {
  try {
    await client.deliver(featureId, sha);
    console.log('#deliver ok');
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

async function remoteNotify(client: SpecsClient): Promise<number> {
  try {
    const list = await client.notifications();
    for (const n of list) console.log(n.message ?? n.type ?? '');
    return 0;
  } catch (e) {
    console.error(`specs: ${(e as Error).message}`);
    return 1;
  }
}

function cmdRemote(args: string[]): Promise<number> {
  const sub = args[0];
  const client = new SpecsClient(loadConfig());
  switch (sub) {
    case 'orgs':
      return remoteOrgs(client);
    case 'features': {
      const projectId = args[1];
      if (!projectId) throw new UsageError('use: specs remote features <projectId>');
      return remoteFeatures(client, projectId);
    }
    case 'create': {
      const projectId = args[1];
      const title = args[2];
      if (!projectId || !title) throw new UsageError('use: specs remote create <projectId> <title>');
      return remoteCreate(client, projectId, title);
    }
    case 'start': {
      const featureId = args[1];
      if (!featureId) throw new UsageError('use: specs remote start <featureId>');
      return remoteStart(client, featureId);
    }
    case 'approve': {
      const featureId = args[1];
      if (!featureId) throw new UsageError('use: specs remote approve <featureId>');
      return remoteApprove(client, featureId);
    }
    case 'build-ok': {
      const featureId = args[1];
      if (!featureId) throw new UsageError('use: specs remote build-ok <featureId>');
      return remoteBuildOk(client, featureId);
    }
    case 'deliver': {
      const featureId = args[1];
      const sha = args[2];
      if (!featureId || !sha) throw new UsageError('use: specs remote deliver <featureId> <sha>');
      return remoteDeliver(client, featureId, sha);
    }
    case 'notify':
      return remoteNotify(client);
    default:
      throw new UsageError('use: specs remote orgs|features|create|start|approve|build-ok|deliver|notify');
  }
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------

export function specsMain(argv: string[]): number | Promise<number> {
  try {
    const [cmd, ...rest] = argv;
    switch (cmd) {
      case undefined:
      case 'help':
      case '--help':
      case '-h':
        console.log('specs — CLI (M0). Subcomandos: version, init, new, status, phase, gate, prove, proof, review, commit, lesson, reconcile, constitution, recon, serve');
        return 0;
      case 'version':
      case '-V':
        console.log(`specs ${VERSION}`);
        return 0;
      case 'init':
        cmdInit(rest.includes('--no-constitution'));
        return 0;
      case 'new':
        cmdNew(requireProject(), rest);
        return 0;
      case 'status':
        cmdStatus(requireProject(), rest[0]);
        return 0;
      case 'gate':
        return cmdGate(requireProject(), rest);
      case 'prove': {
        const root = requireProject();
        const [f, acId, command, tid] = rest.filter((a) => !a.startsWith('--'));
        cmdProve(root, [f ?? '', acId ?? '', command ?? '', tid ?? '']);
        return 0;
      }
      case 'proof': {
        const root = requireProject();
        const f = rest.find((a) => !a.startsWith('--'));
        const strict = rest.includes('--strict');
        return cmdProof(root, f, strict);
      }
      case 'reconcile':
        return cmdReconcile(requireProject(), rest[0]);
      case 'constitution':
        return cmdConstitution(requireProject(), rest);
      case 'recon':
        return cmdRecon(requireProject(), rest.includes('--deep'));
      case 'phase':
        return cmdPhase(requireProject(), rest);
      case 'review':
        return cmdReview(requireProject(), rest);
      case 'commit':
        return cmdCommit(requireProject(), rest);
      case 'lesson':
        return cmdLesson(requireProject(), rest);
      case 'login':
        return cmdLogin(rest);
      case 'remote':
        return cmdRemote(rest);
      case 'serve': {
        const root = requireProject();
        const opts = parseArgs({ args: rest, options: { port: { type: 'string', default: '7373' } }, allowPositionals: true });
        const port = Number(opts.values.port ?? '7373');
        const srv = cmdServe(root, port);
        console.log(`specs: web UI em http://localhost:${port}`);
        const keepAlive = (): void => { /* mantém o processo vivo */ };
        keepAlive();
        return 0;
      }
      default:
        throw new UsageError(`comando desconhecido: ${cmd}`);
    }
  } catch (e) {
    const err = e as { message?: string; exitCode?: number };
    console.error(`specs: ${err.message ?? String(e)}`);
    return err.exitCode ?? 1;
  }
}

export { detectSkipped, evaluateProof, scrubText, verifyNoSecretLeak, buildStallReport, decideEscalation, assessAc, consolidateQuestions, resolveStrategy };
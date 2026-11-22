import { describe, it, expect, afterEach } from 'vitest';
import { mkdtempSync, rmSync, existsSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
  ensureProject,
  slugify,
  nextFeatureId,
  createFeature,
  saveFeature,
  loadFeature,
  specHealth,
  ProjectError,
} from '../src/project.js';

const dirs: string[] = [];

function root(): string {
  const d = mkdtempSync(join(tmpdir(), 'specs-proj-'));
  dirs.push(d);
  ensureProject(d);
  return d;
}

afterEach(() => {
  for (const d of dirs.splice(0)) rmSync(d, { recursive: true, force: true });
});

describe('slugify', () => {
  it('normaliza espaços e acentos', () => {
    expect(slugify('Inscrição de alunos')).toBe('inscricao-de-alunos');
    expect(slugify('  Foo  Bar  ')).toBe('foo-bar');
  });
  it('retorna feature quando vazio', () => {
    expect(slugify('!!!')).toBe('feature');
  });
});

describe('createFeature', () => {
  it('gera F-001 sequencial', () => {
    const r = root();
    expect(createFeature(r, 'A')).toBe('F-001');
    expect(createFeature(r, 'B')).toBe('F-002');
  });

  it('aceita id custom e rejeita inválido', () => {
    const r = root();
    expect(createFeature(r, 'X', { id: 'FIX-123' })).toBe('FIX-123');
    expect(() => createFeature(r, 'Y', { id: '123bad' })).toThrow(ProjectError);
    expect(() => createFeature(r, 'Z', { id: 'F-001' })).toThrow(ProjectError);
  });

  it('rejeita duplicata (mesmo id custom)', () => {
    const r = root();
    createFeature(r, 'X', { id: 'FIX-1' });
    expect(() => createFeature(r, 'Y', { id: 'FIX-1' })).toThrow(ProjectError);
  });
});

describe('saveFeature/loadFeature', () => {
  it('grava e lê; AC vago gera violação', () => {
    const r = root();
    const fid = createFeature(r, 'Login');
    const view = saveFeature(r, fid, {
      specMarkdown: '# Login',
      criteria: [
        { acId: 'AC-001', storyId: 'U-001', description: 'login bonito' },
        { acId: 'AC-002', storyId: 'U-001', description: 'login retorna erro quando credencial inválida' },
      ],
      assumptions: [{ id: 'A-001', kind: 'A', status: 'confirmed', text: 'autenticado' }],
    });
    expect(view.acViolations.some((v) => v.ac === 'AC-001')).toBe(true);
    expect(view.acViolations.some((v) => v.ac === 'AC-002')).toBe(false);
    const loaded = loadFeature(r, fid);
    expect(loaded.specMarkdown).toContain('# Login');
    const desc = loaded.criteria.find((c) => c.acId === 'AC-001')?.description;
    expect(desc).toBe('login bonito');
  });

  it('assumptions abertas aparecem em assumptionsOpen', () => {
    const r = root();
    const fid = createFeature(r, 'X');
    const view = saveFeature(r, fid, {
      specMarkdown: '# X',
      criteria: [{ acId: 'AC-001', storyId: 'U-001', description: 'valida entrada inválida e retorna erro' }],
      assumptions: [{ id: 'Q-001', kind: 'Q', status: 'open', text: 'qual formato?' }],
    });
    expect(view.assumptionsOpen.length).toBe(1);
  });
});

describe('specHealth', () => {
  it('calcula total/proven/pct/perAc', () => {
    const r = root();
    const fid = createFeature(r, 'Y');
    const h = specHealth(r, fid, [
      { acId: 'AC-001', ok: true },
      { acId: 'AC-002', ok: false },
      { acId: 'AC-003', ok: true },
    ]);
    expect(h.total).toBe(3);
    expect(h.proven).toBe(2);
    expect(h.pct).toBe(67);
    expect(h.perAc.find((x) => x.acId === 'AC-002')?.proven).toBe(false);
  });

  it('vazio → pct 0', () => {
    const r = root();
    const fid = createFeature(r, 'Z');
    expect(specHealth(r, fid, []).pct).toBe(0);
  });
});
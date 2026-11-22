import { describe, it, expect, afterEach } from 'vitest';
import { mkdtempSync, rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import {
  analyze,
  detectStack,
  detectTestCommand,
  detectLintCommand,
  scanStructure,
  toRules,
  type ProjectProfile,
} from '../src/recon.js';

const dirs: string[] = [];

function tempDir(): string {
  const d = mkdtempSync(join(tmpdir(), 'recon-'));
  dirs.push(d);
  return d;
}

afterEach(() => {
  for (const d of dirs.splice(0)) rmSync(d, { recursive: true, force: true });
});

describe('detectStack', () => {
  it('detecta node a partir de package.json', () => {
    expect(detectStack(['package.json', 'src'])).toEqual(['node']);
  });

  it('detecta go a partir de go.mod', () => {
    expect(detectStack(['go.mod', 'main.go'])).toEqual(['go']);
  });

  it('detecta python por pyproject.toml ou requirements*.txt', () => {
    expect(detectStack(['pyproject.toml'])).toEqual(['python']);
    expect(detectStack(['requirements-dev.txt'])).toEqual(['python']);
  });

  it('vazio para lista sem sinais', () => {
    expect(detectStack(['README.md', 'LICENSE'])).toEqual([]);
  });
});

describe('detectTestCommand', () => {
  it('lê scripts.test do package.json', () => {
    const root = tempDir();
    writeFileSync(join(root, 'package.json'), JSON.stringify({ scripts: { test: 'vitest run' } }));
    expect(detectTestCommand(root, ['package.json'])).toBe('vitest run');
  });

  it('retorna undefined sem package.json', () => {
    const root = tempDir();
    expect(detectTestCommand(root, [])).toBeUndefined();
  });

  it('redacta valores de secret em KEY=value', () => {
    const root = tempDir();
    writeFileSync(
      join(root, 'package.json'),
      JSON.stringify({ scripts: { test: 'TOKEN=xxx vitest run' } }),
    );
    const cmd = detectTestCommand(root, ['package.json']);
    expect(cmd).toBeDefined();
    expect(cmd).not.toContain('xxx');
  });
});

describe('detectLintCommand', () => {
  it('lê scripts.lint e fallback para typecheck', () => {
    expect(detectLintCommand(['package.json'], { scripts: { lint: 'eslint' } })).toBe('eslint');
    expect(detectLintCommand(['package.json'], { scripts: { typecheck: 'tsc --noEmit' } })).toBe(
      'tsc --noEmit',
    );
  });

  it('retorna undefined sem package.json', () => {
    expect(detectLintCommand([], { scripts: { lint: 'eslint' } })).toBeUndefined();
  });
});

describe('scanStructure', () => {
  it('retorna subpastas de topo limitado a 20', () => {
    const root = tempDir();
    for (let i = 0; i < 25; i++) {
      mkdirSync(join(root, `dir-${String(i).padStart(2, '0')}`));
    }
    const structure = scanStructure(root, []);
    expect(structure.length).toBe(20);
    expect(structure).toContain('dir-00');
  });

  it('inclui subpastas de src/', () => {
    const root = tempDir();
    mkdirSync(join(root, 'src'));
    mkdirSync(join(root, 'src', 'components'));
    mkdirSync(join(root, 'src', 'lib'));
    const structure = scanStructure(root, []);
    expect(structure).toContain('src/components');
    expect(structure).toContain('src/lib');
  });
});

describe('analyze', () => {
  it('produz perfil completo de hipótese', () => {
    const root = tempDir();
    mkdirSync(join(root, 'src'));
    mkdirSync(join(root, '.git'));
    writeFileSync(
      join(root, 'package.json'),
      JSON.stringify({ scripts: { test: 'vitest run', lint: 'eslint' } }),
    );
    const profile = analyze(root);
    expect(profile.stack).toEqual(['node']);
    expect(profile.testCommand).toBe('vitest run');
    expect(profile.lintCommand).toBe('eslint');
    expect(profile.structure).toContain('src');
    expect(profile.hasSpecDir).toBe(false);
    expect(profile.gitRepo).toBe(true);
    expect(profile.hypothesis).toBe(true);
  });

  it('detecta .spec e não lê segredos', () => {
    const root = tempDir();
    mkdirSync(join(root, '.spec'));
    writeFileSync(join(root, '.env'), 'TOKEN=supersecreto');
    writeFileSync(join(root, 'server.key'), 'chave privada');
    const profile = analyze(root);
    expect(profile.hasSpecDir).toBe(true);
    expect(profile.stack).toEqual([]);
    expect(profile.testCommand).toBeUndefined();
  });
});

describe('toRules', () => {
  it('deriva regras de teste, lint, estrutura e specread', () => {
    const profile: ProjectProfile = {
      stack: ['node'],
      testCommand: 'vitest run',
      lintCommand: 'eslint',
      structure: ['src', 'test'],
      hasSpecDir: true,
      gitRepo: true,
      hypothesis: true,
    };
    const { rules } = toRules(profile);
    expect(rules).toContain("testes: rodar 'vitest run'");
    expect(rules).toContain("lint: rodar 'eslint'");
    expect(rules).toContain('estrutura: manter src');
    expect(rules).toContain('specread: somente leitura de arquivos listados');
  });

  it('omite regras ausentes', () => {
    const profile: ProjectProfile = {
      stack: [],
      structure: [],
      hasSpecDir: false,
      gitRepo: false,
      hypothesis: true,
    };
    const { rules } = toRules(profile);
    expect(rules.some((r) => r.startsWith('testes:'))).toBe(false);
    expect(rules.some((r) => r.startsWith('lint:'))).toBe(false);
    expect(rules.some((r) => r.startsWith('estrutura:'))).toBe(false);
  });
});
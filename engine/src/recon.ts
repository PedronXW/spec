import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

// ---------------------------------------------------------------------------
// Recon inicial de projeto — determinístico, sem LLM, só estrutura e config
// ---------------------------------------------------------------------------

export interface ProjectProfile {
  stack: string[];
  testCommand?: string;
  lintCommand?: string;
  structure: string[];
  hasSpecDir: boolean;
  gitRepo: boolean;
  hypothesis: true;
}

export interface ReconRules {
  rules: string[];
}

export class ReconError extends Error {
  override readonly name = 'ReconError';

  constructor(message: string) {
    super(message);
  }
}

function isSensitiveEntry(name: string): boolean {
  if (name === 'secrets') return true;
  if (name === '.env' || name.startsWith('.env.')) return true;
  if (name.endsWith('.key') || name.endsWith('.pem')) return true;
  return false;
}

function redactCommand(command: string): string {
  return command.replace(/([A-Za-z_][A-Za-z0-9_]*=)(\S+)/g, '$1');
}

export function detectStack(files: string[]): string[] {
  const stack: string[] = [];
  const names = new Set(files);
  if (names.has('package.json')) stack.push('node');
  if (names.has('pyproject.toml') || files.some((f) => /^requirements[^/]*\.txt$/.test(f))) {
    stack.push('python');
  }
  if (names.has('Cargo.toml')) stack.push('rust');
  if (names.has('go.mod')) stack.push('go');
  if (names.has('Gemfile')) stack.push('ruby');
  if (files.some((f) => f.endsWith('.csproj'))) stack.push('dotnet');
  if (names.has('composer.json')) stack.push('php');
  if (names.has('pom.xml')) stack.push('java');
  return stack;
}

function readPackageJson(
  root: string,
  files: string[],
): { scripts?: Record<string, string> | undefined } | undefined {
  if (!files.includes('package.json')) return undefined;
  try {
    return JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')) as {
      scripts?: Record<string, string> | undefined;
    };
  } catch {
    return undefined;
  }
}

export function detectTestCommand(root: string, files: string[]): string | undefined {
  if (!files.includes('package.json')) return undefined;
  let content: string;
  try {
    content = readFileSync(join(root, 'package.json'), 'utf8');
  } catch {
    return undefined;
  }
  let scripts: Record<string, string> | undefined;
  try {
    scripts = (JSON.parse(content) as { scripts?: Record<string, string> }).scripts;
  } catch {
    return undefined;
  }
  const raw = scripts?.test;
  if (raw === undefined || raw.trim() === '') return undefined;
  return redactCommand(raw);
}

export function detectLintCommand(
  files: string[],
  packageJson?: { scripts?: Record<string, string> | undefined },
): string | undefined {
  if (!files.includes('package.json')) return undefined;
  const scripts = packageJson?.scripts;
  const raw = scripts?.lint ?? scripts?.typecheck;
  if (raw === undefined || raw.trim() === '') return undefined;
  return redactCommand(raw);
}

export function scanStructure(root: string, dirs: string[]): string[] {
  const found = new Set<string>();
  for (const name of readdirSync(root, { withFileTypes: true })) {
    if (name.isDirectory()) found.add(name.name);
  }
  for (const name of dirs) {
    try {
      if (statSync(join(root, name)).isDirectory()) found.add(name);
    } catch {
      // entrada não existe — ignora
    }
  }
  const srcDir = join(root, 'src');
  if (existsSync(srcDir)) {
    for (const name of readdirSync(srcDir, { withFileTypes: true })) {
      if (name.isDirectory()) found.add(`src/${name.name}`);
    }
  }
  return [...found].slice(0, 20);
}

export function analyze(root: string): ProjectProfile {
  let entries: string[];
  try {
    entries = readdirSync(root);
  } catch (error) {
    throw new ReconError(`não foi possível ler o diretório raiz: ${root} (${String(error)})`);
  }
  const files = entries.filter((name) => !isSensitiveEntry(name));
  const packageJson = readPackageJson(root, files);
  return {
    stack: detectStack(files),
    testCommand: detectTestCommand(root, files),
    lintCommand: detectLintCommand(files, packageJson),
    structure: scanStructure(root, files),
    hasSpecDir: files.includes('.spec'),
    gitRepo: files.includes('.git'),
    hypothesis: true,
  };
}

export function toRules(profile: ProjectProfile): ReconRules {
  const rules: string[] = [];
  if (profile.testCommand !== undefined) {
    rules.push(`testes: rodar '${profile.testCommand}'`);
  }
  if (profile.lintCommand !== undefined) {
    rules.push(`lint: rodar '${profile.lintCommand}'`);
  }
  const firstDir = profile.structure[0];
  if (firstDir !== undefined) {
    rules.push(`estrutura: manter ${firstDir}`);
  }
  rules.push('specread: somente leitura de arquivos listados');
  return { rules };
}
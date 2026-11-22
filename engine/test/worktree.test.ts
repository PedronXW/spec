import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { branchName, createWorktree, removeWorktree, isCleanGitTree, WorktreeError } from '../src/worktree.js';

function gitAvailable(): boolean {
  try {
    execFileSync('git', ['--version'], { shell: false });
    return true;
  } catch {
    return false;
  }
}

function makeRepo(): string {
  const dir = mkdtempSync(join(tmpdir(), 'specs-wt-'));
  execFileSync('git', ['init', '-q'], { cwd: dir, shell: false });
  execFileSync('git', ['config', 'user.email', 'test@example.com'], { cwd: dir, shell: false });
  execFileSync('git', ['config', 'user.name', 'test'], { cwd: dir, shell: false });
  execFileSync('git', ['commit', '--allow-empty', '-qm', 'init'], { cwd: dir, shell: false });
  return dir;
}

describe('branchName', () => {
  it('gera spec/<featureId>', () => {
    expect(branchName('F-001')).toBe('spec/F-001');
  });
});

describe('worktree (git real)', () => {
  const run = gitAvailable() ? describe : describe.skip;

  run('createWorktree/removeWorktree/isCleanGitTree', () => {
    let repo: string;
    let trees: string;

    beforeEach(() => {
      repo = makeRepo();
      trees = mkdtempSync(join(tmpdir(), 'specs-trees-'));
    });

    afterEach(() => {
      rmSync(repo, { recursive: true, force: true });
      rmSync(trees, { recursive: true, force: true });
    });

    it('cria worktree e isCleanGitTree é true', async () => {
      const path = await createWorktree({ repoRoot: repo, treesDir: trees, featureId: 'F-001' });
      expect(path).toBe(join(trees, 'F-001'));
      expect(await isCleanGitTree(path)).toBe(true);
    });

    it('remove worktree', async () => {
      await createWorktree({ repoRoot: repo, treesDir: trees, featureId: 'F-001' });
      await removeWorktree({ repoRoot: repo, treesDir: trees, featureId: 'F-001' });
      const { existsSync } = await import('node:fs');
      expect(existsSync(join(trees, 'F-001'))).toBe(false);
    });

    it('removeWorktree tolera ausência', async () => {
      await expect(removeWorktree({ repoRoot: repo, treesDir: trees, featureId: 'NOPE' })).resolves.toBeUndefined();
    });

    it('lança WorktreeError ao criar worktree duplicada', async () => {
      await createWorktree({ repoRoot: repo, treesDir: trees, featureId: 'F-001' });
      await expect(createWorktree({ repoRoot: repo, treesDir: trees, featureId: 'F-001' })).rejects.toThrow(
        WorktreeError,
      );
    });
  });
});
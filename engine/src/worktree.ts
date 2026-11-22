import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { join } from 'node:path';
import { existsSync } from 'node:fs';

// ---------------------------------------------------------------------------
// Worktree management — operações git em worktrees de features
// ---------------------------------------------------------------------------

export class WorktreeError extends Error {
  override readonly name = 'WorktreeError';
  constructor(message: string) {
    super(message);
  }
}

const execFileAsync = promisify(execFile);

export function branchName(featureId: string): string {
  return `spec/${featureId}`;
}

export async function createWorktree(opts: {
  repoRoot: string;
  treesDir: string;
  featureId: string;
}): Promise<string> {
  const dir = join(opts.treesDir, opts.featureId);
  try {
    await execFileAsync('git', ['-C', opts.repoRoot, 'worktree', 'add', dir, '-b', branchName(opts.featureId)], {
      shell: false,
    });
    return dir;
  } catch (err) {
    throw new WorktreeError(`falha ao criar worktree para ${opts.featureId}: ${String(err)}`);
  }
}

export async function removeWorktree(opts: {
  repoRoot: string;
  treesDir: string;
  featureId: string;
}): Promise<void> {
  const dir = join(opts.treesDir, opts.featureId);
  if (!existsSync(dir)) {
    return; // tolera ausência
  }
  try {
    await execFileAsync('git', ['-C', opts.repoRoot, 'worktree', 'remove', '--force', dir], { shell: false });
  } catch (err) {
    throw new WorktreeError(`falha ao remover worktree ${opts.featureId}: ${String(err)}`);
  }
}

export async function isCleanGitTree(dir: string): Promise<boolean> {
  try {
    const { stdout } = await execFileAsync('git', ['-C', dir, 'status', '--porcelain'], { shell: false });
    return stdout.trim() === '';
  } catch (err) {
    throw new WorktreeError(`falha ao checar estado do git em ${dir}: ${String(err)}`);
  }
}
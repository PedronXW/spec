import { prisma } from './db.js';
import { Store } from './store.js';
import { Queue } from './queue.js';
import { F0Relay } from './f0.js';
import { SpecsOrchestrator } from './orchestrator.js';
import { SpecsApi } from './api.js';
import { SSEHub } from './sse.js';
import { Workflow } from './workflow.js';

// ---------------------------------------------------------------------------
// App main do Modo 2 (demo/integração) — conecta adapters reais via env.
// Não executado nos testes (precisa de board/agente reais).
// ---------------------------------------------------------------------------

export interface EnvConfig {
  board?: 'github-issues' | 'mock';
  githubToken?: string;
  githubOwner?: string;
  githubRepo?: string;
  readyLabel?: string;
  agent?: 'opencode' | 'claude';
  port: number;
  projectRoot?: string;
}

function loadEnv(): EnvConfig {
  return {
    board: (process.env.SPECS_BOARD as EnvConfig['board']) ?? 'github-issues',
    githubToken: process.env.SPECS_GITHUB_TOKEN,
    githubOwner: process.env.SPECS_GITHUB_OWNER,
    githubRepo: process.env.SPECS_GITHUB_REPO,
    readyLabel: process.env.SPECS_READY_LABEL ?? 'ready',
    agent: (process.env.SPECS_AGENT as EnvConfig['agent']) ?? 'opencode',
    port: Number(process.env.SPECS_PORT ?? 7373),
    projectRoot: process.cwd(),
  };
}

export async function startMain(cfg: EnvConfig = loadEnv()): Promise<void> {
  const { GitHubIssuesAdapter, MockBoardAdapter } = await import('@specs/board-adapters');
  const { OpenCodeDriver, ClaudeDriver } = await import('@specs/agent-drivers');

  const store = new Store();
  const queue = new Queue(store);

  const board =
    cfg.board === 'mock'
      ? new MockBoardAdapter([
          { id: '1', title: 'Login de usuário', description: '', acs: ['AC-001', 'AC-002'], designRefs: [], status: 'ready' },
          { id: '2', title: 'Exportar relatório', description: '', acs: ['AC-001'], designRefs: [], status: 'todo' },
        ])
      : new GitHubIssuesAdapter({
          owner: cfg.githubOwner ?? '',
          repo: cfg.githubRepo ?? '',
          token: cfg.githubToken ?? '',
          readyLabel: cfg.readyLabel,
        });

  const bridge = {
    post: async (_taskId: string, _body: string) => 'c0',
    readReply: async () => (cfg.board === 'mock' ? 'sim' : null), // mock auto-confirma F0 p/ demo
  };
  const f0 = new F0Relay(store, bridge, { maxPolls: 1, delayMs: 100 });

  const driver = cfg.agent === 'claude' ? new ClaudeDriver() : new OpenCodeDriver();

  const orchestrator = new SpecsOrchestrator({
    store,
    queue,
    f0,
    board,
    driver,
    specRead: { entries: [], immutableBlocked: ['.env'] },
    softCap: 0,
    projectRoot: cfg.projectRoot ?? process.cwd(),
  });

  const sse = new SSEHub();
  const workflow = new Workflow(prisma, sse);
  const api = new SpecsApi({
    store,
    queue,
    f0,
    softCap: 0,
    process: (id, by) => orchestrator.processFeature(id, by),
    db: prisma,
    secret: process.env.SPECS_JWT_SECRET ?? 'dev-secret',
    sse,
    workflow,
  });
  const server = api.createServer();
  server.listen(cfg.port, () => {
    // eslint-disable-next-line no-console
    console.log(`specs: Modo 2 em http://localhost:${cfg.port} (board=${cfg.board} agent=${cfg.agent})`);
  });

  // loop periódico: ingest de tarefas prontas
  const tick = async (): Promise<void> => {
    try {
      const { ingested } = await orchestrator.runCycle();
      if (ingested.length > 0) {
        // eslint-disable-next-line no-console
        console.log(`specs: ingeriu ${ingested.length} task(s)`);
      }
    } catch (err) {
      // eslint-disable-next-line no-console
      console.error('specs: erro no ciclo', String(err));
    }
  };
  await tick();
  setInterval(() => void tick(), Number(process.env.SPECS_POLL_MS ?? 30_000));
}

// Entrada quando executado diretamente: `node dist/main.js`
const isDirectRun = import.meta.url === `file://${process.argv[1]}`;
if (isDirectRun) {
  void startMain();
}
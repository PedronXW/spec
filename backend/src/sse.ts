import type { ServerResponse } from 'node:http';

// ---------------------------------------------------------------------------
// SSE hub — notificações em tempo real para as superfícies
// ---------------------------------------------------------------------------

export interface SSEEvent {
  type: string;
  data: Record<string, unknown>;
}

export class SSEHub {
  private clients: ServerResponse[] = [];

  register(res: ServerResponse): void {
    res.writeHead(200, {
      'content-type': 'text/event-stream; charset=utf-8',
      'cache-control': 'no-cache',
      connection: 'keep-alive',
    });
    res.write('retry: 3000\n\n');
    this.clients.push(res);
  }

  broadcast(event: SSEEvent): void {
    const payload = `event: ${event.type}\ndata: ${JSON.stringify(event.data)}\n\n`;
    this.clients = this.clients.filter((res) => {
      try {
        res.write(payload);
        return true;
      } catch {
        return false;
      }
    });
  }

  close(): void {
    for (const res of this.clients) {
      try {
        res.end();
      } catch {
        /* ignore */
      }
    }
    this.clients = [];
  }
}
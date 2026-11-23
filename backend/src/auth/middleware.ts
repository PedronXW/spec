import type { IncomingMessage, ServerResponse } from 'node:http';
import type { PrismaClient } from '@prisma/client';
import { verifyJwt } from './jwt.js';

// ---------------------------------------------------------------------------
// Middleware de autenticação
// ---------------------------------------------------------------------------

export interface AuthUser {
  id: string;
  email: string;
  role: string;
  memberships: Array<{ orgId: string; role: string }>;
}

export interface AuthContext {
  user?: AuthUser;
  error?: string;
}

export function createAuthMiddleware(deps: { db: PrismaClient; secret: string }) {
  return async (
    req: IncomingMessage,
    _res: ServerResponse,
    ctx: AuthContext,
    next: () => void,
  ): Promise<void> => {
    const header = req.headers.authorization ?? '';
    const m = /^Bearer (.+)$/.exec(header);
    if (!m?.[1]) {
      ctx.error = 'unauthorized';
      next();
      return;
    }
    try {
      const payload = verifyJwt(m[1], deps.secret);
      const sub = typeof payload.sub === 'string' ? payload.sub : '';
      const user = await deps.db.user.findUnique({
        where: { id: sub },
        include: { memberships: true },
      });
      if (!user) {
        ctx.error = 'unauthorized';
        next();
        return;
      }
      ctx.user = {
        id: user.id,
        email: user.email,
        role: user.role,
        memberships: user.memberships.map((me) => ({ orgId: me.orgId, role: me.role })),
      };
    } catch {
      ctx.error = 'unauthorized';
    }
    next();
  };
}
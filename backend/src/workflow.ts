import type { PrismaClient } from '@prisma/client';
import { setFeatureStatus, addNotification, getFeature } from './repo/features.js';
import { SSEHub } from './sse.js';

// ---------------------------------------------------------------------------
// Workflow (DB) — fluxo automatizado: start → build → awaiting_review → approve → deliver
// ---------------------------------------------------------------------------

export class Workflow {
  constructor(
    private readonly db: PrismaClient,
    private readonly sse?: SSEHub,
  ) {}

  private async notify(featureId: string, type: string, message: string): Promise<void> {
    const f = await getFeature(this.db, featureId);
    const orgId = f?.projectId ? (await this.db.project.findUnique({ where: { id: f.projectId } }))?.orgId : undefined;
    await addNotification(this.db, { featureId, orgId, type, message });
    this.sse?.broadcast({ type, data: { featureId, fid: f?.fid, message } });
  }

  async start(featureId: string, by: string): Promise<'ok' | 'not-found'> {
    const f = await getFeature(this.db, featureId);
    if (!f) return 'not-found';
    await setFeatureStatus(this.db, featureId, 'CLAIMED', { by });
    return 'ok';
  }

  async reportBuild(featureId: string, ok: boolean, summary?: string): Promise<'ok' | 'not-found'> {
    const f = await getFeature(this.db, featureId);
    if (!f) return 'not-found';
    if (!ok) {
      await setFeatureStatus(this.db, featureId, 'FAILED', { summary: summary ?? '' });
      await this.notify(featureId, 'failed', `${f.fid}: build falhou`);
      return 'ok';
    }
    await setFeatureStatus(this.db, featureId, 'AWAITING_REVIEW', { summary: summary ?? '' });
    await this.notify(featureId, 'awaiting_review', `${f.fid}: pronto para revisão`);
    return 'ok';
  }

  async approve(featureId: string, reviewer: string): Promise<'ok' | 'not-found'> {
    const f = await getFeature(this.db, featureId);
    if (!f) return 'not-found';
    await setFeatureStatus(this.db, featureId, 'APPROVED', { reviewer });
    await this.notify(featureId, 'approved', `${f.fid}: aprovada`);
    return 'ok';
  }

  async deliver(featureId: string, sha: string): Promise<'ok' | 'not-found'> {
    const f = await getFeature(this.db, featureId);
    if (!f) return 'not-found';
    await this.db.feature.update({ where: { id: featureId }, data: { deliverSha: sha } });
    await setFeatureStatus(this.db, featureId, 'DONE', { sha });
    await this.notify(featureId, 'done', `${f.fid}: entregada (${sha.slice(0, 8)})`);
    return 'ok';
  }
}
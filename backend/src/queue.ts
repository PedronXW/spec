import type { BackendFeature } from './store.js';
import { Store } from './store.js';

// ---------------------------------------------------------------------------
// Fila de claim com softCap por desenvolvedor (0 = sem limite)
// ---------------------------------------------------------------------------

export interface ClaimDecision {
  ok: boolean;
  reason?: string;
}

export class Queue {
  constructor(private readonly store: Store) {}

  canClaim(feature: BackendFeature, by: string, activeClaims: number, softCap: number): ClaimDecision {
    if (feature.state !== 'AVAILABLE') {
      return { ok: false, reason: 'feature not available' };
    }
    if (softCap > 0 && activeClaims >= softCap) {
      return { ok: false, reason: 'soft cap reached' };
    }
    return { ok: true };
  }

  claim(id: string, by: string, softCap: number): ClaimDecision {
    const feature = this.store.get(id);
    if (!feature) return { ok: false, reason: 'not found' };

    const activeClaims = this.store
      .listByState('CLAIMED')
      .filter((candidate) => candidate.claimedBy === by).length;

    const decision = this.canClaim(feature, by, activeClaims, softCap);
    if (!decision.ok) return decision;

    this.store.claim(id, by);
    return { ok: true };
  }

  release(id: string): ClaimDecision {
    const feature = this.store.get(id);
    if (!feature) return { ok: false, reason: 'not found' };

    if (
      feature.state === 'CLAIMED' ||
      feature.state === 'STALLED' ||
      feature.state === 'NEEDS_HUMAN' ||
      feature.state === 'FAILED'
    ) {
      this.store.setState(id, 'AVAILABLE');
      return { ok: true };
    }

    return { ok: false, reason: 'cannot release' };
  }
}
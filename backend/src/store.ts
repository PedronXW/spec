import type { FeatureEvent, FeatureState } from '@specs/shared';

// ---------------------------------------------------------------------------
// Feature registrada no control-plane (Modo 2)
// ---------------------------------------------------------------------------

export interface BackendFeature {
  id: string;
  boardTaskId: string;
  title: string;
  state: FeatureState;
  claimedBy?: string;
  reviewerId?: string;
  f0Status?: 'pending' | 'answered';
  acs: string[];
  designRefs: string[];
}

// ---------------------------------------------------------------------------
// Mapeia uma transição de estado para o evento de log correspondente.
// ---------------------------------------------------------------------------

function eventForStep(prev: FeatureState, feature: BackendFeature): FeatureEvent | null {
  const next = feature.state;
  switch (prev) {
    case 'AVAILABLE':
      if (next === 'CLAIMED') return { type: 'claimed', by: feature.claimedBy ?? '' };
      return null;
    case 'CLAIMED':
      if (next === 'F0_PENDING') return { type: 'f0_pending' };
      return null;
    case 'F0_PENDING':
      if (next === 'READY') return { type: 'f0_answered' };
      if (next === 'STALLED') return { type: 'stalled', reason: '' };
      return null;
    case 'BUILDING':
      if (next === 'AWAITING_REVIEW') return { type: 'awaiting_review' };
      if (next === 'FAILED') return { type: 'failed', reason: '' };
      return null;
    case 'AWAITING_REVIEW':
      if (next === 'REVIEWING') return { type: 'reviewing', by: feature.reviewerId ?? '' };
      return null;
    case 'REVIEWING':
      if (next === 'APPROVED') return { type: 'approved' };
      if (next === 'CHANGES_REQUESTED') return { type: 'changes_requested', reason: 'loop-limit' };
      return null;
    case 'CHANGES_REQUESTED':
      if (next === 'BUILDING') return { type: 'building', step: 'implement' };
      return null;
    case 'APPROVED':
      if (next === 'DONE') return { type: 'done', commitSha: '' };
      return null;
    default:
      return null;
  }
}

// ---------------------------------------------------------------------------
// Store in-memory (single-process, sem DB)
// ---------------------------------------------------------------------------

export class Store {
  readonly features: Map<string, BackendFeature> = new Map();
  readonly events: FeatureEvent[] = [];
  private idCounter = 0;

  add(feature: BackendFeature): void {
    this.features.set(feature.id, feature);
  }

  get(id: string): BackendFeature | undefined {
    return this.features.get(id);
  }

  listByState(state: FeatureState): BackendFeature[] {
    return [...this.features.values()].filter((feature) => feature.state === state);
  }

  all(): BackendFeature[] {
    return [...this.features.values()];
  }

  setState(id: string, state: FeatureState): void {
    const current = this.features.get(id);
    if (!current) return;
    const prev = current.state;
    const updated: BackendFeature = { ...current, state };
    this.features.set(id, updated);
    const event = eventForStep(prev, updated);
    if (event) this.events.push(event);
  }

  appendEvent(event: FeatureEvent): void {
    this.events.push(event);
  }

  listAvailable(): BackendFeature[] {
    return this.listByState('AVAILABLE');
  }

  claim(id: string, by: string): void {
    const current = this.features.get(id);
    if (!current || current.state !== 'AVAILABLE') return;
    this.features.set(id, { ...current, claimedBy: by });
    this.setState(id, 'CLAIMED');
  }

  assignReviewer(id: string, reviewer: string): void {
    const current = this.features.get(id);
    if (!current) return;
    this.features.set(id, { ...current, reviewerId: reviewer });
    this.setState(id, 'REVIEWING');
  }

  setF0(id: string, status: 'pending' | 'answered'): void {
    const current = this.features.get(id);
    if (!current) return;
    this.features.set(id, { ...current, f0Status: status });
  }

  nextId(): string {
    this.idCounter += 1;
    return `F-${String(this.idCounter).padStart(3, '0')}`;
  }
}
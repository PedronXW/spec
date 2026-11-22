import type { FeatureEvent, FeatureState, Phase } from '@specs/shared';
import { PHASES } from '@specs/shared';

// ---------------------------------------------------------------------------
// Erros
// ---------------------------------------------------------------------------

export class InvalidTransitionError extends Error {
  constructor(from: FeatureState, to: FeatureState) {
    super(`estado ${from} não pode ir para ${to}`);
    this.name = 'InvalidTransitionError';
  }
}

// ---------------------------------------------------------------------------
// Máquina de estados
// ---------------------------------------------------------------------------

export const ALLOWED_TRANSITIONS: Record<FeatureState, FeatureState[]> = {
  AVAILABLE: ['CLAIMED'],
  CLAIMED: ['F0_PENDING', 'READY', 'BUILDING'],
  F0_PENDING: ['READY', 'STALLED'],
  READY: ['BUILDING'],
  BUILDING: ['AWAITING_REVIEW', 'FAILED'],
  AWAITING_REVIEW: ['REVIEWING'],
  REVIEWING: ['CHANGES_REQUESTED', 'APPROVED', 'FAILED'],
  CHANGES_REQUESTED: ['BUILDING', 'NEEDS_HUMAN'],
  APPROVED: ['DONE'],
  DONE: [],
  STALLED: ['READY', 'CLAIMED', 'FAILED'],
  NEEDS_HUMAN: ['CHANGES_REQUESTED', 'FAILED', 'CLAIMED'],
  FAILED: ['CLAIMED', 'READY', 'BUILDING'],
};

export function canTransition(from: FeatureState, to: FeatureState): boolean {
  return ALLOWED_TRANSITIONS[from].includes(to);
}

export function transition(from: FeatureState, to: FeatureState): FeatureState {
  if (!canTransition(from, to)) {
    throw new InvalidTransitionError(from, to);
  }
  return to;
}

export function emitEvent(from: FeatureState, to: FeatureState): FeatureEvent | null {
  switch (from) {
    case 'AVAILABLE':
      if (to === 'CLAIMED') return { type: 'claimed', by: '' };
      return null;
    case 'CLAIMED':
      if (to === 'F0_PENDING') return { type: 'f0_pending' };
      if (to === 'BUILDING') return { type: 'building', step: 'implement' };
      return null;
    case 'F0_PENDING':
      if (to === 'READY') return { type: 'f0_answered' };
      if (to === 'STALLED') return { type: 'stalled', reason: '' };
      return null;
    case 'READY':
      if (to === 'BUILDING') return { type: 'building', step: 'implement' };
      return null;
    case 'BUILDING':
      if (to === 'AWAITING_REVIEW') return { type: 'awaiting_review' };
      if (to === 'FAILED') return { type: 'failed', reason: '' };
      return null;
    case 'AWAITING_REVIEW':
      if (to === 'REVIEWING') return { type: 'reviewing', by: '' };
      return null;
    case 'REVIEWING':
      if (to === 'CHANGES_REQUESTED') return { type: 'changes_requested', reason: 'ac-ambiguous' };
      if (to === 'APPROVED') return { type: 'approved' };
      if (to === 'FAILED') return { type: 'failed', reason: '' };
      return null;
    case 'CHANGES_REQUESTED':
      if (to === 'BUILDING') return { type: 'building', step: 'implement' };
      if (to === 'NEEDS_HUMAN') return { type: 'needs_human', stall: { unresolvedFindings: [], iterations: 0 } };
      return null;
    case 'APPROVED':
      if (to === 'DONE') return { type: 'done', commitSha: '' };
      return null;
    case 'STALLED':
      if (to === 'CLAIMED') return { type: 'claimed', by: '' };
      if (to === 'FAILED') return { type: 'failed', reason: '' };
      return null;
    case 'NEEDS_HUMAN':
      if (to === 'CHANGES_REQUESTED') return { type: 'changes_requested', reason: 'ac-ambiguous' };
      if (to === 'FAILED') return { type: 'failed', reason: '' };
      if (to === 'CLAIMED') return { type: 'claimed', by: '' };
      return null;
    case 'FAILED':
      if (to === 'CLAIMED') return { type: 'claimed', by: '' };
      if (to === 'BUILDING') return { type: 'building', step: 'implement' };
      return null;
    case 'DONE':
      return null;
  }
}

// ---------------------------------------------------------------------------
// Fases
// ---------------------------------------------------------------------------

export function nextPhase(current: Phase): Phase | null {
  const index = PHASES.indexOf(current);
  if (index === -1) return null;
  return PHASES[index + 1] ?? null;
}

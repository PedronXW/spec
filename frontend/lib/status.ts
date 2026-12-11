// Helpers para exibir os estados da esteira (tema dark violeta/índigo).
import type { DemandStatus } from "./types";

export interface StatusMeta {
  label: string;
  color: string; // classe Tailwind para o badge
  dot: string;
}

export const STATUS_META: Record<string, StatusMeta> = {
  created: { label: "Criada", color: "bg-neutral-soft text-neutral", dot: "bg-neutral" },
  queued: { label: "Na fila", color: "bg-neutral-soft text-neutral", dot: "bg-neutral" },
  classified: { label: "Classificada", color: "bg-info-soft text-info", dot: "bg-info" },
  knowledge_ready: { label: "Contexto pronto", color: "bg-info-soft text-info", dot: "bg-info" },
  analyzed: { label: "Analisada", color: "bg-primary-soft text-primary", dot: "bg-primary" },
  tests_authored: { label: "Testes escritos", color: "bg-primary-soft text-primary", dot: "bg-primary" },
  implemented: { label: "Implementada", color: "bg-primary-soft text-primary", dot: "bg-primary" },
  verified: { label: "Verificada", color: "bg-success-soft text-success", dot: "bg-success" },
  verified_failed: { label: "Verificação falhou", color: "bg-danger-soft text-danger", dot: "bg-danger" },
  pr_ready: { label: "PR pronto", color: "bg-info-soft text-info", dot: "bg-info" },
  pr_failed: { label: "PR falhou", color: "bg-danger-soft text-danger", dot: "bg-danger" },
  reviewed: { label: "Revisada", color: "bg-success-soft text-success", dot: "bg-success" },
  review_failed: { label: "Revisão pediu mudanças", color: "bg-warning-soft text-warning", dot: "bg-warning" },
  in_review: { label: "Em revisão humana", color: "bg-warning-soft text-warning", dot: "bg-warning" },
  approved: { label: "Aprovada", color: "bg-success-strong text-white", dot: "bg-success-strong" },
  rejected: { label: "Rejeitada", color: "bg-danger-strong text-white", dot: "bg-danger-strong" },
};

export function statusMeta(status: DemandStatus | string): StatusMeta {
  return STATUS_META[status] ?? { label: status, color: "bg-neutral-soft text-neutral", dot: "bg-neutral" };
}

export const TERMINAL_STATUSES = new Set<DemandStatus>(["approved", "rejected"]);

export const FAILURE_STATUSES = new Set<DemandStatus>([
  "verified_failed",
  "pr_failed",
  "review_failed",
]);

export function isTerminal(status: DemandStatus): boolean {
  return TERMINAL_STATUSES.has(status);
}

export function isFailure(status: DemandStatus): boolean {
  return FAILURE_STATUSES.has(status);
}

export function severityColor(sev: string): string {
  switch (sev) {
    case "critical":
      return "bg-danger-strong text-white";
    case "high":
      return "bg-danger-soft text-danger";
    case "medium":
      return "bg-warning-soft text-warning";
    default:
      return "bg-neutral-soft text-neutral";
  }
}

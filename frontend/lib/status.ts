// Helpers para exibir os estados da esteira.
import type { DemandStatus } from "./types";

export interface StatusMeta {
  label: string;
  color: string; // classe Tailwind para o badge
  dot: string;
}

export const STATUS_META: Record<string, StatusMeta> = {
  created: { label: "Criada", color: "bg-slate-100 text-slate-700", dot: "bg-slate-400" },
  queued: { label: "Na fila", color: "bg-slate-100 text-slate-700", dot: "bg-slate-400" },
  classified: { label: "Classificada", color: "bg-blue-100 text-blue-700", dot: "bg-blue-500" },
  knowledge_ready: { label: "Contexto pronto", color: "bg-blue-100 text-blue-700", dot: "bg-blue-500" },
  analyzed: { label: "Analisada", color: "bg-indigo-100 text-indigo-700", dot: "bg-indigo-500" },
  tests_authored: { label: "Testes escritos", color: "bg-purple-100 text-purple-700", dot: "bg-purple-500" },
  implemented: { label: "Implementada", color: "bg-purple-100 text-purple-700", dot: "bg-purple-500" },
  verified: { label: "Verificada", color: "bg-emerald-100 text-emerald-700", dot: "bg-emerald-500" },
  verified_failed: { label: "Verificação falhou", color: "bg-red-100 text-red-700", dot: "bg-red-500" },
  pr_ready: { label: "PR pronto", color: "bg-teal-100 text-teal-700", dot: "bg-teal-500" },
  pr_failed: { label: "PR falhou", color: "bg-red-100 text-red-700", dot: "bg-red-500" },
  reviewed: { label: "Revisada", color: "bg-emerald-100 text-emerald-700", dot: "bg-emerald-500" },
  review_failed: { label: "Revisão pediu mudanças", color: "bg-amber-100 text-amber-700", dot: "bg-amber-500" },
  in_review: { label: "Em revisão humana", color: "bg-yellow-100 text-yellow-700", dot: "bg-yellow-500" },
  approved: { label: "Aprovada", color: "bg-green-600 text-white", dot: "bg-green-600" },
  rejected: { label: "Rejeitada", color: "bg-red-600 text-white", dot: "bg-red-600" },
};

export function statusMeta(status: DemandStatus | string): StatusMeta {
  return STATUS_META[status] ?? { label: status, color: "bg-slate-100 text-slate-700", dot: "bg-slate-400" };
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
      return "bg-red-600 text-white";
    case "high":
      return "bg-red-100 text-red-700";
    case "medium":
      return "bg-amber-100 text-amber-700";
    default:
      return "bg-slate-100 text-slate-600";
  }
}

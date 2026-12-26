// Tipos espelhando os schemas Pydantic do backend.

export type CompanyRole = "owner" | "admin" | "member";
export type ProjectRole = "owner" | "admin" | "member";
export type DemandType = "dev" | "ml" | "data_engineering";
export type JobStatus = "queued" | "running" | "completed" | "failed";

export const DEMAND_STATUSES = [
  "created",
  "queued",
  "classified",
  "knowledge_ready",
  "analyzed",
  "tests_authored",
  "implemented",
  "reviewed",
  "review_failed",
  "verified",
  "verified_failed",
  "pr_ready",
  "pr_failed",
  "in_review",
  "approved",
  "rejected",
] as const;

export type DemandStatus = (typeof DEMAND_STATUSES)[number];

export interface AuthUser {
  id: string;
  email: string;
  company_id: string | null;
  company_role: CompanyRole;
}

export interface UserOut {
  id: string;
  email: string;
  company_id: string | null;
  company_role: CompanyRole;
}

export interface Company {
  id: string;
  name: string;
  members_count: number;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  user: AuthUser;
}

export interface Project {
  id: string;
  company_id: string;
  name: string;
  repo_url: string;
  type: DemandType;
  description?: string;
}

export interface ProjectMember {
  id: string;
  email: string;
  role: ProjectRole | null;
}

export interface ProjectConfig {
  review_slugs: string[];
  merge_policy: string;
  types: Record<string, { requires_product_design_review: boolean }>;
  repo_private: boolean;
  repo_name: string;
  repo_description: string;
}

export interface ScanResult {
  index: {
    files: string[];
    metadata: Record<string, unknown>;
    scanned_at: string;
  };
}

export interface Classification {
  sector: string;
  project: string;
  type: DemandType;
}

export interface AcceptanceCriterion {
  id: string;
  description: string;
}

export interface FileChange {
  path: string;
  content: string;
}

export interface TestResult {
  ac_id: string;
  status: "ok" | "fail";
  detail: string;
}

export interface ReviewFinding {
  severity: "critical" | "high" | "medium" | "low";
  file: string;
  issue: string;
  suggestion: string;
}

export interface ReviewTypeResult {
  slug: string;
  verdict: "approved" | "changes_required";
  findings: ReviewFinding[];
}

export interface Demand {
  id: string;
  company_id: string;
  project_id: string;
  title: string;
  description: string;
  status: DemandStatus;
  sector: string | null;
  classification: Record<string, unknown>;
  knowledge: Record<string, unknown>;
  plan: string;
  acceptance_criteria: AcceptanceCriterion[];
  implementation: { files: FileChange[] };
  tests: { files: (FileChange & { ac_id: string })[] };
  test_results: TestResult[];
  pr: { branch?: string; url?: string; error?: string };
  review_results: ReviewTypeResult[];
  review_verdict: string;
  preview: { url?: string; token?: string; status?: string };
  review: Record<string, unknown>;
  status_history: string[];
  created_at?: string | null;
}

export interface DemandDetail extends Demand {
  latest_job: { id: string; demand_id: string; status: JobStatus; error: string | null } | null;
}

export interface ReviewType {
  company_id: string;
  slug: string;
  name: string;
  description: string;
  prompt: string;
  blocking_severities: string[];
  model: string | null;
  temperature: number;
  is_base: boolean;
  enabled: boolean;
}


export interface EventOut {
  seq: number;
  id: string;
  project_id: string;
  run_id: string;
  correlation_id: string;
  type: string;
  actor: string;
  payload: Record<string, unknown>;
  artifact_hash: string;
  created_at?: string;
}

export interface EvidenceFinding {
  severity: string;
  file: string;
  issue: string;
  suggestion?: string;
}

export interface EvidencePack {
  run_id: string;
  project_id: string;
  events: EventOut[];
  artifacts: Array<Record<string, unknown>>;
  verdict?: { status: string; findings: EvidenceFinding[] } | null;
  hashes: Record<string, string>;
  cost?: Record<string, unknown>;
  latency_ms?: number;
}

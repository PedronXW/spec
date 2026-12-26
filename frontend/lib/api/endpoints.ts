// Endpoints tipados da API do backend.
import { ApiClient } from "./client";
import type {
  AuthResponse,
  Company,
  Demand,
  DemandDetail,
  DemandStatus,
  EventOut,
  EvidencePack,
  JobStatus,
  Project,
  ProjectConfig,
  ProjectMember,
  ReviewType,
  ScanResult,
  UserOut,
} from "@/lib/types";

export interface LoginPayload {
  email: string;
  password: string;
}
export interface RegisterPayload {
  email: string;
  password: string;
  company_name: string;
}
export interface CreateRepoPayload {
  name: string;
  description?: string;
  private?: boolean;
}
export interface CreateProjectPayload {
  name: string;
  repo_url?: string;
  type: string;
  create_repo?: CreateRepoPayload;
}
export interface CreateDemandPayload {
  title: string;
  description: string;
  project_id: string;
}
export interface UpdateConfigPayload {
  review_slugs?: string[];
  merge_policy?: string;
}
export interface AddMemberPayload {
  email: string;
  password: string;
  company_role: string;
}
export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export class ApiEndpoints {
  constructor(private api: ApiClient) {}

  // auth
  login(p: LoginPayload) {
    return this.api.post<AuthResponse>("/auth/login", p);
  }
  register(p: RegisterPayload) {
    return this.api.post<AuthResponse>("/auth/register", p);
  }
  me() {
    return this.api.get<UserOut>("/users/me");
  }
  changePassword(p: ChangePasswordPayload) {
    return this.api.post<{ status: string }>("/auth/change-password", p);
  }

  // company
  addCompanyMember(p: AddMemberPayload) {
    return this.api.post<UserOut>("/company/members", p);
  }
  listCompanyMembers() {
    return this.api.get<UserOut[]>("/company/members");
  }
  getCompany() {
    return this.api.get<Company>("/company");
  }
  updateCompany(name: string) {
    return this.api.put<Company>("/company", { name });
  }
  updateCompanyMemberRole(userId: string, companyRole: string) {
    return this.api.put<UserOut>(`/company/members/${userId}/role`, { company_role: companyRole });
  }
  removeCompanyMember(userId: string) {
    return this.api.delete<UserOut>(`/company/members/${userId}`);
  }

  // projects
  listProjects() {
    return this.api.get<Project[]>("/projects");
  }
  createProject(p: CreateProjectPayload) {
    return this.api.post<Project>("/projects", p);
  }
  getProject(id: string) {
    return this.api.get<Project>(`/projects/${id}`);
  }
  scanProject(id: string) {
    return this.api.post<ScanResult>(`/projects/${id}/scan`);
  }
  getProjectConfig(id: string) {
    return this.api.get<ProjectConfig>(`/projects/${id}/config`);
  }
  updateProjectConfig(id: string, p: UpdateConfigPayload) {
    return this.api.put<ProjectConfig>(`/projects/${id}/config`, p);
  }
  listProjectMembers(id: string) {
    return this.api.get<ProjectMember[]>(`/projects/${id}/members`);
  }
  addProjectMember(id: string, p: { email: string; role: string }) {
    return this.api.post(`/projects/${id}/members`, p);
  }

  // demands
  listDemands(projectId: string) {
    return this.api.get<Demand[]>(`/demands?project_id=${projectId}`);
  }
  createDemand(p: CreateDemandPayload) {
    return this.api.post<Demand>("/demands", p);
  }
  getDemand(id: string) {
    return this.api.get<DemandDetail>(`/demands/${id}`);
  }
  startDemand(id: string) {
    return this.api.post<{ id: string; demand_id: string; status: JobStatus }>(`/demands/${id}/start`);
  }
  previewStart(id: string) {
    return this.api.post<{ url: string; token: string; status: string }>(`/demands/${id}/preview/start`);
  }
  previewStop(id: string) {
    return this.api.post<{ status: string }>(`/demands/${id}/preview/stop`);
  }
  reviewStart(id: string) {
    return this.api.post<{ status: string; verdict: string }>(`/demands/${id}/review/start`);
  }
  reviewApprove(id: string) {
    return this.api.post<{ status: DemandStatus; verdict: string; merge_result: string }>(`/demands/${id}/review/approve`);
  }
  reviewReject(id: string, feedback: string) {
    return this.api.post<{ status: DemandStatus; feedback: string }>(`/demands/${id}/review/reject`, { feedback });
  }

  // review types
  listReviewTypes() {
    return this.api.get<ReviewType[]>("/review-types");
  }
  seedReviewTypes() {
    return this.api.post<ReviewType[]>("/review-types/seed");
  }
  createReviewType(p: {
    slug: string;
    name: string;
    description: string;
    prompt: string;
    blocking_severities: string[];
  }) {
    return this.api.post<ReviewType>("/review-types", p);
  }
  updateReviewType(slug: string, p: Partial<ReviewType>) {
    return this.api.put<ReviewType>(`/review-types/${slug}`, p);
  }
  deleteReviewType(slug: string) {
    return this.api.delete<ReviewType>(`/review-types/${slug}`);
  }

  // events / evidence
  listEvents(projectId: string, runId?: string) {
    const query = runId ? `?run_id=${encodeURIComponent(runId)}` : "";
    return this.api.get<EventOut[]>(`/projects/${projectId}/events${query}`);
  }
  getRunEvidence(projectId: string, runId: string) {
    return this.api.get<EvidencePack>(
      `/projects/${projectId}/runs/${encodeURIComponent(runId)}/evidence`,
    );
  }
}


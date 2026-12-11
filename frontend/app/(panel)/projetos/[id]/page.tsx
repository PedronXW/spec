"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";

import { ReviewVerdictChart, StatusDistributionChart, TimelineChart } from "@/components/project-charts";
import { StatusBadge } from "@/components/status-badge";
import {
  Button,
  Card,
  CardBody,
  CardHeader,
  EmptyState,
  Input,
  Label,
  Modal,
  Select,
  Spinner,
  Textarea,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";
import { isFailure, isTerminal } from "@/lib/status";

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>();
  const api = useApi();
  const qc = useQueryClient();

  const project = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });
  const config = useQuery({ queryKey: ["project-config", id], queryFn: () => api.getProjectConfig(id) });
  const members = useQuery({ queryKey: ["project-members", id], queryFn: () => api.listProjectMembers(id) });
  const demands = useQuery({
    queryKey: ["demands", id],
    queryFn: () => api.listDemands(id),
    enabled: !!id,
  });

  const [reviewSlugs, setReviewSlugs] = useState<string[]>([]);
  const [mergePolicy, setMergePolicy] = useState("manual");
  const [hydrated, setHydrated] = useState(false);
  const [configSaved, setConfigSaved] = useState(false);
  const reviewTypes = useQuery({ queryKey: ["review-types"], queryFn: () => api.listReviewTypes() });

  if (config.data && !hydrated) {
    setReviewSlugs(config.data.review_slugs ?? []);
    setMergePolicy(config.data.merge_policy ?? "manual");
    setHydrated(true);
  }

  const saveConfig = useMutation({
    mutationFn: () =>
      api.updateProjectConfig(id, { review_slugs: reviewSlugs, merge_policy: mergePolicy }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["project-config", id] });
      setConfigSaved(true);
      setTimeout(() => setConfigSaved(false), 2000);
    },
  });

  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const create = useMutation({
    mutationFn: () => api.createDemand({ title, description, project_id: id }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["demands", id] });
      setOpen(false);
      setTitle("");
      setDescription("");
    },
    onError: (e: Error) => setError(e.message),
  });

  if (project.isLoading) return <Spinner />;

  const allDemands = demands.data ?? [];
  const active = allDemands.filter((d) => !isTerminal(d.status) && !isFailure(d.status));
  const approved = allDemands.filter((d) => d.status === "approved");
  const inReview = allDemands.filter((d) => d.status === "in_review");

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold">{project.data?.name}</h1>
          <p className="text-sm text-foreground-muted">{project.data?.repo_url}</p>
          {project.data?.description && (
            <p className="mt-1 text-sm text-foreground-muted">{project.data.description}</p>
          )}
        </div>
        <Button onClick={() => setOpen(true)}>Nova demanda</Button>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Demandas" value={allDemands.length} />
        <StatCard label="Ativas" value={active.length} />
        <StatCard label="Em revisão humana" value={inReview.length} />
        <StatCard label="Aprovadas" value={approved.length} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader title="Status das demandas" />
          <CardBody>
            <StatusDistributionChart demands={allDemands} />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Evolução temporal" subtitle="Demandas criadas por dia" />
          <CardBody>
            <TimelineChart demands={allDemands} />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Vereditos de revisão" />
          <CardBody>
            <ReviewVerdictChart demands={allDemands} />
          </CardBody>
        </Card>
      </div>

      <Card>
        <CardHeader title={`Demandas (${allDemands.length})`} />
        <CardBody>
          {demands.isLoading ? (
            <Spinner />
          ) : allDemands.length === 0 ? (
            <EmptyState title="Nenhuma demanda neste projeto" description="Crie a primeira demanda" />
          ) : (
            <div className="divide-y divide-edge-soft">
              {allDemands.map((d) => (
                <Link
                  key={d.id}
                  href={`/demandas/${d.id}`}
                  className="flex items-center justify-between py-2 hover:bg-surface-2"
                >
                  <div>
                    <p className="text-sm font-medium">{d.title}</p>
                    <p className="text-xs text-foreground-muted">{d.sector || "sem setor"}</p>
                  </div>
                  <StatusBadge status={d.status} />
                </Link>
              ))}
            </div>
          )}
        </CardBody>
      </Card>

      <Card>
        <CardHeader title={`Membros do projeto (${members.data?.length ?? 0})`} />
        <CardBody>
          {members.isLoading ? (
            <Spinner />
          ) : members.isError ? (
            <p className="text-sm text-foreground-muted">Sem acesso à lista de membros.</p>
          ) : members.data?.length === 0 ? (
            <EmptyState title="Nenhum membro" />
          ) : (
            <ul className="divide-y divide-edge-soft">
              {members.data?.map((m) => (
                <li key={m.id} className="flex items-center justify-between py-2">
                  <span className="text-sm">{m.email}</span>
                  <span className="text-xs text-foreground-muted">{m.role}</span>
                </li>
              ))}
            </ul>
          )}
        </CardBody>
      </Card>

      <Card>
        <CardHeader title="Configuração do projeto" subtitle="Regras de desenvolvimento/aprovação/revisão (owner/admin)" />
        <CardBody>
          {config.isLoading ? (
            <Spinner />
          ) : config.isError ? (
            <p className="text-sm text-foreground-muted">Sem acesso à configuração do projeto.</p>
          ) : (
            <div className="space-y-3">
              <div>
                <Label>Revisões (prompts)</Label>
                <div className="space-y-1">
                  {(reviewTypes.data ?? []).map((rt) => (
                    <label key={rt.slug} className="flex items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={reviewSlugs.includes(rt.slug)}
                        onChange={(e) =>
                          setReviewSlugs(
                            e.target.checked
                              ? [...reviewSlugs, rt.slug]
                              : reviewSlugs.filter((s) => s !== rt.slug)
                          )
                        }
                      />
                      <span className="font-medium">{rt.name}</span>
                      <span className="text-xs text-foreground-muted">{rt.slug}</span>
                    </label>
                  ))}
                  {reviewTypes.data && reviewTypes.data.length === 0 && (
                    <p className="text-xs text-foreground-muted">
                      Nenhuma revisão configurada na empresa. Use a página de revisões para semear o catálogo.
                    </p>
                  )}
                </div>
              </div>
              <div>
                <Label>merge_policy</Label>
                <Select value={mergePolicy} onChange={(e) => setMergePolicy(e.target.value)}>
                  <option value="manual">manual</option>
                  <option value="auto">auto</option>
                </Select>
              </div>
              <div className="flex items-center gap-2">
                <Button onClick={() => saveConfig.mutate()} disabled={saveConfig.isPending}>
                  {saveConfig.isPending ? "Salvando..." : "Salvar"}
                </Button>
                {configSaved && <span className="text-xs text-success">Salvo ✓</span>}
              </div>
            </div>
          )}
        </CardBody>
      </Card>

      <Modal open={open} title="Nova demanda" onClose={() => setOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            create.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Título</Label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} required />
          </div>
          <div>
            <Label>Descrição</Label>
            <Textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} />
          </div>
          {error && <p className="text-xs text-danger">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" disabled={create.isPending}>{create.isPending ? "Criando..." : "Criar"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <Card>
      <CardBody>
        <p className="text-2xl font-bold">{value}</p>
        <p className="text-xs text-foreground-muted">{label}</p>
      </CardBody>
    </Card>
  );
}

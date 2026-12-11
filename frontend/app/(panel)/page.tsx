"use client";

import { useQuery } from "@tanstack/react-query";
import { FolderOpen, GitPullRequest, Inbox, Rocket } from "lucide-react";
import Link from "next/link";
import { useSession } from "next-auth/react";
import type { ReactNode } from "react";

import { Card, CardBody, CardHeader, EmptyState, Spinner } from "@/components/ui";
import { StatusBadge } from "@/components/status-badge";
import { useApi } from "@/lib/api/use-api";
import { isFailure, isTerminal } from "@/lib/status";

export default function DashboardPage() {
  const { data: session } = useSession();
  const api = useApi();

  const projects = useQuery({ queryKey: ["projects"], queryFn: () => api.listProjects() });
  const projectIds = (projects.data ?? []).map((p) => p.id);

  const demandsByProject = useQuery({
    queryKey: ["demands-by-project", projectIds],
    queryFn: async () => {
      const result: Record<string, Awaited<ReturnType<typeof api.listDemands>>> = {};
      for (const id of projectIds) {
        result[id] = await api.listDemands(id);
      }
      return result;
    },
    enabled: projectIds.length > 0,
  });

  const allDemands = Object.values(demandsByProject.data ?? {}).flat();
  const active = allDemands.filter((d) => !isTerminal(d.status) && !isFailure(d.status));
  const failures = allDemands.filter((d) => isFailure(d.status));
  const approved = allDemands.filter((d) => d.status === "approved");
  const inReview = allDemands.filter((d) => d.status === "in_review");

  if (projects.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-foreground">Dashboard</h1>
        <p className="text-sm text-foreground-muted">
          Bem-vindo, {session?.user?.email}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard icon={<FolderOpen className="h-4 w-4" />} label="Projetos" value={projects.data?.length ?? 0} />
        <StatCard icon={<Rocket className="h-4 w-4" />} label="Demandas ativas" value={active.length} />
        <StatCard icon={<GitPullRequest className="h-4 w-4" />} label="Em revisão humana" value={inReview.length} />
        <StatCard icon={<Inbox className="h-4 w-4" />} label="Aprovadas" value={approved.length} />
      </div>

      {failures.length > 0 && (
        <Card className="border-warning/40">
          <CardHeader title="Precisa de atenção" subtitle="Demandas com falha na esteira ou revisão pediu mudanças" />
          <CardBody>
            <ul className="space-y-2">
              {failures.slice(0, 5).map((d) => (
                <li key={d.id}>
                  <Link href={`/demandas/${d.id}`} className="flex items-center justify-between rounded-lg p-2 hover:bg-surface-2">
                    <span className="text-sm text-foreground">{d.title}</span>
                    <StatusBadge status={d.status} />
                  </Link>
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      )}

      <Card>
        <CardHeader title="Demandas recentes" action={<Link href="/projetos" className="text-xs text-primary hover:underline">Ver projetos</Link>} />
        <CardBody>
          {allDemands.length === 0 ? (
            <EmptyState title="Nenhuma demanda ainda" description="Crie uma demanda para começar" />
          ) : (
            <div className="divide-y divide-edge-soft">
              {allDemands.slice(0, 8).map((d) => (
                <Link key={d.id} href={`/demandas/${d.id}`} className="flex items-center justify-between py-2 hover:bg-surface-2">
                  <div>
                    <p className="text-sm font-medium text-foreground">{d.title}</p>
                    <p className="text-xs text-foreground-muted">{d.sector || "—"}</p>
                  </div>
                  <StatusBadge status={d.status} />
                </Link>
              ))}
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
}

function StatCard({ label, value, icon }: { label: string; value: number; icon: ReactNode }) {
  return (
    <Card>
      <CardBody>
        <div className="flex items-center gap-2 text-foreground-muted">
          {icon}
          <p className="text-xs">{label}</p>
        </div>
        <p className="mt-2 text-2xl font-bold text-foreground">{value}</p>
      </CardBody>
    </Card>
  );
}

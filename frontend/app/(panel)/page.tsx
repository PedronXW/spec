"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useSession } from "next-auth/react";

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
        <h1 className="text-xl font-bold">Dashboard</h1>
        <p className="text-sm text-slate-500">
          Bem-vindo, {session?.user?.email}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Projetos" value={projects.data?.length ?? 0} />
        <StatCard label="Demandas ativas" value={active.length} />
        <StatCard label="Em revisão humana" value={inReview.length} />
        <StatCard label="Aprovadas" value={approved.length} />
      </div>

      {failures.length > 0 && (
        <Card className="border-amber-300">
          <CardHeader title="Precisa de atenção" subtitle="Demandas com falha na esteira ou revisão pediu mudanças" />
          <CardBody>
            <ul className="space-y-2">
              {failures.slice(0, 5).map((d) => (
                <li key={d.id}>
                  <Link href={`/demandas/${d.id}`} className="flex items-center justify-between rounded-md p-2 hover:bg-slate-50 dark:hover:bg-slate-800">
                    <span className="text-sm">{d.title}</span>
                    <StatusBadge status={d.status} />
                  </Link>
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      )}

      <Card>
        <CardHeader title="Demandas recentes" action={<Link href="/projetos" className="text-xs text-blue-600 hover:underline">Ver projetos</Link>} />
        <CardBody>
          {allDemands.length === 0 ? (
            <EmptyState title="Nenhuma demanda ainda" description="Crie uma demanda para começar" />
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {allDemands.slice(0, 8).map((d) => (
                <Link key={d.id} href={`/demandas/${d.id}`} className="flex items-center justify-between py-2 hover:bg-slate-50 dark:hover:bg-slate-800">
                  <div>
                    <p className="text-sm font-medium">{d.title}</p>
                    <p className="text-xs text-slate-500">{d.sector || "—"}</p>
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

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <Card>
      <CardBody>
        <p className="text-2xl font-bold">{value}</p>
        <p className="text-xs text-slate-500">{label}</p>
      </CardBody>
    </Card>
  );
}

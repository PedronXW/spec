"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";

import {
  Button,
  Card,
  CardBody,
  CardHeader,
  Label,
  Select,
  Spinner,
  Textarea,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>();
  const api = useApi();
  const qc = useQueryClient();

  const project = useQuery({ queryKey: ["project", id], queryFn: () => api.getProject(id) });
  const config = useQuery({ queryKey: ["project-config", id], queryFn: () => api.getProjectConfig(id) });
  const members = useQuery({ queryKey: ["project-members", id], queryFn: () => api.listProjectMembers(id) });

  const [processSpec, setProcessSpec] = useState("");
  const [mergePolicy, setMergePolicy] = useState("manual");
  const [batteryLevel, setBatteryLevel] = useState("full");
  const [hydrated, setHydrated] = useState(false);
  const [saved, setSaved] = useState(false);

  // sincroniza o estado com os dados carregados (derived state durante o render)
  if (config.data && !hydrated) {
    setProcessSpec(config.data.process_spec ?? "");
    setMergePolicy(config.data.merge_policy ?? "manual");
    setBatteryLevel(config.data.battery_level ?? "full");
    setHydrated(true);
  }

  const save = useMutation({
    mutationFn: () =>
      api.updateProjectConfig(id, { process_spec: processSpec, merge_policy: mergePolicy, battery_level: batteryLevel }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["project-config", id] });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
  });

  if (project.isLoading || config.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">{project.data?.name}</h1>
        <p className="text-sm text-slate-500">{project.data?.repo_url}</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Configuração do projeto" subtitle="Regras de desenvolvimento/aprovação/revisão" />
          <CardBody>
            <div className="space-y-3">
              <div>
                <Label>process_spec</Label>
                <Textarea value={processSpec} onChange={(e) => setProcessSpec(e.target.value)} rows={4} placeholder="Regras de desenvolvimento, aprovação e revisão..." />
              </div>
              <div>
                <Label>merge_policy</Label>
                <Select value={mergePolicy} onChange={(e) => setMergePolicy(e.target.value)}>
                  <option value="manual">manual</option>
                  <option value="auto">auto</option>
                </Select>
              </div>
              <div>
                <Label>battery_level</Label>
                <Select value={batteryLevel} onChange={(e) => setBatteryLevel(e.target.value)}>
                  <option value="full">full</option>
                  <option value="reduced">reduced</option>
                </Select>
              </div>
              <div className="flex items-center gap-2">
                <Button onClick={() => save.mutate()} disabled={save.isPending}>
                  {save.isPending ? "Salvando..." : "Salvar"}
                </Button>
                {saved && <span className="text-xs text-emerald-600">Salvo ✓</span>}
              </div>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Membros do projeto" />
          <CardBody>
            {members.isLoading ? (
              <Spinner />
            ) : (
              <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                {members.data?.map((m) => (
                  <li key={m.id} className="flex items-center justify-between py-2">
                    <span className="text-sm">{m.email}</span>
                    <span className="text-xs text-slate-500">{m.role}</span>
                  </li>
                ))}
              </ul>
            )}
          </CardBody>
        </Card>
      </div>
    </div>
  );
}

"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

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
import { StatusBadge } from "@/components/status-badge";
import { useApi } from "@/lib/api/use-api";

export default function DemandsPage() {
  const api = useApi();
  const qc = useQueryClient();
  const projects = useQuery({ queryKey: ["projects"], queryFn: () => api.listProjects() });

  const [projectId, setProjectId] = useState("");
  const [hydrated, setHydrated] = useState(false);

  // seleciona o primeiro projeto automaticamente (derived state durante o render)
  if (!projectId && projects.data?.length && !hydrated) {
    setProjectId(projects.data[0].id);
    setHydrated(true);
  }
  const effectiveProjectId = projectId || projects.data?.[0]?.id || "";

  const demands = useQuery({
    queryKey: ["demands", effectiveProjectId],
    queryFn: () => api.listDemands(effectiveProjectId),
    enabled: !!effectiveProjectId,
  });

  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const create = useMutation({
    mutationFn: () => api.createDemand({ title, description, project_id: effectiveProjectId }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["demands", effectiveProjectId] });
      setOpen(false);
      setTitle("");
      setDescription("");
    },
    onError: (e: Error) => setError(e.message),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Demandas</h1>
          <p className="text-sm text-slate-500">Acompanhe e crie demandas de desenvolvimento</p>
        </div>
        <Button onClick={() => setOpen(true)} disabled={!effectiveProjectId}>Nova demanda</Button>
      </div>

      <div className="flex items-center gap-3">
        <Label>Projeto</Label>
        <Select value={effectiveProjectId} onChange={(e) => setProjectId(e.target.value)} className="max-w-xs">
          {projects.data?.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </Select>
      </div>

      {demands.isLoading ? (
        <Spinner />
      ) : demands.data?.length === 0 ? (
        <EmptyState title="Nenhuma demanda neste projeto" description="Crie a primeira demanda" />
      ) : (
        <Card>
          <CardHeader title={`Demandas (${demands.data?.length ?? 0})`} />
          <CardBody>
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {demands.data?.map((d) => (
                <Link key={d.id} href={`/demandas/${d.id}`} className="flex items-center justify-between py-2 hover:bg-slate-50 dark:hover:bg-slate-800">
                  <div>
                    <p className="text-sm font-medium">{d.title}</p>
                    <p className="text-xs text-slate-500">{d.sector || "sem setor"}</p>
                  </div>
                  <StatusBadge status={d.status} />
                </Link>
              ))}
            </div>
          </CardBody>
        </Card>
      )}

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
          {error && <p className="text-xs text-red-600">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" disabled={create.isPending}>{create.isPending ? "Criando..." : "Criar"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

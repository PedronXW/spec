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
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";
import type { DemandType } from "@/lib/types";

export default function ProjectsPage() {
  const api = useApi();
  const qc = useQueryClient();
  const projects = useQuery({ queryKey: ["projects"], queryFn: () => api.listProjects() });

  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [type, setType] = useState<DemandType>("dev");
  const [error, setError] = useState("");

  const create = useMutation({
    mutationFn: () => api.createProject({ name, repo_url: repoUrl, type }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      setOpen(false);
      setName("");
      setRepoUrl("");
      setType("dev");
    },
    onError: (e: Error) => setError(e.message),
  });

  const scan = useMutation({
    mutationFn: (id: string) => api.scanProject(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["projects"] }),
  });

  if (projects.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Projetos</h1>
          <p className="text-sm text-slate-500">Projetos cadastrados na sua empresa</p>
        </div>
        <Button onClick={() => setOpen(true)}>Novo projeto</Button>
      </div>

      {projects.data?.length === 0 ? (
        <EmptyState title="Nenhum projeto" description="Crie seu primeiro projeto" />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {projects.data?.map((p) => (
            <Card key={p.id}>
              <CardHeader
                title={p.name}
                subtitle={p.repo_url}
                action={
                  <Button variant="secondary" onClick={() => scan.mutate(p.id)} disabled={scan.isPending}>
                    {scan.isPending ? "Escaneando..." : "Scan"}
                  </Button>
                }
              />
              <CardBody>
                <p className="mb-2 text-xs text-slate-500">Tipo: {p.type}</p>
                <Link href={`/projetos/${p.id}`} className="text-xs text-blue-600 hover:underline">
                  Ver detalhes e config →
                </Link>
              </CardBody>
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} title="Novo projeto" onClose={() => setOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            create.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Nome</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div>
            <Label>Repo URL (ou caminho local)</Label>
            <Input value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} required placeholder="/tmp/meu-repo" />
          </div>
          <div>
            <Label>Tipo</Label>
            <Select value={type} onChange={(e) => setType(e.target.value as DemandType)}>
              <option value="dev">dev</option>
              <option value="ml">ml</option>
              <option value="data_engineering">data_engineering</option>
            </Select>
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

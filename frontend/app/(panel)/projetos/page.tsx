"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderPlus, ScanLine } from "lucide-react";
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
  const [createRepoMode, setCreateRepoMode] = useState(false);
  const [repoUrl, setRepoUrl] = useState("");
  const [repoName, setRepoName] = useState("");
  const [repoDesc, setRepoDesc] = useState("");
  const [type, setType] = useState<DemandType>("dev");
  const [error, setError] = useState("");

  const create = useMutation({
    mutationFn: () =>
      api.createProject(
        createRepoMode
          ? { name, type, create_repo: { name: repoName, description: repoDesc, private: true } }
          : { name, repo_url: repoUrl, type },
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      setOpen(false);
      setName("");
      setRepoUrl("");
      setRepoName("");
      setRepoDesc("");
      setCreateRepoMode(false);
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
          <h1 className="text-xl font-bold text-foreground">Projetos</h1>
          <p className="text-sm text-foreground-muted">Projetos cadastrados na sua empresa</p>
        </div>
        <Button onClick={() => setOpen(true)}>
          <FolderPlus className="h-4 w-4" />
          Novo projeto
        </Button>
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
                    <ScanLine className="h-4 w-4" />
                    {scan.isPending ? "Escaneando..." : "Scan"}
                  </Button>
                }
              />
              <CardBody>
                <p className="mb-2 text-xs text-foreground-muted">Tipo: {p.type}</p>
                <div className="flex gap-3">
                  <Link href={`/projetos/${p.id}`} className="text-xs text-primary hover:underline">
                    Ver detalhes e config →
                  </Link>
                  <Link href={`/projetos/${p.id}/evidencias`} className="text-xs text-primary hover:underline">
                    Evidências →
                  </Link>
                </div>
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

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={createRepoMode}
              onChange={(e) => setCreateRepoMode(e.target.checked)}
              className="h-4 w-4 rounded border-edge"
            />
            Criar novo repositório (privado)
          </label>

          {createRepoMode ? (
            <>
              <div>
                <Label>Nome do repositório</Label>
                <Input value={repoName} onChange={(e) => setRepoName(e.target.value)} required placeholder="meu-repo" />
              </div>
              <div>
                <Label>Descrição (opcional)</Label>
                <Input value={repoDesc} onChange={(e) => setRepoDesc(e.target.value)} placeholder="Descrição do repositório" />
              </div>
            </>
          ) : (
            <div>
              <Label>Repo URL (ou caminho local)</Label>
              <Input value={repoUrl} onChange={(e) => setRepoUrl(e.target.value)} required placeholder="/tmp/meu-repo" />
            </div>
          )}

          <div>
            <Label>Tipo</Label>
            <Select value={type} onChange={(e) => setType(e.target.value as DemandType)}>
              <option value="dev">dev</option>
              <option value="ml">ml</option>
              <option value="data_engineering">data_engineering</option>
            </Select>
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

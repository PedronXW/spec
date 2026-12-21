"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { useState } from "react";

import {
  Badge,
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
import { severityColor } from "@/lib/status";
import type { ReviewType } from "@/lib/types";

export default function ReviewTypesPage() {
  const api = useApi();
  const qc = useQueryClient();
  const { data: session } = useSession();
  const isManager = ["owner", "admin"].includes(session?.user?.company_role ?? "");
  const reviewTypes = useQuery({ queryKey: ["review-types"], queryFn: () => api.listReviewTypes() });

  const [open, setOpen] = useState(false);
  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [prompt, setPrompt] = useState("");
  const [error, setError] = useState("");

  const [editing, setEditing] = useState<ReviewType | null>(null);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [editPrompt, setEditPrompt] = useState("");
  const [editModel, setEditModel] = useState("");
  const [editTemperature, setEditTemperature] = useState("0");
  const [editEnabled, setEditEnabled] = useState(true);
  const [editSeverities, setEditSeverities] = useState<string[]>([]);

  const [removeTarget, setRemoveTarget] = useState<ReviewType | null>(null);

  const seed = useMutation({
    mutationFn: () => api.seedReviewTypes(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review-types"] }),
  });

  const create = useMutation({
    mutationFn: () =>
      api.createReviewType({ slug, name, description, prompt, blocking_severities: ["high", "critical"] }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["review-types"] });
      setOpen(false);
      setSlug("");
      setName("");
      setDescription("");
      setPrompt("");
      setError("");
    },
    onError: (e: Error) => setError(e.message),
  });

  const toggle = useMutation({
    mutationFn: ({ slug, enabled }: { slug: string; enabled: boolean }) => api.updateReviewType(slug, { enabled }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review-types"] }),
  });

  const update = useMutation({
    mutationFn: () => {
      if (!editing) throw new Error("sem revisão em edição");
      return api.updateReviewType(editing.slug, {
        name: editName,
        description: editDescription,
        prompt: editPrompt,
        model: editModel || null,
        temperature: Number(editTemperature) || 0,
        enabled: editEnabled,
        blocking_severities: editSeverities,
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["review-types"] });
      setEditing(null);
      setError("");
    },
    onError: (e: Error) => setError(e.message),
  });

  const remove = useMutation({
    mutationFn: (slug: string) => api.deleteReviewType(slug),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["review-types"] });
      setRemoveTarget(null);
      setError("");
    },
    onError: (e: Error) => setError(e.message),
  });

  const openEdit = (rt: ReviewType) => {
    setEditing(rt);
    setEditName(rt.name);
    setEditDescription(rt.description ?? "");
    setEditPrompt(rt.prompt);
    setEditModel(rt.model ?? "");
    setEditTemperature(String(rt.temperature ?? 0));
    setEditEnabled(rt.enabled);
    setEditSeverities(rt.blocking_severities ?? []);
    setError("");
  };

  const toggleSeverity = (sev: string) =>
    setEditSeverities((prev) =>
      prev.includes(sev) ? prev.filter((s) => s !== sev) : [...prev, sev]
    );

  if (reviewTypes.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Revisões (empresa)</h1>
          <p className="text-sm text-foreground-muted">Catálogo de revisões da empresa executado na esteira</p>
        </div>
        <div className="flex gap-2">
          {isManager && (
            <Button variant="secondary" onClick={() => seed.mutate()} disabled={seed.isPending}>
              {seed.isPending ? "Semeando..." : "Seed (bases)"}
            </Button>
          )}
          {isManager && <Button onClick={() => setOpen(true)}>Nova revisão</Button>}
        </div>
      </div>

      {reviewTypes.data?.length === 0 ? (
        <EmptyState
          title="Nenhum tipo de revisão"
          description="Rode o seed para criar os 6 tipos base"
          action={isManager ? <Button onClick={() => seed.mutate()}>Seed</Button> : undefined}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {reviewTypes.data?.map((rt) => (
            <Card key={rt.slug}>
              <CardHeader
                title={`${rt.name} (${rt.slug})`}
                subtitle={rt.description}
                action={
                  isManager && (
                    <div className="flex gap-1">
                      <Button variant="ghost" onClick={() => openEdit(rt)}>Editar</Button>
                      <Button variant="ghost" className="text-danger" onClick={() => setRemoveTarget(rt)}>Excluir</Button>
                    </div>
                  )
                }
              />
              <CardBody>
                <div className="mb-2 flex flex-wrap items-center gap-1">
                  {rt.blocking_severities.map((sev: string) => (
                    <Badge key={sev} className={severityColor(sev)}>bloqueia {sev}</Badge>
                  ))}
                  {rt.blocking_severities.length === 0 && <span className="text-xs text-foreground-dim">não bloqueia</span>}
                  {rt.model && <Badge className="bg-surface-2 text-foreground-muted">{rt.model}</Badge>}
                  {!rt.enabled && <Badge className="bg-warning/20 text-warning">desativada</Badge>}
                </div>
                <p className="line-clamp-2 text-xs text-foreground-muted">{rt.prompt}</p>
                {isManager && (
                  <div className="mt-2 flex items-center justify-between">
                    <Button variant="ghost" onClick={() => toggle.mutate({ slug: rt.slug, enabled: !rt.enabled })}>
                      {rt.enabled ? "Desativar" : "Ativar"}
                    </Button>
                  </div>
                )}
              </CardBody>
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} title="Nova revisão" onClose={() => setOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            create.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Slug</Label>
            <Input value={slug} onChange={(e) => setSlug(e.target.value)} required />
          </div>
          <div>
            <Label>Nome</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div>
            <Label>Descrição</Label>
            <Input value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div>
            <Label>Prompt</Label>
            <Textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} rows={3} required />
          </div>
          {error && <p className="text-xs text-danger">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setOpen(false)}>Cancelar</Button>
            <Button type="submit" disabled={create.isPending}>{create.isPending ? "Criando..." : "Criar"}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={!!editing} title={`Editar revisão (${editing?.slug ?? ""})`} onClose={() => setEditing(null)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            update.mutate();
          }}
          className="space-y-3"
        >
          <div>
            <Label>Nome</Label>
            <Input value={editName} onChange={(e) => setEditName(e.target.value)} required />
          </div>
          <div>
            <Label>Descrição</Label>
            <Input value={editDescription} onChange={(e) => setEditDescription(e.target.value)} />
          </div>
          <div>
            <Label>Prompt</Label>
            <Textarea value={editPrompt} onChange={(e) => setEditPrompt(e.target.value)} rows={4} required />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Modelo</Label>
              <Input value={editModel} onChange={(e) => setEditModel(e.target.value)} placeholder="ex.: gpt-4o" />
            </div>
            <div>
              <Label>Temperatura</Label>
              <Input
                type="number"
                step="0.1"
                min="0"
                max="2"
                value={editTemperature}
                onChange={(e) => setEditTemperature(e.target.value)}
              />
            </div>
          </div>
          <div>
            <Label>Severidades que bloqueiam</Label>
            <div className="flex flex-wrap gap-3">
              {["critical", "high", "medium", "low"].map((sev) => (
                <label key={sev} className="flex items-center gap-1.5 text-sm">
                  <input
                    type="checkbox"
                    checked={editSeverities.includes(sev)}
                    onChange={() => toggleSeverity(sev)}
                  />
                  {sev}
                </label>
              ))}
            </div>
          </div>
          <div>
            <Label>Ativa</Label>
            <Select value={editEnabled ? "true" : "false"} onChange={(e) => setEditEnabled(e.target.value === "true")}>
              <option value="true">Ativa</option>
              <option value="false">Desativada</option>
            </Select>
          </div>
          {error && <p className="text-xs text-danger">{error}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setEditing(null)}>Cancelar</Button>
            <Button type="submit" disabled={update.isPending}>{update.isPending ? "Salvando..." : "Salvar"}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={!!removeTarget} title="Excluir revisão" onClose={() => setRemoveTarget(null)}>
        <p className="text-sm text-foreground-muted">
          Excluir <span className="font-medium text-foreground">{removeTarget?.name}</span> ({removeTarget?.slug})?
          O slug será removido da configuração de revisões de todos os projetos da empresa.
        </p>
        {error && <p className="mt-2 text-xs text-danger">{error}</p>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setRemoveTarget(null)}>Cancelar</Button>
          <Button variant="danger" disabled={remove.isPending} onClick={() => removeTarget && remove.mutate(removeTarget.slug)}>
            {remove.isPending ? "Excluindo..." : "Excluir"}
          </Button>
        </div>
      </Modal>
    </div>
  );
}

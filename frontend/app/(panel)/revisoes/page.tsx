"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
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
  Spinner,
  Textarea,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";
import { severityColor } from "@/lib/status";

export default function ReviewTypesPage() {
  const api = useApi();
  const qc = useQueryClient();
  const reviewTypes = useQuery({ queryKey: ["review-types"], queryFn: () => api.listReviewTypes() });

  const [open, setOpen] = useState(false);
  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [prompt, setPrompt] = useState("");
  const [error, setError] = useState("");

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
    },
    onError: (e: Error) => setError(e.message),
  });

  const toggle = useMutation({
    mutationFn: ({ slug, enabled }: { slug: string; enabled: boolean }) => api.updateReviewType(slug, { enabled }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review-types"] }),
  });

  if (reviewTypes.isLoading) return <Spinner />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Revisões automáticas</h1>
          <p className="text-sm text-foreground-muted">Tipos de revisão executados pela bateria na esteira</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => seed.mutate()} disabled={seed.isPending}>
            {seed.isPending ? "Semeando..." : "Seed (bases)"}
          </Button>
          <Button onClick={() => setOpen(true)}>Nova revisão</Button>
        </div>
      </div>

      {reviewTypes.data?.length === 0 ? (
        <EmptyState title="Nenhum tipo de revisão" description="Rode o seed para criar os 6 tipos base" action={<Button onClick={() => seed.mutate()}>Seed</Button>} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {reviewTypes.data?.map((rt) => (
            <Card key={rt.slug}>
              <CardHeader
                title={`${rt.name} (${rt.slug})`}
                subtitle={rt.description}
                action={
                  <Button variant="ghost" onClick={() => toggle.mutate({ slug: rt.slug, enabled: !rt.enabled })}>
                    {rt.enabled ? "Ativar ✓" : "Desativar"}
                  </Button>
                }
              />
              <CardBody>
                <div className="mb-2 flex items-center gap-1">
                  {rt.blocking_severities.map((sev: string) => (
                    <Badge key={sev} className={severityColor(sev)}>bloqueia {sev}</Badge>
                  ))}
                  {rt.blocking_severities.length === 0 && <span className="text-xs text-foreground-dim">não bloqueia</span>}
                </div>
                <p className="line-clamp-2 text-xs text-foreground-muted">{rt.prompt}</p>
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
    </div>
  );
}

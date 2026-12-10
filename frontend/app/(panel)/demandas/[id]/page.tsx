"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";

import { StatusBadge } from "@/components/status-badge";
import {
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  EmptyState,
  Modal,
  Spinner,
  Textarea,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";
import { isTerminal, severityColor } from "@/lib/status";
import type { AcceptanceCriterion, FileChange, ReviewTypeResult, TestResult } from "@/lib/types";

export default function DemandDetailPage() {
  const { id } = useParams<{ id: string }>();
  const api = useApi();
  const qc = useQueryClient();

  const demand = useQuery({
    queryKey: ["demand", id],
    queryFn: () => api.getDemand(id),
    // polling: acompanha a esteira em tempo real enquanto ativa
    refetchInterval: (q) => {
      const d = q.state.data;
      if (!d) return 5000;
      return isTerminal(d.status) || ["verified_failed", "pr_failed", "review_failed"].includes(d.status) ? false : 5000;
    },
  });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["demand", id] });

  const start = useMutation({ mutationFn: () => api.startDemand(id), onSuccess: invalidate });
  const previewStart = useMutation({ mutationFn: () => api.previewStart(id), onSuccess: invalidate });
  const previewStop = useMutation({ mutationFn: () => api.previewStop(id), onSuccess: invalidate });
  const reviewStart = useMutation({ mutationFn: () => api.reviewStart(id), onSuccess: invalidate });
  const reviewApprove = useMutation({ mutationFn: () => api.reviewApprove(id), onSuccess: invalidate });

  const [rejectOpen, setRejectOpen] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [rejectError, setRejectError] = useState("");
  const reviewReject = useMutation({
    mutationFn: () => api.reviewReject(id, feedback),
    onSuccess: () => {
      invalidate();
      setRejectOpen(false);
      setFeedback("");
    },
    onError: (e: Error) => setRejectError(e.message),
  });

  if (demand.isLoading) return <Spinner />;
  const d = demand.data;
  if (!d) return <EmptyState title="Demanda não encontrada" />;

  const canStart = d.status === "created";
  const canReviewStart = d.status === "reviewed";
  const canApprove = d.status === "in_review";
  const previewRunning = d.preview?.status === "running";
  const hasPR = !!d.pr?.url;

  const sector = String(d.classification?.sector ?? "—");
  const projectName = String(d.classification?.project ?? "—");
  const demandType = String(d.classification?.type ?? "—");
  const processSpec = String((d.knowledge as Record<string, unknown>)?.process_spec ?? "");

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold">{d.title}</h1>
            <StatusBadge status={d.status} />
          </div>
          <p className="mt-1 text-sm text-slate-500">{d.description}</p>
        </div>
        <div className="flex gap-2">
          {canStart && (
            <Button onClick={() => start.mutate()} disabled={start.isPending}>
              {start.isPending ? "Iniciando..." : "Iniciar desenvolvimento"}
            </Button>
          )}
          {canReviewStart && (
            <Button onClick={() => reviewStart.mutate()} disabled={reviewStart.isPending}>
              Iniciar revisão humana
            </Button>
          )}
        </div>
      </div>

      {/* Timeline */}
      <Card>
        <CardHeader title="Timeline da esteira" />
        <CardBody>
          <ol className="flex flex-wrap items-center gap-1">
            {d.status_history.map((s: string, i: number) => (
              <li key={i} className="flex items-center gap-1">
                <Badge className="bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300">{s}</Badge>
                {i < d.status_history.length - 1 && <span className="text-slate-300">→</span>}
              </li>
            ))}
          </ol>
        </CardBody>
      </Card>

      {/* PR */}
      {hasPR && (
        <Card className="border-teal-200 dark:border-teal-800">
          <CardHeader title="Pull Request" />
          <CardBody>
            <div className="flex items-center gap-3">
              <Badge className="bg-teal-100 text-teal-700 dark:bg-teal-900 dark:text-teal-300">PR aberto</Badge>
              <span className="text-sm">{d.pr?.branch}</span>
              <span className="text-sm text-blue-600">{d.pr?.url}</span>
            </div>
          </CardBody>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Classificação + conhecimento */}
        <Card>
          <CardHeader title="Classificação" />
          <CardBody className="space-y-2 text-sm">
            <p><span className="text-slate-500">Setor:</span> {sector}</p>
            <p><span className="text-slate-500">Projeto:</span> {projectName}</p>
            <p><span className="text-slate-500">Tipo:</span> {demandType}</p>
            {processSpec && (
              <div className="rounded-md bg-slate-50 p-2 text-xs dark:bg-slate-800">
                <span className="font-medium">process_spec:</span> {processSpec}
              </div>
            )}
          </CardBody>
        </Card>

        {/* Plano + ACs */}
        <Card>
          <CardHeader title="Plano e critérios de aceite" />
          <CardBody>
            {d.plan && <p className="mb-3 text-sm">{d.plan}</p>}
            <ul className="space-y-1">
              {d.acceptance_criteria?.map((ac: AcceptanceCriterion) => (
                <li key={ac.id} className="text-sm">
                  <span className="font-mono text-xs text-slate-500">{ac.id}</span> {ac.description}
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      </div>

      {/* Implementação + testes */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Implementação" subtitle={`${d.implementation?.files?.length ?? 0} arquivo(s)`} />
          <CardBody>
            <FileList files={d.implementation?.files ?? []} />
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Testes" subtitle="Resultado da verificação por AC" />
          <CardBody>
            <div className="mb-3 space-y-1">
              {d.test_results?.map((t: TestResult) => (
                <div key={t.ac_id} className="flex items-center justify-between text-sm">
                  <span className="font-mono text-xs">{t.ac_id}</span>
                  <Badge className={t.status === "ok" ? "bg-emerald-100 text-emerald-700" : "bg-red-100 text-red-700"}>
                    {t.status === "ok" ? "✓ ok" : `✗ ${t.detail}`}
                  </Badge>
                </div>
              ))}
            </div>
            <FileList files={d.tests?.files ?? []} showAc />
          </CardBody>
        </Card>
      </div>

      {/* Revisão automática */}
      {d.review_results?.length > 0 && (
        <Card>
          <CardHeader title="Revisão automática" subtitle={`Veredito: ${d.review_verdict}`} />
          <CardBody className="space-y-4">
            {d.review_results.map((r: ReviewTypeResult, i: number) => (
              <ReviewBlock key={i} result={r} />
            ))}
          </CardBody>
        </Card>
      )}

      {/* Preview */}
      <Card>
        <CardHeader
          title="Preview"
          action={
            previewRunning ? (
              <Button variant="danger" onClick={() => previewStop.mutate()} disabled={previewStop.isPending}>
                Parar preview
              </Button>
            ) : (
              <Button variant="secondary" onClick={() => previewStart.mutate()} disabled={previewStart.isPending || !["pr_ready", "reviewed", "in_review"].includes(d.status)}>
                Iniciar preview
              </Button>
            )
          }
        />
        <CardBody>
          {d.preview?.status === "running" ? (
            <div className="space-y-1 text-sm">
              <p><span className="text-slate-500">URL:</span> <span className="text-blue-600">{d.preview.url}</span></p>
              <p><span className="text-slate-500">Token:</span> <code className="rounded bg-slate-100 px-1 text-xs dark:bg-slate-800">{d.preview.token}</code></p>
              <p><span className="text-slate-500">Status:</span> running</p>
            </div>
          ) : (
            <p className="text-sm text-slate-500">Preview não iniciado.</p>
          )}
        </CardBody>
      </Card>

      {/* Review humano */}
      {canApprove && (
        <Card className="border-blue-200 dark:border-blue-800">
          <CardHeader title="Revisão humana" subtitle="Aprove ou rejeite a demanda" />
          <CardBody className="flex gap-3">
            <Button onClick={() => reviewApprove.mutate()} disabled={reviewApprove.isPending}>
              {reviewApprove.isPending ? "Aprovando..." : "Aprovar"}
            </Button>
            <Button variant="danger" onClick={() => setRejectOpen(true)}>Rejeitar</Button>
          </CardBody>
        </Card>
      )}

      {(d.status === "approved" || d.status === "rejected") && (
        <Card className={d.status === "approved" ? "border-green-200 dark:border-green-800" : "border-red-200 dark:border-red-800"}>
          <CardHeader
            title="Resultado da revisão humana"
            subtitle={d.status === "approved" ? "Demanda aprovada" : "Demanda rejeitada"}
          />
          <CardBody>
            <p className="text-sm">
              {d.status === "approved"
                ? `Aprovada com merge ${(d.review as { merge_result?: string })?.merge_result ?? "—"}.`
                : `Rejeitada: ${(d.review as { feedback?: string })?.feedback ?? "sem feedback."}`}
            </p>
          </CardBody>
        </Card>
      )}

      <Modal open={rejectOpen} title="Rejeitar demanda" onClose={() => setRejectOpen(false)}>
        <div className="space-y-3">
          <Textarea value={feedback} onChange={(e) => setFeedback(e.target.value)} rows={4} placeholder="Feedback para o time de desenvolvimento..." />
          {rejectError && <p className="text-xs text-red-600">{rejectError}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setRejectOpen(false)}>Cancelar</Button>
            <Button variant="danger" onClick={() => reviewReject.mutate()} disabled={reviewReject.isPending || !feedback.trim()}>
              {reviewReject.isPending ? "Rejeitando..." : "Rejeitar"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

function FileList({ files, showAc }: { files: (FileChange & { ac_id?: string })[]; showAc?: boolean }) {
  const [expanded, setExpanded] = useState<string | null>(null);
  if (!files.length) return <p className="text-sm text-slate-500">—</p>;
  return (
    <ul className="space-y-1">
      {files.map((f) => (
        <li key={f.path}>
          <button className="text-left text-xs text-blue-600 hover:underline" onClick={() => setExpanded(expanded === f.path ? null : f.path)}>
            {showAc && f.ac_id && <span className="mr-1 font-mono text-slate-400">{f.ac_id}</span>}
            {f.path}
          </button>
          {expanded === f.path && (
            <pre className="mt-1 max-h-48 overflow-auto rounded bg-slate-50 p-2 text-[11px] dark:bg-slate-800">{f.content}</pre>
          )}
        </li>
      ))}
    </ul>
  );
}

function ReviewBlock({ result }: { result: ReviewTypeResult }) {
  return (
    <div className="rounded-md border border-slate-100 p-3 dark:border-slate-800">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm font-medium">{result.slug}</span>
        <Badge className={result.verdict === "approved" ? "bg-emerald-100 text-emerald-700" : "bg-amber-100 text-amber-700"}>
          {result.verdict === "approved" ? "aprovado" : "mudanças necessárias"}
        </Badge>
      </div>
      <ul className="space-y-1">
        {result.findings.map((f, i) => (
          <li key={i} className="flex items-start gap-2 text-xs">
            <Badge className={severityColor(f.severity)}>{f.severity}</Badge>
            <span className="text-slate-500">{f.file && `${f.file}: `}</span>
            <span>{f.issue}</span>
          </li>
        ))}
        {result.findings.length === 0 && <li className="text-xs text-slate-400">Sem achados</li>}
      </ul>
    </div>
  );
}

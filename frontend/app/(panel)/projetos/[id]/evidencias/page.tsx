"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";

import {
  Button,
  Card,
  CardBody,
  CardHeader,
  EmptyState,
  Input,
  Label,
  Spinner,
} from "@/components/ui";
import { useApi } from "@/lib/api/use-api";

export default function EvidencePage() {
  const { id } = useParams<{ id: string }>();
  const api = useApi();
  const [runId, setRunId] = useState("");
  const [submitted, setSubmitted] = useState("");

  const events = useQuery({
    queryKey: ["events", id, submitted],
    queryFn: () => api.listEvents(id, submitted || undefined),
  });
  const evidence = useQuery({
    queryKey: ["evidence", id, submitted],
    queryFn: () => api.getRunEvidence(id, submitted),
    enabled: Boolean(submitted),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-foreground">Evidências</h1>
        <p className="text-sm text-foreground-muted">
          Eventos e evidence pack por run
        </p>
      </div>

      <Card>
        <CardBody className="flex flex-wrap items-end gap-3">
          <div className="min-w-64 flex-1">
            <Label>Run ID</Label>
            <Input
              value={runId}
              onChange={(e) => setRunId(e.target.value)}
              placeholder="run id (opcional para listar eventos)"
            />
          </div>
          <Button onClick={() => setSubmitted(runId.trim())}>Buscar</Button>
        </CardBody>
      </Card>

      {events.isLoading ? (
        <Spinner />
      ) : (
        <Card>
          <CardHeader
            title="Eventos"
            subtitle={`${events.data?.length ?? 0} evento(s)`}
          />
          <CardBody>
            {events.data?.length ? (
              <ul className="space-y-2 text-sm">
                {events.data.map((event) => (
                  <li key={event.id} className="rounded border border-border p-2">
                    <span className="font-mono text-xs text-primary">
                      {event.type}
                    </span>
                    <span className="ml-2 text-xs text-foreground-muted">
                      {event.actor} · {event.run_id || "sem run"}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState title="Nenhum evento" description="Informe um run ou aguarde entregas" />
            )}
          </CardBody>
        </Card>
      )}

      {submitted ? (
        evidence.isLoading ? (
          <Spinner />
        ) : evidence.data ? (
          <div className="space-y-4">
            <Card>
              <CardHeader
                title="Evidence pack"
                subtitle={`run ${evidence.data.run_id}`}
              />
              <CardBody>
                <p className="text-sm">
                  Status:{" "}
                  <span className="font-semibold">
                    {evidence.data.verdict?.status ?? "sem veredito"}
                  </span>
                </p>
                <p className="mt-1 text-xs text-foreground-muted">
                  {evidence.data.events.length} evento(s),{" "}
                  {evidence.data.artifacts.length} artefato(s)
                </p>
              </CardBody>
            </Card>

            <Card>
              <CardHeader title="Artefatos" />
              <CardBody>
                {evidence.data.artifacts.length ? (
                  <ul className="space-y-1 text-sm">
                    {evidence.data.artifacts.map((artifact, index) => (
                      <li key={index} className="font-mono text-xs">
                        {String(artifact.path ?? "?")}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-foreground-muted">Sem artefatos</p>
                )}
              </CardBody>
            </Card>

            {evidence.data.verdict?.findings?.length ? (
              <Card>
                <CardHeader title="Achados" />
                <CardBody>
                  <ul className="space-y-2 text-sm">
                    {evidence.data.verdict.findings.map((finding, index) => (
                      <li key={index}>
                        <span className="font-semibold">
                          [{finding.severity}] {finding.file}
                        </span>{" "}
                        {finding.issue}
                      </li>
                    ))}
                  </ul>
                </CardBody>
              </Card>
            ) : null}
          </div>
        ) : (
          <EmptyState title="Sem evidence" description="Run não encontrado" />
        )
      ) : null}
    </div>
  );
}

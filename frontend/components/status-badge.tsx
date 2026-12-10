"use client";

import { Badge } from "./ui";
import { statusMeta } from "@/lib/status";
import type { DemandStatus } from "@/lib/types";

export function StatusBadge({ status }: { status: DemandStatus | string }) {
  const meta = statusMeta(status);
  return (
    <Badge className={meta.color}>
      <span className={`h-1.5 w-1.5 rounded-full ${meta.dot}`} />
      {meta.label}
    </Badge>
  );
}

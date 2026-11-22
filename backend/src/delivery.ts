// ---------------------------------------------------------------------------
// Delivery summary — artefato que a software house mostra ao cliente
// ---------------------------------------------------------------------------

export interface ProofResultItem {
  acId: string;
  ok: boolean;
  reason?: string;
}

export interface DeliveryFeature {
  id: string;
  title: string;
  acs: string[];
}

export interface DeliveryOptionsAdvanced {
  strategy?: 'strict-tdd' | 'verification';
  phases?: Array<{ phase: string; status: string }>;
  changedFiles?: string[];
}

export function buildDeliverySummary(
  feature: DeliveryFeature,
  proofResults: ProofResultItem[],
  changedFiles: string[],
): string {
  return buildDeliverySummaryAdvanced(feature, proofResults, { changedFiles });
}

export function buildDeliverySummaryAdvanced(
  feature: DeliveryFeature,
  proofResults: ProofResultItem[],
  opts: DeliveryOptionsAdvanced = {},
): string {
  const lines: string[] = [`# Delivery — ${feature.id}: ${feature.title}`, ''];

  const proven = proofResults.filter((p) => p.ok).length;
  const total = feature.acs.length;
  const pct = total === 0 ? 0 : Math.round((proven / total) * 100);

  lines.push(`Provado: **${proven}/${total} ACs (${pct}%)**`);
  if (opts.strategy) lines.push(`Estratégia de teste: ${opts.strategy}`);
  lines.push('');
  lines.push('| AC | Resultado | Detalhe |');
  lines.push('|----|-----------|---------|');
  for (const ac of feature.acs) {
    const r = proofResults.find((p) => p.acId === ac);
    const status = r?.ok ? '✅ passou' : '❌ falhou';
    const detail = r?.reason && r.reason !== 'ok' ? r.reason : 'teste de aceite';
    lines.push(`| ${ac} | ${status} | ${detail} |`);
  }

  const files = opts.changedFiles ?? [];
  if (files.length > 0) {
    lines.push('');
    lines.push('## Arquivos alterados');
    lines.push('');
    for (const file of files) lines.push(`- ${file}`);
  }

  if (opts.phases && opts.phases.length > 0) {
    lines.push('');
    lines.push('## Fases executadas');
    lines.push('');
    for (const p of opts.phases) lines.push(`- ${p.phase}: ${p.status}`);
  }

  lines.push('');
  lines.push('_Gerado por Specs — veredito mecânico (exit code)._');
  return lines.join('\n');
}
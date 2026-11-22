export type AcAssessment = {
  acId: string;
  measurable: boolean;
  vague: boolean;
  inferredText?: string;
};

export type F0Status = 'pending' | 'answered' | 'stalled';

export class F0AmbiguousError extends Error {
  override readonly name = 'F0AmbiguousError';

  constructor(message: string) {
    super(message);
  }
}

const CONCRETE_VERBS = [
  'retorna',
  'retornar',
  'apresenta',
  'apresentar',
  'mostra',
  'mostrar',
  'aceita',
  'aceitar',
  'recusa',
  'recusar',
  'bloqueia',
  'bloquear',
  'valida',
  'validar',
  'exibe',
  'exibir',
  'erro',
  'exige',
  'exigir',
  'notifica',
  'notificar',
  'permite',
  'permitir',
  'rejeita',
  'rejeitar',
];

const VAGUE_WORDS = [
  'bonito',
  'rápido',
  'rápida',
  'fluido',
  'fluida',
  'melhor',
  'bom',
  'boa',
  'intuitivo',
  'intuitiva',
  'agradável',
  'moderno',
  'moderna',
];

export function assessAc(text: string, acId: string): AcAssessment {
  const normalized = text.trim().toLowerCase();

  if (normalized.length < 12) {
    return { acId, measurable: false, vague: true };
  }

  const hasConcreteVerb = CONCRETE_VERBS.some((verb) => normalized.includes(verb));
  const hasVagueWord = VAGUE_WORDS.some((word) => normalized.includes(word));
  const hasComparablePredicate =
    /(mensagem|valor|estado|erro|esperado|quando|se |caso )/.test(normalized);

  const measurable = hasConcreteVerb || hasComparablePredicate;
  const vague = !hasConcreteVerb || hasVagueWord;

  return { acId, measurable, vague };
}

export function consolidateQuestions(assessments: AcAssessment[]): string {
  const vague = assessments.filter((a) => a.vague);
  const inferable = assessments.filter((a) => !a.vague && a.inferredText !== undefined);

  const lines: string[] = [];

  if (vague.length > 0) {
    lines.push('Perguntas pendentes para as ACs vagas:');
    vague.forEach((a, index) => {
      const letter = String.fromCharCode(65 + index);
      lines.push(`${letter}) ${a.acId}: o que exatamente deve acontecer? Descreva o resultado esperado.`);
    });
  }

  if (inferable.length > 0) {
    lines.push('ACs inferíveis — responda CONFIRMA para aceitar a inferência:');
    for (const a of inferable) {
      lines.push(`- ${a.acId}: ${a.inferredText}`);
    }
  }

  return lines.join('\n');
}

export function refineAc(acId: string, vagueText: string): string {
  const normalized = vagueText.trim();

  if (normalized.length < 2) {
    return `[${acId}] AC exige descrição detalhada: ${vagueText}`;
  }

  const short = normalized.length > 40 ? `${normalized.slice(0, 40)}…` : normalized;

  let refined = `[${acId}] ${short} deve apresentar mensagem de erro quando o resultado esperado não for encontrado.`;
  if (refined.length > 120) {
    refined = `${refined.slice(0, 117)}…`;
  }
  return refined;
}
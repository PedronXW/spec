import { describe, expect, it } from 'vitest';
import {
  parseAssumptions,
  parseCriteria,
  parsePhase,
  parseReviews,
  parseTrace,
  parseTsv,
  serializeTsv,
  TsvFieldError,
  validateNoTabs,
} from '../src/tsv';

describe('parseTsv', () => {
  it('splits lines and columns', () => {
    expect(parseTsv('a\tb\nc\td')).toEqual([
      ['a', 'b'],
      ['c', 'd'],
    ]);
  });

  it('ignores blank lines', () => {
    expect(parseTsv('a\tb\n\nc\td\n')).toEqual([
      ['a', 'b'],
      ['c', 'd'],
    ]);
  });

  it('keeps comment lines for the caller to decide', () => {
    expect(parseTsv('# header\na\tb')).toEqual([['# header'], ['a', 'b']]);
  });
});

describe('serializeTsv', () => {
  it('joins columns with tabs and rows with newlines', () => {
    expect(
      serializeTsv([
        ['a', 'b'],
        ['c', 'd'],
      ]),
    ).toBe('a\tb\nc\td');
  });
});

describe('validateNoTabs', () => {
  it('returns true for clean values', () => {
    expect(validateNoTabs('AC-001')).toBe(true);
  });

  it('throws TsvFieldError on tabs', () => {
    expect(() => validateNoTabs('a\tb')).toThrow(TsvFieldError);
  });

  it('throws TsvFieldError on newlines', () => {
    expect(() => validateNoTabs('a\nb')).toThrow(TsvFieldError);
  });
});

describe('parseCriteria', () => {
  it('parses rows with 4 columns and AC- ids', () => {
    const rows = parseTsv('AC-001\tU-001\tDesc\tT-SPEC\nAC-002\tU-001\tDesc2\tT-1');
    expect(parseCriteria(rows)).toEqual([
      { acId: 'AC-001', storyId: 'U-001', description: 'Desc', owner: 'T-SPEC' },
      { acId: 'AC-002', storyId: 'U-001', description: 'Desc2', owner: 'T-1' },
    ]);
  });

  it('ignores comment lines', () => {
    const rows = parseTsv('# acId\tstoryId\tdescription\towner\nAC-001\tU-001\tDesc\tT-SPEC');
    expect(parseCriteria(rows)).toEqual([
      { acId: 'AC-001', storyId: 'U-001', description: 'Desc', owner: 'T-SPEC' },
    ]);
  });

  it('filters rows without AC- ids', () => {
    const rows = parseTsv('X-001\tU-001\tDesc\tT-SPEC\nAC-001\tU-001\tDesc\tT-SPEC');
    expect(parseCriteria(rows)).toEqual([
      { acId: 'AC-001', storyId: 'U-001', description: 'Desc', owner: 'T-SPEC' },
    ]);
  });

  it('skips rows with wrong column count', () => {
    const rows = parseTsv('AC-001\tU-001\tDesc\nAC-002\tU-001\tDesc2\tT-1');
    expect(parseCriteria(rows)).toEqual([
      { acId: 'AC-002', storyId: 'U-001', description: 'Desc2', owner: 'T-1' },
    ]);
  });
});

describe('parseTrace', () => {
  it('parses 6-column rows and converts strict', () => {
    const rows = parseTsv('AC-001\tpnpm test\tT-1\tproven\tabc123\t1\nAC-002\tpnpm test\tT-1\tpending\tdef456\t0');
    expect(parseTrace(rows)).toEqual([
      { acId: 'AC-001', testCommand: 'pnpm test', taskId: 'T-1', status: 'proven', sha: 'abc123', strict: 1 },
      { acId: 'AC-002', testCommand: 'pnpm test', taskId: 'T-1', status: 'pending', sha: 'def456', strict: 0 },
    ]);
  });

  it('defaults strict to 0 for 5-column rows', () => {
    const rows = parseTsv('AC-001\tpnpm test\tT-1\tproven\tabc123');
    expect(parseTrace(rows)).toEqual([
      { acId: 'AC-001', testCommand: 'pnpm test', taskId: 'T-1', status: 'proven', sha: 'abc123', strict: 0 },
    ]);
  });

  it('ignores comment lines and non-AC ids', () => {
    const rows = parseTsv(
      '# acId\ttestCommand\ttaskId\tstatus\tsha\tstrict\nX-001\tcmd\tT-1\tproven\tsha\t1\nAC-001\tcmd\tT-1\tproven\tsha\t1',
    );
    expect(parseTrace(rows)).toEqual([
      { acId: 'AC-001', testCommand: 'cmd', taskId: 'T-1', status: 'proven', sha: 'sha', strict: 1 },
    ]);
  });
});

describe('parseAssumptions', () => {
  it('parses A- and Q- ids', () => {
    const rows = parseTsv('A-001\tA\topen\ttext\nQ-001\tQ\tconfirmed\ttext2');
    expect(parseAssumptions(rows)).toEqual([
      { id: 'A-001', kind: 'A', status: 'open', text: 'text' },
      { id: 'Q-001', kind: 'Q', status: 'confirmed', text: 'text2' },
    ]);
  });

  it('filters non A-/Q- ids and comments', () => {
    const rows = parseTsv('# id\tkind\tstatus\ttext\nX-001\tA\topen\ttext\nA-001\tA\topen\ttext');
    expect(parseAssumptions(rows)).toEqual([
      { id: 'A-001', kind: 'A', status: 'open', text: 'text' },
    ]);
  });
});

describe('parseReviews', () => {
  it('parses 8-column rows with T- ids', () => {
    const rows = parseTsv('T-1\topen\talice\tsha\t2026-01-01\tnot-run\tnot-run\t0');
    expect(parseReviews(rows)).toEqual([
      { taskId: 'T-1', status: 'open', reviewer: 'alice', sha: 'sha', when: '2026-01-01', auto: 'not-run', deep: 'not-run', fixes: 0 },
    ]);
  });

  it('filters non T- ids and comments', () => {
    const rows = parseTsv(
      '# taskId\tstatus\treviewer\tsha\twhen\tauto\tdeep\tfixes\nF-1\topen\ta\tsha\twhen\tnot-run\tnot-run\t0\nT-1\tapproved\tb\tsha\twhen\tauto-ok\tapproved\t2',
    );
    expect(parseReviews(rows)).toEqual([
      { taskId: 'T-1', status: 'approved', reviewer: 'b', sha: 'sha', when: 'when', auto: 'auto-ok', deep: 'approved', fixes: 2 },
    ]);
  });
});

describe('parsePhase', () => {
  it('parses valid phases', () => {
    const rows = parseTsv('spec\tpending\ntests\tdone');
    expect(parsePhase(rows)).toEqual([
      { phase: 'spec', status: 'pending' },
      { phase: 'tests', status: 'done' },
    ]);
  });

  it('filters unknown phases and comments', () => {
    const rows = parseTsv('# phase\tstatus\nunknown\tpending\nspec\tpending');
    expect(parsePhase(rows)).toEqual([{ phase: 'spec', status: 'pending' }]);
  });
});

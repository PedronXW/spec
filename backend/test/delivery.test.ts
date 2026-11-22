import { describe, it, expect } from 'vitest';
import { buildDeliverySummary, buildDeliverySummaryAdvanced } from '../src/delivery.js';

describe('buildDeliverySummary', () => {
  it('gera markdown com título, ACs e arquivos', () => {
    const md = buildDeliverySummary(
      { id: 'F-001', title: 'Login', acs: ['AC-001', 'AC-002'] },
      [
        { acId: 'AC-001', ok: true },
        { acId: 'AC-002', ok: false },
      ],
      ['src/login.ts', 'src/login.test.ts'],
    );
    expect(md).toContain('# Delivery — F-001: Login');
    expect(md).toContain('AC-001');
    expect(md).toContain('✅ passou');
    expect(md).toContain('❌ falhou');
    expect(md).toContain('src/login.ts');
  });
});

describe('buildDeliverySummaryAdvanced', () => {
  it('inclui stats, estratégia, fases e detalhe por AC', () => {
    const md = buildDeliverySummaryAdvanced(
      { id: 'F-001', title: 'Login', acs: ['AC-001', 'AC-002'] },
      [
        { acId: 'AC-001', ok: true },
        { acId: 'AC-002', ok: false, reason: 'skipped-not-proof' },
      ],
      {
        strategy: 'strict-tdd',
        phases: [{ phase: 'spec', status: 'done' }, { phase: 'review', status: 'done' }],
        changedFiles: ['src/login.ts'],
      },
    );
    expect(md).toContain('1/2 ACs (50%)');
    expect(md).toContain('Estratégia de teste: strict-tdd');
    expect(md).toContain('skipped-not-proof');
    expect(md).toContain('spec: done');
    expect(md).toContain('_Gerado por Specs');
  });

  it('pct 0 com nenhuma AC', () => {
    const md = buildDeliverySummaryAdvanced({ id: 'F-002', title: 'X', acs: [] }, []);
    expect(md).toContain('0/0 ACs (0%)');
  });
});
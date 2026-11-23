import { describe, it, expect } from 'vitest';
import { webDashboardHtml } from '../src/web.js';

describe('web dashboard', () => {
  it('contém as rotas da API consumidas', () => {
    const html = webDashboardHtml();
    expect(html).toContain('/auth/login');
    expect(html).toContain('/notifications/stream');
  });
});

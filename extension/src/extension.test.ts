import { describe, it, expect } from 'vitest';
import { panelHtml } from './panel';

describe('panelHtml', () => {
  it('contém a URL da web UI do specs serve', () => {
    const html = panelHtml('http://localhost:7373');
    expect(html).toContain('http://localhost:7373');
  });
});
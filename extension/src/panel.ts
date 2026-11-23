export function panelHtml(baseUrl: string): string {
  // A extensão carrega o dashboard do BACKEND (fonte de verdade), com login e fluxo.
  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-src ${baseUrl};">
<style>
  html, body { height: 100%; margin: 0; }
  #fallback { padding: 1rem; font-family: sans-serif; }
  iframe { width: 100%; height: 100%; border: none; }
</style>
</head>
<body>
  <div id="fallback">O backend do specs não está acessível em <code>${baseUrl}</code>. Rode o backend (SPECS_PORT=7373) e execute o comando novamente.</div>
  <iframe src="${baseUrl}/dashboard" onload="document.getElementById('fallback').style.display='none'"></iframe>
</body>
</html>`;
}
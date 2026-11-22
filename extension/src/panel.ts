export function panelHtml(baseUrl: string): string {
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
  <div id="fallback">A web UI do specs não está acessível. Rode <code>specs serve</code> e execute o comando novamente.</div>
  <iframe src="${baseUrl}" onload="document.getElementById('fallback').style.display='none'"></iframe>
</body>
</html>`;
}
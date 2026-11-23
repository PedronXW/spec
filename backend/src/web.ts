// ---------------------------------------------------------------------------
// Web dashboard — HTML + vanilla JS (sem libs) consumindo a mesma API autenticada.
// O script é um template literal TS: qualquer `\n` dentro de strings JS inline
// precisa ser `\\n` para não quebrar o HTML gerado.
// ---------------------------------------------------------------------------

const DASHBOARD_SCRIPT = `
(function () {
  'use strict';
  var token = '';
  var projectId = '';

  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function log(msg) {
    var li = document.createElement('li');
    li.textContent = msg;
    $('notifications').appendChild(li);
  }

  async function api(path, opts) {
    var headers = { authorization: 'Bearer ' + token };
    if (opts && opts.body) headers['content-type'] = 'application/json';
    var res = await fetch(path, {
      method: (opts && opts.method) || 'GET',
      headers: headers,
      body: opts && opts.body
    });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  }

  async function login() {
    var email = $('email').value;
    var password = $('password').value;
    var res = await fetch('/auth/login', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email: email, password: password })
    });
    var data = await res.json();
    if (!res.ok || !data.token) {
      $('status').textContent = 'Falha no login: ' + (data.reason || 'erro');
      return;
    }
    token = data.token;
    $('status').textContent = 'Conectado como ' + data.user.email;
    await loadOrg();
    connectSse();
  }

  async function loadOrg() {
    var data = await api('/orgs/acme');
    var org = data.org;
    var projects = data.projects || [];
    $('org').textContent = org.name + ' (' + org.slug + ')';
    var sel = $('project');
    sel.innerHTML = '';
    projects.forEach(function (p) {
      var opt = document.createElement('option');
      opt.value = p.id;
      opt.textContent = p.name;
      sel.appendChild(opt);
    });
    if (projects.length > 0) {
      projectId = projects[0].id;
      sel.value = projectId;
      await loadFeatures();
    }
  }

  async function loadFeatures() {
    var list = await api('/projects/' + projectId + '/features');
    renderFeatures(list);
  }

  function renderFeatures(list) {
    var tbody = $('features');
    tbody.innerHTML = '';
    list.forEach(function (f) {
      var tr = document.createElement('tr');
      tr.innerHTML =
        '<td>' + esc(f.fid) + '</td>' +
        '<td>' + esc(f.title) + '</td>' +
        '<td>' + esc(f.status) + '</td>' +
        '<td>' + (f.acs ? f.acs.length : 0) + '</td>' +
        '<td>' + buttons(f) + '</td>';
      tbody.appendChild(tr);
    });
  }

  function buttons(f) {
    return '<button data-action="start" data-id="' + esc(f.id) + '">Iniciar</button> ' +
      '<button data-action="build" data-id="' + esc(f.id) + '">Build ok</button> ' +
      '<button data-action="approve" data-id="' + esc(f.id) + '">Aprovar</button> ' +
      '<button data-action="deliver" data-id="' + esc(f.id) + '">Entregar</button>';
  }

  async function act(id, action) {
    var path = '/features/' + id;
    var body = '{}';
    if (action === 'build') { path += '/build-report'; body = JSON.stringify({ ok: true }); }
    else if (action === 'approve') { path += '/approve'; }
    else if (action === 'deliver') { path += '/deliver'; body = JSON.stringify({ sha: 'abc123' }); }
    else { path += '/start'; }
    try {
      await api(path, { method: 'POST', body: body });
      log('Ação ' + action + ' em ' + id + ' ok');
      await loadFeatures();
    } catch (e) {
      log('Erro em ' + action + ': ' + e.message);
    }
  }

  async function connectSse() {
    try {
      var res = await fetch('/notifications/stream', { headers: { authorization: 'Bearer ' + token } });
      if (!res.ok || !res.body) throw new Error('SSE HTTP ' + res.status);
      var reader = res.body.getReader();
      var decoder = new TextDecoder();
      var buffer = '';
      while (true) {
        var r = await reader.read();
        if (r.done) { log('SSE encerrado'); break; }
        buffer += decoder.decode(r.value, { stream: true });
        var blocks = buffer.split('\\n\\n');
        buffer = blocks.pop() || '';
        blocks.forEach(handleBlock);
      }
    } catch (e) {
      log('SSE erro: ' + e.message);
    }
  }

  function handleBlock(block) {
    var type = '';
    var data = {};
    block.split('\\n').forEach(function (line) {
      if (line.indexOf('event:') === 0) type = line.slice(6).trim();
      else if (line.indexOf('data:') === 0) {
        try { data = JSON.parse(line.slice(5).trim()); } catch (e) { /* ignore */ }
      }
    });
    if (type === 'awaiting_review' || type === 'done' || type === 'failed') {
      log((data.message || type) + ' [' + type + ']');
      loadFeatures();
    }
  }

  $('login-form').addEventListener('submit', function (e) { e.preventDefault(); login(); });
  $('project').addEventListener('change', function () {
    projectId = $('project').value;
    loadFeatures();
  });
  $('features').addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-action]');
    if (!btn) return;
    act(btn.getAttribute('data-id'), btn.getAttribute('data-action'));
  });
})();
`;

export function dashboardJs(): string {
  return DASHBOARD_SCRIPT;
}

export function webDashboardHtml(): string {
  return `<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Specs Dashboard</title>
<style>
  :root { color-scheme: dark; }
  body { margin: 0; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; background: #0d1117; color: #c9d1d9; }
  header { padding: 16px 24px; border-bottom: 1px solid #21262d; display: flex; align-items: center; gap: 16px; }
  h1 { font-size: 16px; margin: 0; color: #f0f6fc; }
  main { padding: 24px; max-width: 960px; margin: 0 auto; }
  section { margin-bottom: 24px; }
  h2 { font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em; color: #8b949e; }
  input, button, select { background: #161b22; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 6px 10px; font: inherit; }
  button { cursor: pointer; }
  button:hover { border-color: #58a6ff; }
  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #21262d; font-size: 13px; }
  th { color: #8b949e; font-weight: 600; }
  ul { list-style: none; padding: 0; margin: 0; }
  li { padding: 6px 0; border-bottom: 1px solid #21262d; font-size: 13px; }
  #status { color: #58a6ff; font-size: 13px; }
</style>
</head>
<body>
<header>
  <h1>Specs Dashboard</h1>
  <span id="status"></span>
</header>
<main>
  <section>
    <h2>Entrar</h2>
    <form id="login-form">
      <input id="email" type="email" placeholder="email" autocomplete="username">
      <input id="password" type="password" placeholder="senha" autocomplete="current-password">
      <button type="submit">Entrar</button>
    </form>
  </section>
  <section>
    <h2>Organização</h2>
    <p id="org">—</p>
    <select id="project"></select>
  </section>
  <section>
    <h2>Features</h2>
    <table>
      <thead>
        <tr><th>FID</th><th>Título</th><th>Status</th><th>ACs</th><th>Ações</th></tr>
      </thead>
      <tbody id="features"></tbody>
    </table>
  </section>
  <section>
    <h2>Notificações</h2>
    <ul id="notifications"></ul>
  </section>
</main>
<script>${DASHBOARD_SCRIPT}</script>
</body>
</html>
`;
}

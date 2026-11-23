// ---------------------------------------------------------------------------
// Web dashboard — HTML + vanilla JS (sem libs) consumindo a mesma API autenticada.
// O script é um template literal TS: qualquer `\n` dentro de strings JS inline
// precisa ser `\\n` para não quebrar o HTML gerado. Evitamos `${}` e backticks
// dentro do script — usamos concatenação de strings.
// ---------------------------------------------------------------------------

const DASHBOARD_SCRIPT = `
(function () {
  'use strict';
  var token = '';
  var projectId = '';
  var currentFeatureId = '';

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

  function statusColor(status) {
    var map = {
      AVAILABLE: '#8b949e',
      CLAIMED: '#d29922',
      AWAITING_REVIEW: '#db6d28',
      APPROVED: '#3fb950',
      DONE: '#58a6ff',
      FAILED: '#f85149'
    };
    return map[status] || '#8b949e';
  }

  async function api(path, opts) {
    var headers = { authorization: 'Bearer ' + token };
    if (opts && opts.body) headers['content-type'] = 'application/json';
    var res = await fetch(path, {
      method: (opts && opts.method) || 'GET',
      headers: headers,
      body: opts && opts.body
    });
    if (res.status === 401) {
      $('status').textContent = 'desconectado';
      throw new Error('HTTP 401');
    }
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
    try { localStorage.setItem('specs_token', token); } catch (e) { /* ignore */ }
    $('status').textContent = 'Conectado como ' + data.user.email;
    $('login-section').style.display = 'none';
    $('app-section').style.display = 'block';
    await loadOrg();
    await loadBilling();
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
        '<td style="color:' + statusColor(f.status) + '">' + esc(f.status) + '</td>' +
        '<td>' + esc(f.kind) + '</td>' +
        '<td>' + buttons(f) + '</td>';
      tbody.appendChild(tr);
    });
  }

  function buttons(f) {
    return '<button data-action="start" data-id="' + esc(f.id) + '">Iniciar</button> ' +
      '<button data-action="build" data-id="' + esc(f.id) + '">Build ok</button> ' +
      '<button data-action="buildfail" data-id="' + esc(f.id) + '">Build falha</button> ' +
      '<button data-action="approve" data-id="' + esc(f.id) + '">Aprovar</button> ' +
      '<button data-action="deliver" data-id="' + esc(f.id) + '">Entregar</button> ' +
      '<button data-action="acs" data-id="' + esc(f.id) + '">ACs</button>';
  }

  async function act(id, action) {
    if (action === 'acs') { showAcs(id); return; }
    var path = '/features/' + id;
    var body = '{}';
    if (action === 'build') { path += '/build-report'; body = JSON.stringify({ ok: true }); }
    else if (action === 'buildfail') { path += '/build-report'; body = JSON.stringify({ ok: false }); }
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

  async function createFeature() {
    var title = $('new-title').value;
    if (!title) return;
    try {
      await api('/projects/' + projectId + '/features', {
        method: 'POST',
        body: JSON.stringify({ title: title })
      });
      $('new-title').value = '';
      await loadFeatures();
    } catch (e) {
      log('Erro ao criar feature: ' + e.message);
    }
  }

  function showAcs(id) {
    currentFeatureId = id;
    loadAcs();
  }

  async function loadAcs() {
    var f = await api('/features/' + currentFeatureId);
    renderAcs(f);
  }

  function renderAcs(f) {
    var box = $('acs');
    var html = '<p><strong>' + esc(f.fid) + '</strong> — ' + esc(f.title) + '</p>';
    (f.acs || []).forEach(function (a) {
      html += '<div class="ac-card">';
      html += '<strong>' + esc(a.label) + '</strong> <span style="color:' + statusColor(a.status) + '">' + esc(a.status) + '</span>';
      html += '<div><textarea data-ac="' + esc(a.label) + '" rows="2">' + esc(a.description) + '</textarea></div>';
      html += '<button data-saveac="' + esc(a.label) + '">Salvar descrição</button>';
      html += '</div>';
    });
    html += '<div class="ac-add">';
    html += '<input id="ac-label" placeholder="label">';
    html += '<input id="ac-desc" placeholder="descrição">';
    html += '<button id="add-ac">Adicionar AC</button>';
    html += '</div>';
    box.innerHTML = html;
  }

  async function addAc() {
    var label = $('ac-label').value;
    var desc = $('ac-desc').value;
    if (!label || !desc) return;
    try {
      await api('/features/' + currentFeatureId + '/acs', {
        method: 'POST',
        body: JSON.stringify({ label: label, description: desc })
      });
      await loadAcs();
    } catch (e) {
      log('Erro ao adicionar AC: ' + e.message);
    }
  }

  async function saveAc(label) {
    var ta = document.querySelector('textarea[data-ac="' + label + '"]');
    if (!ta) return;
    try {
      await api('/features/' + currentFeatureId + '/acs', {
        method: 'POST',
        body: JSON.stringify({ label: label, description: ta.value })
      });
      log('Descrição de ' + label + ' salva');
      await loadAcs();
    } catch (e) {
      log('Erro ao salvar AC: ' + e.message);
    }
  }

  async function loadBilling() {
    try {
      var plan = await api('/orgs/acme/plan');
      var seats = await api('/orgs/acme/seats');
      var box = $('billing');
      box.innerHTML =
        '<p>Plano: <strong>' + esc(plan.plan || 'nenhum') + '</strong> — status: <strong>' + esc(plan.status) + '</strong></p>' +
        '<p>Seats: <strong>' + esc(seats.seats) + '</strong></p>' +
        '<button id="trial-btn">Ativar trial</button>';
    } catch (e) {
      log('Erro ao carregar billing: ' + e.message);
    }
  }

  async function activateTrial() {
    try {
      await api('/orgs/acme/trial', { method: 'POST', body: '{}' });
      log('Trial ativado');
      await loadBilling();
    } catch (e) {
      log('Erro ao ativar trial: ' + e.message);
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
    if (type === 'awaiting_review' || type === 'approved' || type === 'done' || type === 'failed') {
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
  $('create-btn').addEventListener('click', createFeature);
  $('acs').addEventListener('click', function (e) {
    var add = e.target.closest('#add-ac');
    if (add) { addAc(); return; }
    var save = e.target.closest('button[data-saveac]');
    if (save) { saveAc(save.getAttribute('data-saveac')); return; }
  });
  $('billing').addEventListener('click', function (e) {
    if (e.target.closest('#trial-btn')) activateTrial();
  });

  // login automático se já existe token salvo
  try {
    var saved = localStorage.getItem('specs_token');
    if (saved) {
      token = saved;
      $('login-section').style.display = 'none';
      $('app-section').style.display = 'block';
      $('status').textContent = 'Conectado';
      loadOrg();
      loadBilling();
      connectSse();
    }
  } catch (e) { /* ignore */ }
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
  input, button, select, textarea { background: #161b22; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 6px 10px; font: inherit; }
  button { cursor: pointer; }
  button:hover { border-color: #58a6ff; }
  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #21262d; font-size: 13px; }
  th { color: #8b949e; font-weight: 600; }
  ul { list-style: none; padding: 0; margin: 0; }
  li { padding: 6px 0; border-bottom: 1px solid #21262d; font-size: 13px; }
  #status { color: #58a6ff; font-size: 13px; }
  .ac-card { border: 1px solid #30363d; border-radius: 6px; padding: 10px; margin-bottom: 8px; }
  .ac-card textarea { width: 100%; margin: 8px 0; }
  .ac-add { display: flex; gap: 8px; margin-top: 8px; }
  .ac-add input { flex: 1; }
</style>
</head>
<body>
<header>
  <h1>Specs Dashboard</h1>
  <span id="status"></span>
</header>
<main>
  <section id="login-section">
    <h2>Entrar</h2>
    <form id="login-form">
      <input id="email" type="email" placeholder="email" autocomplete="username">
      <input id="password" type="password" placeholder="senha" autocomplete="current-password">
      <button type="submit">Entrar</button>
    </form>
  </section>
  <section id="app-section" style="display:none">
    <h2>Organização</h2>
    <p id="org">—</p>
    <select id="project"></select>
    <h2>Billing</h2>
    <div id="billing"></div>
    <h2>Criar feature</h2>
    <div class="ac-add">
      <input id="new-title" placeholder="título da feature">
      <button id="create-btn">Criar</button>
    </div>
    <h2>Features</h2>
    <table>
      <thead>
        <tr><th>FID</th><th>Título</th><th>Status</th><th>Kind</th><th>Ações</th></tr>
      </thead>
      <tbody id="features"></tbody>
    </table>
    <h2>ACs</h2>
    <div id="acs"></div>
    <h2>Notificações</h2>
    <ul id="notifications"></ul>
  </section>
</main>
<script>${DASHBOARD_SCRIPT}</script>
</body>
</html>
`;
}
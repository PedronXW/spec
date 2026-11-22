// Web UI do spec workspace (Modo 1) — HTML + vanilla JS, servido pelo binário em `cmdServe`.
// Sem libs, sem framework. JS com string concatenação para evitar interpolação de template no TS.

export const UI_HTML = `<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>specs — Spec workspace</title>
<style>
  :root { --fg:#1c1e21; --muted:#6b7280; --line:#e5e7eb; --bg:#f9fafb; --green:#16a34a; --yellow:#d97706; --red:#dc2626; --accent:#2563eb; }
  * { box-sizing: border-box; }
  body { font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--fg); background: var(--bg); margin: 0; line-height: 1.5; }
  header { background:#fff; border-bottom:1px solid var(--line); padding:16px 24px; }
  header h1 { margin:0; font-size:20px; }
  header p { margin:2px 0 0; color:var(--muted); font-size:13px; }
  .ver { color:var(--muted); font-weight:400; font-size:13px; }
  main { max-width:960px; margin:0 auto; padding:24px; }
  section { background:#fff; border:1px solid var(--line); border-radius:10px; padding:16px 20px; margin-bottom:20px; }
  h2 { margin:0 0 12px; font-size:16px; }
  h3 { margin:20px 0 8px; font-size:14px; }
  input[type=text], textarea { width:100%; padding:8px 10px; border:1px solid var(--line); border-radius:6px; font:inherit; }
  textarea { resize:vertical; font-family:ui-monospace, Menlo, Consolas, monospace; font-size:13px; }
  button { padding:8px 14px; border:1px solid var(--line); border-radius:6px; background:#fff; cursor:pointer; font:inherit; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button.primary:hover { filter:brightness(1.05); }
  button:hover { background:#f3f4f6; }
  button.primary:hover { background:var(--accent); }
  .row { display:flex; gap:10px; align-items:center; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; }
  .card { border:1px solid var(--line); border-radius:8px; padding:12px 14px; background:#fff; }
  .card h4 { margin:0 0 6px; font-size:14px; }
  .card .meta { color:var(--muted); font-size:12px; }
  .card button { margin-top:10px; }
  .bar { height:10px; background:#e5e7eb; border-radius:999px; overflow:hidden; }
  .bar > div { height:100%; background:var(--green); width:0; transition:width .3s ease; }
  .badge { display:inline-block; padding:1px 8px; border-radius:999px; font-size:11px; font-weight:600; }
  .badge.ok { background:#dcfce7; color:var(--green); }
  .badge.vague { background:#fef3c7; color:var(--yellow); }
  .badge.muted { background:#f3f4f6; color:var(--muted); }
  .ac { border:1px solid var(--line); border-radius:8px; padding:10px; margin-bottom:10px; }
  .ac-head { display:flex; align-items:center; gap:8px; margin-bottom:6px; font-size:13px; }
  .ac-head strong { font-size:13px; }
  .hint { color:var(--muted); font-size:12px; }
  .msg { margin-left:10px; font-size:13px; }
  .msg.err { color:var(--red); }
  .msg.ok { color:var(--green); }
  #proofPanel { padding:10px 12px; background:#f9fafb; border:1px dashed var(--line); border-radius:8px; margin-bottom:10px; color:var(--muted); font-size:13px; }
  .phases { display:flex; flex-wrap:wrap; gap:6px; margin:8px 0; }
  .phase { font-size:11px; padding:2px 8px; border-radius:999px; background:#f3f4f6; color:var(--muted); border:1px solid var(--line); }
  .phase.done { background:#dcfce7; color:var(--green); border-color:transparent; }
  .phase.blocked { background:#fee2e2; color:var(--red); border-color:transparent; }
  .muted { color:var(--muted); }
</style>
</head>
<body>
<header>
  <h1>specs <span class="ver">— Spec workspace (Modo 1)</span></h1>
  <p>Edição guiada de spec, critérios (ACs) e visibilidade de prova.</p>
</header>
<main>
  <section id="create">
    <h2>Criar feature</h2>
    <div class="row">
      <input type="text" id="newName" placeholder="Nome da feature">
      <button id="btnCreate" class="primary">Criar</button>
    </div>
  </section>

  <section id="list">
    <h2>Features</h2>
    <div class="grid" id="feats"></div>
  </section>

  <section id="editor" hidden>
    <h2 id="editorTitle"></h2>
    <div class="row" style="margin-bottom:4px;">
      <div class="bar" style="flex:1;"><div id="healthBar"></div></div>
      <span id="healthText" class="hint"></span>
    </div>
    <h3>Spec (markdown)</h3>
    <textarea id="specMd" rows="10" placeholder="# F-XXX — Título&#10;&#10;## Histórias&#10;- U-001 — ...&#10;&#10;## Critérios&#10;- AC-001 — [U-001] ..."></textarea>
    <h3>Critérios (ACs)</h3>
    <div id="acs"></div>
    <div class="row">
      <button id="btnAddAc">Adicionar AC</button>
      <button id="btnSave" class="primary">Salvar</button>
      <span id="saveMsg" class="msg"></span>
    </div>
    <h3>Visibilidade de prova</h3>
    <div id="proofPanel"></div>
    <div class="row">
      <button id="btnProof">Rodar proof</button>
    </div>
  </section>
</main>
<script>
(function () {
  'use strict';
  var VAGUE = ['bonito', 'rapido', 'melhor', 'fluido', 'bom'];
  var state = { id: null, view: null };

  var el = function (id) { return document.getElementById(id); };
  var esc = function (s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); };

  function loadList() {
    fetch('/features')
      .then(function (r) { return r.json(); })
      .then(function (list) {
        if (!list.length) { el('feats').innerHTML = '<p class="hint">Nenhuma feature ainda. Crie a primeira acima.</p>'; return; }
        el('feats').innerHTML = list.map(function (f) {
          return '<div class="card">' +
            '<h4>' + esc(f.id) + '</h4>' +
            '<div class="meta">' + f.pct + '% provado (' + f.proven + '/' + f.total + ' ACs)</div>' +
            '<div class="bar" style="margin-top:8px;"><div style="width:' + f.pct + '%;"></div></div>' +
            '<button data-open="' + esc(f.id) + '">Abrir</button>' +
            '</div>';
        }).join('');
      });
  }

  function createFeature() {
    var name = el('newName').value.trim();
    if (!name) return;
    fetch('/features', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ name: name })
    })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        if (res.ok) { el('newName').value = ''; loadList(); openFeature(res.id); }
      });
  }

  function liveCheck(desc) {
    var d = desc.toLowerCase();
    for (var i = 0; i < VAGUE.length; i++) {
      if (d.indexOf(VAGUE[i]) !== -1) return 'vague';
    }
    return 'ok';
  }

  function acRow(ac) {
    var badge = ac.violation
      ? '<span class="badge vague" data-badge="' + esc(ac.acId) + '">talvez vago</span>'
      : '<span class="badge ok" data-badge="' + esc(ac.acId) + '">ok</span>';
    var row = document.createElement('div');
    row.className = 'ac';
    row.innerHTML =
      '<div class="ac-head"><strong>' + esc(ac.acId) + '</strong> ' + badge + '</div>' +
      '<textarea class="ac-desc" data-ac="' + esc(ac.acId) + '" rows="3" placeholder="Critério mensurável">' + esc(ac.description) + '</textarea>';
    var ta = row.querySelector('.ac-desc');
    ta.addEventListener('input', function () {
      var b = row.querySelector('[data-badge]');
      if (liveCheck(ta.value) === 'vague') { b.className = 'badge vague'; b.textContent = 'talvez vago'; }
      else { b.className = 'badge ok'; b.textContent = 'ok'; }
    });
    return row;
  }

  function renderAcs() {
    var view = state.view;
    var acs = view.criteria && view.criteria.length ? view.criteria : [{ acId: 'AC-001', description: '' }, { acId: 'AC-002', description: '' }];
    var wrap = el('acs');
    wrap.innerHTML = '';
    acs.forEach(function (ac) {
      var violation = false;
      if (view.acViolations) {
        for (var i = 0; i < view.acViolations.length; i++) {
          if (view.acViolations[i].ac === ac.acId) { violation = true; break; }
        }
      }
      wrap.appendChild(acRow({ acId: ac.acId, description: ac.description || '', violation: violation }));
    });
  }

  function renderProof() {
    var view = state.view;
    var phases = view.phases || [];
    var phasesHtml = '<div class="phases">' + phases.map(function (p) {
      return '<span class="phase ' + esc(p.status) + '">' + esc(p.phase) + ':' + esc(p.status) + '</span>';
    }).join('') + '</div>';
    var openAssumptions = (view.assumptionsOpen || []).map(function (a) { return a.text; });
    var assumptionsHtml = openAssumptions.length
      ? '<div class="hint">Suposições em aberto: ' + openAssumptions.map(esc).join('; ') + '</div>'
      : '';
    el('proofPanel').innerHTML = phasesHtml + assumptionsHtml + '<div class="hint">Rode o proof para recalcular a pct provada.</div>';
  }

  function renderHealth(pct, total, proven) {
    el('healthBar').style.width = pct + '%';
    el('healthText').textContent = proven + '/' + total + ' ACs provados (' + pct + '%)';
  }

  function openFeature(id) {
    fetch('/features/' + encodeURIComponent(id))
      .then(function (r) { return r.json(); })
      .then(function (view) {
        state.id = id;
        state.view = view;
        el('editor').hidden = false;
        el('editorTitle').textContent = view.fid + ' — ' + (view.specMarkdown.split('\\n')[0] || '').replace(/^#\s*/, '');
        el('specMd').value = view.specMarkdown || '';
        renderAcs();
        renderProof();
        renderHealth(0, 0, 0);
      });
  }

  function collect() {
    var criteria = [];
    var rows = el('acs').querySelectorAll('.ac');
    rows.forEach(function (row) {
      var ta = row.querySelector('.ac-desc');
      var acId = ta.getAttribute('data-ac');
      criteria.push({ acId: acId, storyId: 'U-001', description: ta.value });
    });
    return { specMarkdown: el('specMd').value, criteria: criteria, assumptions: [] };
  }

  function save() {
    var data = collect();
    fetch('/features/' + encodeURIComponent(state.id || ''), {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(data)
    })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        var msg = el('saveMsg');
        if (res.ok === false) { msg.className = 'msg err'; msg.textContent = (res.reason || 'erro') + (res.detail ? ' (' + res.detail + ')' : ''); return; }
        msg.className = 'msg ok'; msg.textContent = 'salvo';
        state.view = res;
        renderAcs();
        renderProof();
        renderHealth(res.pct, res.total, res.proven);
        loadList();
      });
  }

  function runProof() {
    fetch('/features/' + encodeURIComponent(state.id) + '/health')
      .then(function (r) { return r.json(); })
      .then(function (h) {
        renderHealth(h.pct, h.total, h.proven);
        var msg = el('saveMsg');
        msg.className = 'msg ok';
        msg.textContent = 'proof: ' + h.proven + '/' + h.total + ' (' + h.pct + '%)';
      });
  }

  document.addEventListener('click', function (ev) {
    var t = ev.target;
    if (t && t.id === 'btnCreate') createFeature();
    if (t && t.id === 'btnSave') save();
    if (t && t.id === 'btnProof') runProof();
    if (t && t.id === 'btnAddAc') {
      var acs = state.view.criteria || [];
      var n = acs.length + 1;
      var acId = 'AC-' + String(n).padStart(3, '0');
      el('acs').appendChild(acRow({ acId: acId, description: '', violation: false }));
    }
    if (t && t.hasAttribute('data-open')) openFeature(t.getAttribute('data-open'));
  });

  el('newName').addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter') createFeature();
  });

  loadList();
})();
</script>
</body>
</html>`;
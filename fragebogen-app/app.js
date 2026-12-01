/* Fragebögen ausfüllen – komplett lokal im Browser. Keine Daten verlassen das Gerät. */
(function () {
  'use strict';
  const FORMS = window.FORMS;
  const $app = document.getElementById('app');
  const STORE = 'fb-state-v1';
  const BADGE_FORMS = new Set(['bai', 'bdi2', 'pcl5', 'ctq', 'health49']);
  const GROUP_ORDER = ['Trauma', 'Depression', 'Angst', 'Persönlichkeit', 'Gesundheit'];

  /* ---------------------------------------------------------- Zustand */
  const today = () => {
    const d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  };
  let S = { v: 1, profile: { vorname: '', nachname: '', alter: '', geschlecht: '', datum: today(), nr: '' }, answers: {}, done: {}, pos: {}, started: {} };
  try {
    const raw = localStorage.getItem(STORE);
    if (raw) S = Object.assign(S, JSON.parse(raw));
  } catch (e) { /* kein Speicher verfügbar */ }
  let saveTimer;
  function save() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => { try { localStorage.setItem(STORE, JSON.stringify(S)); } catch (e) {} }, 120);
  }
  const A = (fid) => (S.answers[fid] = S.answers[fid] || {});

  /* ---------------------------------------------------------- Helfer */
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const byId = (id) => FORMS.find((f) => f.id === id);
  const fmtDate = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || ''); return m ? `${m[3]}.${m[2]}.${m[1]}` : (iso || ''); };
  function toast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('show'), 2400);
  }
  const vib = () => { try { navigator.vibrate && navigator.vibrate(8); } catch (e) {} };

  function isAnswered(item, ans) {
    const v = ans[item.id];
    if (item.type === 'multi') return Array.isArray(v) && v.length > 0;
    if (item.type === 'text') return typeof v === 'string' && v.trim() !== '';
    return v != null && v !== '';
  }
  function visibleItems(form) {
    const ans = A(form.id);
    return form.items.filter((it) => {
      if (!it.showIf) return true;
      const v = ans[it.showIf.q];
      return Array.isArray(v) && v.some((x) => it.showIf.any.includes(x));
    });
  }
  function counts(form) {
    const items = visibleItems(form).filter((i) => i.kind !== 'info' && !i.optional);
    const ans = A(form.id);
    return { done: items.filter((i) => isAnswered(i, ans)).length, total: items.length };
  }
  function answerText(item, ans) {
    const v = ans[item.id];
    if (!isAnswered(item, ans)) return '';
    if (item.type === 'text') return v;
    const labelOf = (x) => { const o = item.opts.find((o) => o.v === x); return o ? (o.badge || (BADGE_FORMS.has(item._form) ? o.v : o.label)) : x; };
    if (item.type === 'multi') return v.map(labelOf).join(', ');
    return labelOf(v);
  }
  FORMS.forEach((f) => f.items.forEach((i) => (i._form = f.id)));

  /* ---------------------------------------------------------- Routing */
  function go(h, replace) {
    if (replace) history.replaceState(null, '', '#' + h); else location.hash = h;
    if (replace) render();
  }
  window.addEventListener('hashchange', render);

  function render() {
    const h = (location.hash || '#home').slice(1);
    const p = h.split('-');
    let html;
    try {
      if (p[0] === 'form') html = viewIntro(byId(p[1]));
      else if (p[0] === 'q') html = viewQuestion(byId(p[1]), parseInt(p[2], 10) || 0);
      else if (p[0] === 'review') html = viewReview(byId(p[1]));
      else if (p[0] === 'profile') html = viewProfile();
      else if (p[0] === 'export') html = viewExport();
      else html = viewHome();
    } catch (e) { console.error(e); html = viewHome(); }
    $app.innerHTML = html;
    window.scrollTo(0, 0);
    afterRender(p);
  }

  /* ---------------------------------------------------------- Views */
  function profileComplete() {
    const p = S.profile;
    return !!(p.vorname.trim() && p.nachname.trim() && String(p.alter).trim() && p.geschlecht);
  }

  function viewHome() {
    let tot = 0, dn = 0;
    FORMS.forEach((f) => { const c = counts(f); tot += c.total; dn += c.done; });
    const groups = GROUP_ORDER.map((g) => {
      const fs = FORMS.filter((f) => f.group === g);
      return `<div class="grouphead">${esc(g)}</div>` + fs.map(formCard).join('');
    }).join('');
    return `<div class="screen fade">
      <div class="hero"><h1>Deine Fragebögen</h1>
        <p>${FORMS.length} Fragebögen, ein Handy. Du tippst nur die Antworten – die App trägt alles in die Original-PDFs ein.</p></div>
      <button class="formcard" data-act="go" data-to="profile">
        ${profileComplete() ? `<div class="ring done"><span>✓</span></div>` : `<div class="ring"><span>1</span></div>`}
        <div><div class="t">Deine Angaben</div>
        <div class="s">${profileComplete() ? esc(S.profile.vorname + ' ' + S.profile.nachname) + ' · wird überall eingetragen' : 'Name, Alter, Geschlecht, Datum – einmal eingeben, überall eingetragen'}</div></div><span class="chev">›</span></button>
      ${groups}
      <div class="grouphead">Fertig?</div>
      <button class="formcard" data-act="go" data-to="export">
        <div class="ring ${dn === tot ? 'done' : ''}" style="--p:${tot ? Math.round(dn / tot * 100) : 0}"><span>${dn === tot ? '✓' : Math.round(dn / tot * 100) + '%'}</span></div>
        <div><div class="t">PDFs erstellen &amp; teilen</div><div class="s">${dn} von ${tot} Fragen beantwortet</div></div><span class="chev">›</span></button>
      <p class="privacy">🔒 Deine Antworten bleiben nur auf diesem Gerät (im Browser gespeichert) und werden nirgends hochgeladen. Du kannst jederzeit pausieren – alles wird automatisch gespeichert.</p>
      <p class="privacy">Wenn es dir beim Ausfüllen nicht gut geht: Die Telefonseelsorge ist kostenlos und rund um die Uhr erreichbar: <a href="tel:08001110111">0800 111 0 111</a>.</p>
    </div>`;
  }

  function formCard(f) {
    const c = counts(f);
    const done = c.done === c.total && c.total > 0;
    const pct = c.total ? Math.round(c.done / c.total * 100) : 0;
    const sub = done ? 'Fertig' : c.done ? `${c.done} von ${c.total} beantwortet` : `${c.total} Fragen · ca. ${f.minutes} Min.`;
    return `<button class="formcard" data-act="go" data-to="form-${f.id}">
      <div class="ring ${done ? 'done' : ''}" style="--p:${pct}"><span>${done ? '✓' : (c.done ? pct + '%' : '')}</span></div>
      <div><div class="t">${esc(f.short)}</div><div class="s">${esc(f.title.replace(/^[^–]*– /, ''))}</div><div class="s">${esc(sub)}</div></div><span class="chev">›</span></button>`;
  }

  function topbar(title, back, extra) {
    return `<div class="topbar"><button class="iconbtn" data-act="go" data-to="${back}" aria-label="Zurück">‹</button><h1>${esc(title)}</h1>${extra || ''}</div>`;
  }

  function viewProfile() {
    const p = S.profile;
    const g = (v, l) => `<button type="button" data-act="gender" data-v="${v}" class="${p.geschlecht === v ? 'on' : ''}">${l}</button>`;
    return `<div class="screen fade">${topbar('Deine Angaben', 'home')}
      <div class="card">
        <p class="sub" style="margin:0 0 4px">Diese Angaben werden automatisch in alle Fragebögen eingetragen.</p>
        <label class="f" for="p-vorname">Vorname</label>
        <input class="in" id="p-vorname" data-prof="vorname" value="${esc(p.vorname)}" autocomplete="given-name" autocapitalize="words">
        <label class="f" for="p-nachname">Nachname</label>
        <input class="in" id="p-nachname" data-prof="nachname" value="${esc(p.nachname)}" autocomplete="family-name" autocapitalize="words">
        <label class="f" for="p-alter">Alter</label>
        <input class="in" id="p-alter" data-prof="alter" value="${esc(p.alter)}" inputmode="numeric" pattern="[0-9]*" maxlength="3">
        <label class="f">Geschlecht</label>
        <div class="seg">${g('m', 'männlich')}${g('w', 'weiblich')}${g('d', 'divers / k. A.')}</div>
        <label class="f" for="p-datum">Datum</label>
        <input class="in" type="date" id="p-datum" data-prof="datum" value="${esc(p.datum)}">
        <label class="f" for="p-nr">Fragebogen-Nr. (nur PSSI, falls bekannt)</label>
        <input class="in" id="p-nr" data-prof="nr" value="${esc(p.nr)}" placeholder="optional">
      </div>
      <div class="bottombar"><div class="inner"><button class="btn" data-act="go" data-to="home">Fertig</button></div></div></div>`;
  }

  function viewIntro(f) {
    const c = counts(f);
    const started = c.done > 0 || S.started[f.id];
    const missingProfile = !profileComplete();
    return `<div class="screen fade">${topbar(f.short, 'home')}
      <div class="card">
        <span class="pill">${c.total} Fragen · ca. ${f.minutes} Min.</span>
        <h2 style="margin:10px 0 8px;font-size:21px">${esc(f.title)}</h2>
        <p style="margin:0">${esc(f.intro)}</p>
        ${missingProfile ? `<div class="notice">Tipp: Trag zuerst <a href="#profile">deine Angaben</a> ein, dann stehen Name &amp; Datum automatisch im PDF.</div>` : ''}
      </div>
      <div class="bottombar"><div class="inner">
        ${c.done > 0 ? `<button class="btn secondary sm" data-act="go" data-to="review-${f.id}">Übersicht</button>` : ''}
        <button class="btn" data-act="start" data-id="${f.id}">${started ? 'Weitermachen' : 'Los geht’s'}</button>
      </div></div></div>`;
  }

  function firstOpen(f) {
    const vis = visibleItems(f);
    const ans = A(f.id);
    const i = vis.findIndex((it) => it.kind !== 'info' && !it.optional && !isAnswered(it, ans));
    return i < 0 ? vis.length : i;
  }

  function optionsHtml(f, it, ans) {
    const cur = ans[it.id];
    const badge = BADGE_FORMS.has(f.id);
    const two = it.opts.length === 2;
    const multi = it.type === 'multi';
    const html = it.opts.map((o) => {
      const on = multi ? (Array.isArray(cur) && cur.includes(o.v)) : cur === o.v;
      const sub = o.sub ? `<small>${esc(o.sub)}</small>` : '';
      return `<button type="button" class="opt ${on ? 'on' : ''} ${multi ? 'multi' : ''}" data-act="${multi ? 'toggle' : 'pick'}" data-v="${esc(o.v)}">
        ${multi ? '<span class="box">✓</span>' : (badge ? `<span class="badge">${esc(o.v)}</span>` : '')}
        <span class="l">${esc(o.label)}${sub}</span></button>`;
    }).join('');
    // Zusatzfeld (z.B. „Wenn ja, Beispiel“)
    let extra = '';
    it.opts.forEach((o) => {
      const on = multi ? (Array.isArray(cur) && cur.includes(o.v)) : cur === o.v;
      if (o.extra && on) {
        const val = ans[it.id + '#' + o.v] || '';
        extra += `<div class="extra"><label class="f" for="x-${esc(o.v)}">${esc(o.extra.label)}</label>
          ${o.extra.multiline ? `<textarea class="in" id="x-${esc(o.v)}" data-extra="${esc(o.v)}" rows="3">${esc(val)}</textarea>`
            : `<input class="in" id="x-${esc(o.v)}" data-extra="${esc(o.v)}" value="${esc(val)}">`}</div>`;
      }
    });
    return `<div class="opts ${two ? 'two' : ''}">${html}</div>${extra}`;
  }

  function viewQuestion(f, idx) {
    const vis = visibleItems(f);
    if (idx >= vis.length) return viewReview(f);
    if (idx < 0) idx = 0;
    const it = vis[idx];
    const ans = A(f.id);
    S.pos[f.id] = idx; S.started[f.id] = true; save();
    const pct = Math.round(idx / vis.length * 100);
    let body = '';
    if (it.section) body += `<div class="qsection">${esc(it.section)}</div>`;
    if (it.lead) body += `<div class="qlead">${esc(it.lead)}</div>`;
    if (it.prompt) body += `<div class="qprompt">${esc(it.prompt)}</div>`;
    if (!it.prompt && f.prompt && idx === 0) body += `<div class="qprompt">${esc(f.prompt)}</div>`;
    if (it.title) body += `<div class="qtitle">${esc(it.title)}</div>`;
    if (it.text) body += `<div class="qtext">${esc(it.text)}</div>`;
    if (it.hint) body += `<div class="hint">${esc(it.hint)}</div>`;
    if (it.kind === 'info') {
      /* nur Text */
    } else if (it.type === 'text') {
      const v = ans[it.id] || '';
      body += it.multiline ? `<textarea class="in" data-text="1" rows="4" ${it.placeholder ? `placeholder="${esc(it.placeholder)}"` : ''}>${esc(v)}</textarea>`
        : `<input class="in" data-text="1" value="${esc(v)}" ${it.placeholder ? `placeholder="${esc(it.placeholder)}"` : ''}>`;
    } else {
      body += optionsHtml(f, it, ans);
    }
    if (it.sensitive) body += `<div class="crisis">Wenn es dir gerade sehr schlecht geht: Telefonseelsorge <a href="tel:08001110111">0800 111 0 111</a> (kostenlos, 24 h) – im Notfall 112.</div>`;

    const needsNext = it.kind === 'info' || it.type === 'text' || it.type === 'multi' || (it.opts && it.opts.some((o) => o.extra && ans[it.id] === o.v));
    const answered = isAnswered(it, ans);
    const next = needsNext
      ? `<button class="btn" data-act="next">${it.kind === 'info' ? 'Weiter' : (answered || it.optional ? 'Weiter' : 'Überspringen')}</button>`
      : `<button class="btn secondary" data-act="next">${answered ? 'Weiter' : 'Überspringen'}</button>`;
    return `<div class="screen fade" data-idx="${idx}"><div class="topbar">
        <button class="iconbtn" data-act="go" data-to="form-${f.id}" aria-label="Zur Übersicht">✕</button>
        <div class="progress"><i style="width:${pct}%"></i></div><div class="count">${idx + 1} / ${vis.length}</div></div>
      <div class="qwrap">${body}</div>
      <div class="bottombar"><div class="inner">
        <button class="btn secondary sm" data-act="prev" ${idx === 0 ? 'disabled' : ''} aria-label="Zurück">‹ Zurück</button>${next}
      </div></div></div>`;
  }

  function viewReview(f) {
    const vis = visibleItems(f).filter((i) => i.kind !== 'info');
    const ans = A(f.id);
    const c = counts(f);
    const rows = vis.map((it) => {
      const miss = !it.optional && !isAnswered(it, ans);
      const a = answerText(it, ans) || (it.optional ? '–' : 'offen');
      let q = it.title ? it.title : it.text;
      if (it.title && BADGE_FORMS.has(f.id)) {
        const o = it.opts.find((o) => o.v === ans[it.id]);
        if (o) q = it.title + ' – ' + o.label;
      }
      const num = vis.indexOf(it) + 1;
      const real = visibleItems(f).indexOf(it);
      return `<button class="ritem ${miss ? 'missing' : ''}" data-act="go" data-to="q-${f.id}-${real}"><span class="n">${num}</span><span class="q">${esc(q.length > 110 ? q.slice(0, 108) + '…' : q)}</span><span class="a">${esc(a.length > 40 ? a.slice(0, 38) + '…' : a)}</span></button>`;
    }).join('');
    const open = c.total - c.done;
    return `<div class="screen fade">${topbar(f.short + ' – Übersicht', 'home')}
      <div class="card" style="margin-bottom:12px">${open === 0 ? '✅ Alle Fragen beantwortet.' : `<b>${open}</b> Frage${open > 1 ? 'n' : ''} noch offen (orange markiert).`}
        <span class="sub"> Tippe auf eine Zeile, um sie zu ändern.</span></div>
      ${rows}
      <div class="bottombar"><div class="inner">
        ${open > 0 ? `<button class="btn secondary" data-act="start" data-id="${f.id}">Zur ersten offenen</button>` : ''}
        <button class="btn" data-act="finish" data-id="${f.id}">${open === 0 ? 'Fertig' : 'Später weiter'}</button>
      </div></div></div>`;
  }

  /* ---------------------------------------------------------- Export-Ansicht */
  let GEN = { busy: false, files: [], merged: null, err: '' };

  function viewExport() {
    const rows = FORMS.map((f) => {
      const c = counts(f);
      const ok = c.done === c.total;
      return `<div class="filerow"><div class="nm"><b>${esc(f.short)}</b><div class="sub">${c.done} von ${c.total} beantwortet</div></div>
        <span class="pill" style="${ok ? '' : 'background:var(--warn-soft);color:var(--warn)'}">${ok ? 'komplett' : 'unvollständig'}</span></div>`;
    }).join('');
    let result = '';
    if (GEN.busy) result = `<div class="card" style="margin-top:12px"><span class="spinner"></span>PDFs werden erstellt …</div>`;
    else if (GEN.err) result = `<div class="notice">${esc(GEN.err)}</div>`;
    else if (GEN.files.length) {
      const canShare = !!(navigator.canShare && navigator.share);
      result = `<div class="card" style="margin-top:12px"><h3 style="margin-bottom:6px">Fertig – ${GEN.files.length} PDFs</h3>
        <p class="sub" style="margin:0 0 6px">Tippe „Teilen“, um sie per Mail, WhatsApp, AirDrop oder in „Dateien“ weiterzugeben.</p>
        ${GEN.merged ? `<div class="filerow"><div class="nm"><b>Alle in einem PDF</b><div class="sub">${esc(GEN.merged.name)}</div></div>
          <button class="btn secondary" data-act="dl" data-i="m">Speichern</button>${canShare ? `<button class="btn" data-act="share" data-i="m">Teilen</button>` : ''}</div>` : ''}
        ${GEN.files.map((x, i) => `<div class="filerow"><div class="nm">${esc(x.name)}</div>
          <button class="btn secondary" data-act="dl" data-i="${i}">Speichern</button>${canShare ? `<button class="btn" data-act="share" data-i="${i}">Teilen</button>` : ''}</div>`).join('')}
        ${canShare ? `<button class="btn" style="margin-top:12px" data-act="shareall">Alle einzeln als Dateien teilen</button>` : ''}
      </div>`;
    }
    return `<div class="screen fade">${topbar('PDFs & Daten', 'home')}
      <div class="card"><h3 style="margin-bottom:6px">Stand</h3>${rows}</div>
      ${!profileComplete() ? `<div class="notice">Deine Angaben (Name, Alter …) fehlen noch – <a href="#profile">hier eintragen</a>, sonst bleiben diese Felder im PDF leer.</div>` : ''}
      <div style="margin-top:14px"><button class="btn" data-act="gen" ${GEN.busy ? 'disabled' : ''}>📄 Ausgefüllte PDFs erstellen</button>
        <button class="btn secondary" data-act="dldata">💾 Antworten als Datei sichern (JSON)</button>
        <label class="btn secondary" style="display:flex;align-items:center;justify-content:center;margin-top:10px;cursor:pointer">📂 Gesicherte Antworten laden<input type="file" accept="application/json,.json" data-act="loaddata" hidden></label></div>
      ${result}
      <div class="card" style="margin-top:12px"><h3 style="margin-bottom:6px">Alles löschen</h3>
        <p class="sub" style="margin:0 0 10px">Entfernt alle Antworten und Angaben von diesem Gerät.</p>
        <button class="btn danger" data-act="wipe">Alle Daten löschen</button></div>
    </div>`;
  }

  /* ---------------------------------------------------------- Ereignisse */
  function afterRender(p) {
    if (p[0] === 'q') {
      const inp = $app.querySelector('[data-text]');
      if (inp && !/Mobi|Android|iPhone/.test(navigator.userAgent)) inp.focus();
    }
  }

  $app.addEventListener('input', (e) => {
    const t = e.target;
    if (t.dataset.prof) { S.profile[t.dataset.prof] = t.value; save(); }
    else if (t.dataset.text) { const { f, it } = cur(); if (f) { A(f.id)[it.id] = t.value; save(); } }
    else if (t.dataset.extra) { const { f, it } = cur(); if (f) { A(f.id)[it.id + '#' + t.dataset.extra] = t.value; save(); } }
  });

  function cur() {
    const p = (location.hash || '').slice(1).split('-');
    if (p[0] !== 'q') return {};
    const f = byId(p[1]);
    const vis = visibleItems(f);
    const idx = parseInt(p[2], 10) || 0;
    return { f, idx, vis, it: vis[idx] };
  }

  function advance(delta) {
    const { f, idx, vis } = cur();
    const n = idx + delta;
    if (n < 0) return;
    if (n >= vis.length) { go('review-' + f.id); return; }
    go('q-' + f.id + '-' + n);
  }

  $app.addEventListener('change', async (e) => {
    const t = e.target;
    if (t.dataset.act === 'loaddata' && t.files[0]) {
      try {
        const data = JSON.parse(await t.files[0].text());
        if (!data || !data.answers) throw new Error('bad');
        S = Object.assign(S, { profile: data.profile || S.profile, answers: data.answers, done: data.done || {}, started: data.started || {} });
        save(); toast('Antworten geladen'); render();
      } catch (err) { toast('Datei konnte nicht gelesen werden'); }
    }
  });

  $app.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-act]');
    if (!b || b.tagName === 'INPUT') return;
    const act = b.dataset.act;
    if (act === 'go') { go(b.dataset.to); return; }
    if (act === 'gender') { S.profile.geschlecht = b.dataset.v; save(); $app.querySelectorAll('.seg button').forEach((x) => x.classList.toggle('on', x === b)); return; }
    if (act === 'start') { const f = byId(b.dataset.id); go('q-' + f.id + '-' + Math.min(firstOpen(f), visibleItems(f).length)); return; }
    if (act === 'finish') { S.done[b.dataset.id] = true; save(); go('home'); return; }
    if (act === 'prev') { advance(-1); return; }
    if (act === 'next') { advance(1); return; }
    if (act === 'pick' || act === 'toggle') {
      const { f, it } = cur();
      const ans = A(f.id);
      const v = b.dataset.v;
      vib();
      if (act === 'pick') {
        ans[it.id] = v; save();
        const o = it.opts.find((o) => o.v === v);
        if (o && o.extra) { render(); const sc = $app.querySelector('.screen'); if (sc) sc.classList.remove('fade'); return; }
        $app.querySelectorAll('.opt').forEach((x) => x.classList.toggle('on', x === b));
        $app.querySelector('[data-act=next]').textContent = 'Weiter';
        setTimeout(() => { if (cur().it === it) advance(1); }, 200);
      } else {
        let arr = Array.isArray(ans[it.id]) ? ans[it.id].slice() : [];
        if (arr.includes(v)) arr = arr.filter((x) => x !== v);
        else { if (it.excl === v) arr = [v]; else { arr = arr.filter((x) => x !== it.excl); arr.push(v); } }
        ans[it.id] = arr; save(); render();
        const sc = $app.querySelector('.screen'); if (sc) sc.classList.remove('fade');
      }
      return;
    }
    if (act === 'gen') { await generate(); return; }
    if (act === 'dl') { download(b.dataset.i === 'm' ? GEN.merged : GEN.files[+b.dataset.i]); return; }
    if (act === 'share') { await share([b.dataset.i === 'm' ? GEN.merged : GEN.files[+b.dataset.i]]); return; }
    if (act === 'shareall') { await share(GEN.files); return; }
    if (act === 'dldata') {
      const blob = new Blob([JSON.stringify({ app: 'fragebogen', version: 1, exported: new Date().toISOString(), profile: S.profile, answers: S.answers, done: S.done, started: S.started }, null, 2)], { type: 'application/json' });
      download({ name: 'Antworten_Frageboegen.json', blob });
      return;
    }
    if (act === 'wipe') {
      if (b.dataset.armed) { S = { v: 1, profile: { vorname: '', nachname: '', alter: '', geschlecht: '', datum: today(), nr: '' }, answers: {}, done: {}, pos: {}, started: {} }; GEN = { busy: false, files: [], merged: null, err: '' }; save(); toast('Alles gelöscht'); go('home'); }
      else { b.dataset.armed = '1'; b.textContent = 'Wirklich alles löschen? Nochmal tippen'; }
    }
  });

  /* ---------------------------------------------------------- PDF-Erzeugung */
  const { PDFDocument, StandardFonts, rgb } = window.PDFLib;
  const INK = rgb(0.05, 0.08, 0.30);

  function profileValue(k) {
    const p = S.profile;
    switch (k) {
      case 'name': return (p.vorname + ' ' + p.nachname).trim();
      case 'vorname': return p.vorname.trim();
      case 'nachname': return p.nachname.trim();
      case 'alter': return String(p.alter).trim();
      case 'datum': return fmtDate(p.datum);
      case 'nr': return p.nr.trim();
      case 'gtext': return { m: 'männlich', w: 'weiblich', d: 'divers' }[p.geschlecht] || '';
      default: return '';
    }
  }

  function safeText(font, s) {
    let out = '';
    for (const ch of String(s).replace(/\r/g, '')) {
      try { font.encodeText(ch); out += ch; } catch (e) { out += ch === '\n' ? ' ' : '?'; }
    }
    return out.replace(/\n/g, ' ');
  }

  function wrap(font, text, size, maxw) {
    const words = text.split(/\s+/).filter(Boolean);
    const lines = []; let cur = '';
    for (const w of words) {
      const t = cur ? cur + ' ' + w : w;
      if (font.widthOfTextAtSize(t, size) <= maxw) cur = t;
      else { if (cur) lines.push(cur); cur = w; }
    }
    if (cur) lines.push(cur);
    return lines;
  }

  function applyOp(ctx, op, value) {
    const { doc, form, font, pages } = ctx;
    const k = op[0];
    if (k === 'c') {
      try { form.getCheckBox(op[1]).check(); } catch (e) { console.warn('checkbox', op[1], e); }
    } else if (k === 't') {
      if (value == null || value === '') return;
      try {
        const tf = form.getTextField(op[1]);
        if (op[2]) tf.enableMultiline();
        if (op[2] || op[3]) tf.setFontSize(op[3] || 9);
        tf.setText(safeText(font, value));
      } catch (e) { console.warn('text', op[1], e); }
    } else if (k === 'x') {
      const page = pages[op[1]], H = page.getHeight();
      const [cx, cy, r] = [op[2], H - op[3], op[4]];
      const o = { thickness: 1.5, color: INK, lineCap: 1 };
      page.drawLine({ start: { x: cx - r, y: cy - r }, end: { x: cx + r, y: cy + r }, ...o });
      page.drawLine({ start: { x: cx - r, y: cy + r }, end: { x: cx + r, y: cy - r }, ...o });
    } else if (k === 'o') {
      const page = pages[op[1]], H = page.getHeight();
      page.drawEllipse({ x: op[2], y: H - op[3], xScale: op[4], yScale: op[5], borderWidth: 1.4, borderColor: INK, opacity: 0, borderOpacity: 1 });
    } else if (k === 's') {
      if (value == null || value === '') return;
      const page = pages[op[1]], H = page.getHeight();
      const x = op[2], bases = op[3], maxw = op[5];
      let size = op[4];
      const text = safeText(font, value).replace(/\s+/g, ' ').trim();
      let lines;
      for (;;) {
        lines = wrap(font, text, size, maxw);
        if (lines.length <= bases.length || size <= 6.5) break;
        size -= 0.5;
      }
      if (lines.length > bases.length) {                // zu lang: kürzen
        lines = lines.slice(0, bases.length);
        let last = lines[bases.length - 1];
        while (last.length > 1 && font.widthOfTextAtSize(last + '…', size) > maxw) last = last.slice(0, -1);
        lines[bases.length - 1] = last + '…';
      }
      lines.forEach((ln, i) => page.drawText(ln, { x, y: H - bases[i], size, font, color: INK }));
    }
  }

  async function fillForm(f) {
    const bytes = await (await fetch(f.pdf)).arrayBuffer();
    const doc = await PDFDocument.load(bytes);
    const font = await doc.embedFont(StandardFonts.Helvetica);
    const form = doc.getForm();
    const ctx = { doc, form, font, pages: doc.getPages() };
    const ans = A(f.id);
    // Kopfdaten
    for (const h of f.header) {
      if (h.k === 'gm' || h.k === 'gw') {
        if ((h.k === 'gm' && S.profile.geschlecht === 'm') || (h.k === 'gw' && S.profile.geschlecht === 'w')) h.ops.forEach((o) => applyOp(ctx, o));
      } else h.ops.forEach((o) => applyOp(ctx, o, profileValue(h.k)));
    }
    // Antworten
    for (const it of f.items) {
      if (it.kind === 'info') continue;
      const v = ans[it.id];
      if (!isAnswered(it, ans)) continue;
      if (it.type === 'text') { (it.ops || []).forEach((o) => applyOp(ctx, o, v)); continue; }
      const chosen = it.type === 'multi' ? v : [v];
      for (const cv of chosen) {
        const o = it.opts.find((x) => x.v === cv);
        if (!o) continue;
        (o.ops || []).forEach((op) => applyOp(ctx, op));
        if (o.extra) (o.extra.ops || []).forEach((op) => applyOp(ctx, op, ans[it.id + '#' + o.v]));
      }
    }
    if (form.getFields().length) {
      // leere Textfelder entfernen (deren Original-Darstellung ist in manchen PDFs fehlerhaft und würde beim Glätten stören)
      for (const fld of form.getFields()) {
        if (fld instanceof window.PDFLib.PDFTextField && !fld.getText()) form.removeField(fld);
      }
      form.updateFieldAppearances(font);
      form.flatten();
    }
    return doc;
  }

  async function generate() {
    if (GEN.busy) return;
    GEN = { busy: true, files: [], merged: null, err: '' };
    render();
    try {
      const merged = await PDFDocument.create();
      const files = [];
      for (const f of FORMS) {
        const doc = await fillForm(f);
        const bytes = await doc.save();
        files.push({ name: f.file + '_ausgefuellt.pdf', blob: new Blob([bytes], { type: 'application/pdf' }) });
        const pages = await merged.copyPages(doc, doc.getPageIndices());
        pages.forEach((p) => merged.addPage(p));
      }
      const mb = await merged.save();
      GEN = { busy: false, files, merged: { name: 'Frageboegen_komplett_ausgefuellt.pdf', blob: new Blob([mb], { type: 'application/pdf' }) }, err: '' };
    } catch (e) {
      console.error(e);
      GEN = { busy: false, files: [], merged: null, err: 'PDF-Erstellung fehlgeschlagen: ' + (e && e.message ? e.message : e) };
    }
    render();
    window.scrollTo(0, document.body.scrollHeight);
  }

  function download(x) {
    const url = URL.createObjectURL(x.blob);
    const a = document.createElement('a');
    a.href = url; a.download = x.name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  async function share(list) {
    const files = list.map((x) => new File([x.blob], x.name, { type: x.blob.type }));
    try {
      if (navigator.canShare && navigator.canShare({ files })) { await navigator.share({ files, title: 'Ausgefüllte Fragebögen' }); return; }
    } catch (e) { if (e && e.name === 'AbortError') return; }
    list.forEach(download);
    toast('Teilen nicht verfügbar – Dateien wurden gespeichert');
  }

  /* Test-/Debug-Hooks */
  window.__fb = { S: () => S, FORMS, fillForm, generate, GEN: () => GEN };

  if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
  render();
})();

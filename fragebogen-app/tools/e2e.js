// Ende-zu-Ende-Test: UI durchklicken, alle Fragen zufällig beantworten, PDFs erzeugen und speichern.
const { chromium } = require('playwright'); const fs = require('fs');
const OUT = process.argv[2]; fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 780 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'de-DE' });
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push('pageerror ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('console ' + m.text()); });
  await p.goto('http://localhost:8765/#home'); await p.waitForSelector('.hero');
  await p.screenshot({ path: OUT + '/01_home.png' });
  await p.click('[data-to=profile]');
  await p.fill('#p-vorname', 'Max'); await p.fill('#p-nachname', 'Mustermann'); await p.fill('#p-alter', '34');
  await p.click('[data-act=gender][data-v=m]');
  await p.screenshot({ path: OUT + '/02_profile.png' });
  await p.click('text=Fertig');
  // BAI durchtippen
  await p.click('[data-to=form-bai]'); await p.screenshot({ path: OUT + '/03_intro.png' });
  await p.click('[data-act=start]');
  for (let i = 0; i < 3; i++) { await p.waitForSelector('.opt'); if (i == 1) await p.screenshot({ path: OUT + '/04_question.png' }); await p.click('.opt >> nth=' + (i % 4)); await p.waitForTimeout(350); }
  // LEC multi
  await p.goto('http://localhost:8765/#q-lec5-1'); await p.waitForSelector('.opt');
  await p.click('.opt >> nth=0'); await p.click('.opt >> nth=1'); await p.screenshot({ path: OUT + '/05_multi.png' });
  await p.goto('http://localhost:8765/#q-angst-0'); await p.waitForSelector('.opt'); await p.click('.opt >> nth=0');
  await p.fill('textarea', 'Im Supermarkt, Herzrasen & Schwindel – "Panik"'); await p.screenshot({ path: OUT + '/06_extra.png' });
  await p.goto('http://localhost:8765/#q-bdi2-8'); await p.waitForSelector('.opt'); await p.screenshot({ path: OUT + '/07_bdi.png' });
  // alles automatisch beantworten
  await p.evaluate(() => {
    const { S, FORMS } = window.__fb; const st = S();
    FORMS.forEach((f, fi) => {
      const a = (st.answers[f.id] = st.answers[f.id] || {});
      f.items.forEach((it, i) => {
        if (it.kind === 'info') return;
        if (it.type === 'text') { a[it.id] = 'Testantwort Zeile ' + i + ' äöüß – ein etwas längerer Text, der umbrechen muss, damit wir sehen ob das Layout hält.'; return; }
        if (it.type === 'multi') { a[it.id] = it.excl && i % 5 == 0 ? [it.excl] : [it.opts[0].v, it.opts[Math.min(2, it.opts.length - 1)].v].filter((v, k, r) => v !== it.excl && r.indexOf(v) === k); return; }
        const o = it.opts[(i * 7 + fi) % it.opts.length]; a[it.id] = o.v;
        if (o.extra) a[it.id + '#' + o.v] = 'Beispiel ' + i;
      });
    });
    st.profile.nr = '4711';
  });
  await p.goto('http://localhost:8765/#export'); await p.waitForSelector('[data-act=gen]');
  await p.click('[data-act=gen]'); await p.waitForSelector('[data-act=dl]', { timeout: 60000 });
  await p.screenshot({ path: OUT + '/08_export.png', fullPage: true });
  const files = await p.evaluate(async () => { const g = window.__fb.GEN(); const all = [g.merged, ...g.files]; const out = [];
    for (const x of all) { const buf = new Uint8Array(await x.blob.arrayBuffer()); let s = ''; for (let i = 0; i < buf.length; i += 8192) s += String.fromCharCode.apply(null, buf.subarray(i, i + 8192)); out.push([x.name, btoa(s)]); } return out; });
  for (const [n, d] of files) fs.writeFileSync(OUT + '/' + n, Buffer.from(d, 'base64'));
  console.log('Dateien:', files.map(f => f[0]).join(', ')); console.log('Fehler:', errs.length ? errs : 'keine');
  await b.close();
})();

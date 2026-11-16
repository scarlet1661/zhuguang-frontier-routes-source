// ART-UI-19 navigation map staging-p0 (Claude, MAIN573): the 6 CPU design PNGs (k01 place / k02 task / k03 refused write x 720 / 1080, harness hidden),
// the layout + interaction + vocabulary self-checks (checks.json) and the backup marker-state.json (shape IoU, grey contrast), all from the built
// navigation-map.html in headless Edge. The stub engine in the page only stands in for engineering fields; nothing here is a runtime observation.
// Usage: node nm_shots.js <playwright-core dir> <msedge.exe> <navigation-map.html> <nav.json> <out dir> [<MAIN575 native result.json>]
'use strict';
const { chromium } = require(process.argv[2]); const { pathToFileURL } = require('url'); const fs = require('fs'); const path = require('path');
const [EDGE, HTML, NAVP, OUT, NATIVE] = process.argv.slice(3); const NAV = JSON.parse(fs.readFileSync(NAVP, 'utf8')); fs.mkdirSync(path.join(OUT, 'shots'), { recursive: true });
const SHOTS = [['k01', 'place'], ['k02', 'task'], ['k03', 'fail']]; const PRESETS = ['place', 'task', 'fail', 'local', 'busy', 'readonly', 'interstellar', 'active', 'flight'];
const R = { checks: [], pass: true }; const ok = (name, cond, detail) => { R.checks.push({ name, pass: !!cond, detail }); if (!cond) R.pass = false; };
const inter = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true });
  const open = async (r, q) => { const p = await br.newPage({ viewport: { width: Math.round(1920 * r / 1080), height: r }, deviceScaleFactor: 1 }); const errs = [];
    p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(pathToFileURL(HTML).href + '?r=' + r + q); await p.waitForFunction(() => window.__ready === true, null, { timeout: 8000 }); p.errs = errs; return p; };
  // ---------------- 1. screenshots (card only)
  for (const r of [720, 1080]) for (const [k, pr] of SHOTS) { const p = await open(r, '&card=1&preset=' + pr); const f = 'cpu-design-' + k + '-' + pr + '-' + r + '.png';
    await p.screenshot({ path: path.join(OUT, 'shots', f) }); ok('no page error ' + f, p.errs.length === 0, p.errs); await p.close(); }
  // ---------------- 2. layout on every preset (SU; 720 px = SU x 2/3)
  const vocab = new Set([...Object.keys(NAV.vocabulary.installed), ...Object.keys(NAV.vocabulary.new), ...NAV.nodes.map(n => n.name), ...NAV.contracts.map(c => c.name), ...NAV.systems.map(s => s.tab), '启航 · C', '航行  F1', '靠港  F2', '作业  F3']);
  const names = NAV.nodes.map(n => n.name).join('|'); const tmpl = [new RegExp('^需在(' + names + ')接单$'), new RegExp('^交付地 (' + names + ')$'), /^(空间站|地表港) · 量子 \d+ 秒$/, /^跨星系跃迁 · 约 \d+秒$/, /^\d+(万)? km$/];
  const lay = await open(1080, '&card=1');
  for (const pr of PRESETS) { await lay.evaluate(k => window.__load(k), pr); const T = await lay.evaluate(() => window.__texts()); const vm = await lay.evaluate(() => window.__vm);
    const small = T.filter(t => t.size * 720 / 1080 < 14); ok(pr + ': every text >= 14 px at 720', small.length === 0, small.map(t => t.s));
    const ov = []; for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) if (inter(T[i], T[j]) > 1) ov.push([T[i].s, T[j].s]); ok(pr + ': no text overlaps text', ov.length === 0, ov);
    const marks = vm.markers.flatMap(m => (m.st.preview ? [{ x: m.at[0] - 22, y: m.at[1] - 22, w: 44, h: 44 }] : [{ x: m.at[0] - 13, y: m.at[1] - 13, w: 26, h: 26 }]).concat(m.st.task ? [{ x: m.at[0] + 10, y: m.at[1] - 31, w: 17, h: 24 }] : []));
    const lm = T.filter(t => t.role === 'placeName').flatMap(t => marks.filter(b => inter(t, b) > 1).map(() => t.s)); ok(pr + ': no place name on a marker', lm.length === 0, lm);
    const boxes = [NM_box(vm, 'map')].concat(vm.insets.map(i => i.box)); const out = T.filter(t => (t.role === 'placeName' || t.role === 'scale') && !boxes.some(b => t.x >= b.x + 4 && t.y >= b.y + 2 && t.x + t.w <= b.x + b.w - 4 && t.y + t.h <= b.y + b.h - 2));
    ok(pr + ': map words inside their view (4 SU margin)', out.length === 0, out.map(t => t.s));
    const bad = T.filter(t => !vocab.has(t.s) && !tmpl.some(re => re.test(t.s))); ok(pr + ': vocabulary (installed / declared new / catalog names / installed templates)', bad.length === 0, bad.map(t => t.s));
    const nul = T.filter(t => /null|NaN|undefined|量子/.test(t.s)); ok(pr + ': absent numbers hidden', nul.length === 0, nul.map(t => t.s));
    if (vm.card && vm.card.reason) { const n = T.filter(t => t.s.includes(vm.card.reason)).length; ok(pr + ': reason shown once, beside the action', n === 1, { reason: vm.card.reason, count: n }); } }
  function NM_box() { return { x: 208, y: 222, w: 1000, h: 740 }; }
  await lay.close();
  // ---------------- 3. interaction (harness page, 720)
  const p = await open(720, ''); const k = 720 / 1080;
  const st = () => p.evaluate(() => ({ S: window.__state(), log: window.__log(), vm: window.__vm }));
  const hit = async id => { const h = (await p.evaluate(() => window.__hits())).find(x => x.id === id); if (!h) throw new Error('no hit ' + id); return { x: (h.x + h.w / 2) * k, y: (h.y + h.h / 2) * k }; };
  const click = async id => { const c = await hit(id); await p.mouse.click(c.x, c.y); };
  const load = async pr => { await p.selectOption('#outcome', 'ok'); await p.evaluate(x => window.__load(x), pr); };
  await load('place'); await click('map:relay'); let s = await st();
  ok('marker click = preview only', s.log.length === 0 && s.S.previewDestinationId === 'relay' && s.S.committedDestinationId === 'meadow', s.S);
  await p.keyboard.press('Escape'); s = await st(); ok('Esc cancels the preview, committed unchanged, no command', s.log.length === 0 && s.S.previewDestinationId === null && s.S.committedDestinationId === 'meadow', s.S);
  await load('place'); await click('action'); s = await st(); ok('confirm = exactly one port:<id>', JSON.stringify(s.log) === JSON.stringify([{ command: 'port:belt_mine' }]) && s.S.committedDestinationId === 'belt_mine', s.log);
  await click('action'); await p.keyboard.down('c'); await p.keyboard.down('c'); await p.keyboard.up('c'); s = await st();
  ok('the confirming click / a held C cannot depart within 500 ms', s.log.length === 1, s.log);
  await p.waitForTimeout(650); await p.keyboard.down('c'); await p.keyboard.down('c'); await p.keyboard.down('c'); await p.keyboard.up('c'); s = await st();
  ok('C after the guard departs once; key repeat ignored', JSON.stringify(s.log) === JSON.stringify([{ command: 'port:belt_mine' }, { command: 'travel' }]), s.log);
  await load('place'); const c = await hit('action'); await p.mouse.dblclick(c.x, c.y); s = await st(); ok('double click on 设为目的地 = one commit, no departure', s.log.length === 1 && s.log[0].command === 'port:belt_mine', s.log);
  await load('place'); for (let i = 0; i < 5; i++) await p.keyboard.down('Enter'); await p.keyboard.up('Enter'); s = await st(); ok('Enter held does nothing (no new hotkey)', s.log.length === 0, s.log);
  await load('place'); await p.selectOption('#outcome', 'fail'); await click('action'); s = await st(); const T1 = await p.evaluate(() => window.__texts());
  ok('refused write keeps the old destination and the map', s.log.length === 1 && s.S.committedDestinationId === 'meadow' && s.S.feedback === '保存失败，本次操作未生效。' && s.vm.markers.find(m => m.id === 'meadow').st.committed && !s.vm.markers.find(m => m.id === 'belt_mine').st.committed && s.vm.lines.length === 1, { S: s.S, lines: s.vm.lines });
  ok('refusal reason shown once', T1.filter(t => t.s === '保存失败，本次操作未生效。').length === 1);
  await p.selectOption('#outcome', 'ok'); await p.waitForTimeout(50); await click('action'); s = await st(); ok('retry with the same action commits', s.log.length === 2 && s.S.committedDestinationId === 'belt_mine', s.log);
  const CON = Object.fromEntries(NAV.contracts.map(c => [c.id, c]));
  await load('task'); await click('task:belt_ore'); s = await st(); ok('remote task locates its pickup port, not the delivery', s.S.previewDestinationId === CON.belt_ore.pickup && s.S.previewDestinationId !== CON.belt_ore.delivery && s.log.length === 0, s.S.previewDestinationId);
  await click('task:surface_supply'); s = await st(); ok('local task -> 看委托   F2, no map preview, no command', s.vm.card && s.vm.card.action.caption === '看委托   F2' && s.S.previewDestinationId === null && s.log.length === 0, s.vm.card);
  await click('action'); s = await st(); ok('看委托   F2 opens the existing order detail only', JSON.stringify(s.log) === JSON.stringify([{ open: 'orders', id: 'surface_supply' }]), s.log);
  await load('active'); await click('task:outer_supply'); s = await st(); ok('loaded task locates the contracted delivery port', s.S.previewDestinationId === CON.outer_supply.delivery && s.log.length === 0, s.S.previewDestinationId);
  const blocked = {}; for (const pr of ['busy', 'readonly', 'interstellar', 'active', 'flight']) { await load(pr); const v = (await st()).vm; blocked[pr] = { reason: v.card && v.card.reason, action: v.card && v.card.action };
    if (v.card && v.card.action) { await click('action'); } }
  s = await st(); ok('blocked states: action disabled or absent, one reason each, clicks produce nothing', Object.values(blocked).every(b => b.reason && (!b.action || !b.action.enabled)) && s.log.length === 0, blocked);
  ok('no page error (interaction)', p.errs.length === 0, p.errs);
  // ---------------- 3b. cross-check: the MAIN575 native controller frames fed straight into adapt() (field names unchanged; no rendering claim)
  if (NATIVE) { const frames = JSON.parse(fs.readFileSync(NATIVE, 'utf8').replace(/^﻿/, '')).frames;
    const res = await p.evaluate(F => Object.entries(F).map(([k, f]) => { let vm; try { vm = NM.adapt(NAV, f); } catch (e) { return { k, error: String(e) }; }
      const cur = vm.markers.filter(m => m.st.current).map(m => m.id), com = vm.markers.filter(m => m.st.committed).map(m => m.id), c = vm.card || {};
      const words = [c.title, c.sub, c.reason, c.action && c.action.caption, ...vm.tasks.map(t => t.value)].filter(x => x !== null && x !== undefined);
      const taskOk = (f.taskLinks || []).every(t => { const r = vm.tasks.find(v => v.id === t.id); if (t.stage === 'settled') return !r; if (!r) return false;
        return t.nextAction === 'orders' ? r.intent && r.intent.type === 'openOrder' : t.nextAction === 'preview' ? r.intent && r.intent.type === 'preview' && r.intent.id === t.targetId : true; });
      return { k, current: cur, committed: com, card: { title: c.title, sub: c.sub, reason: c.reason, action: c.action && { caption: c.action.caption, enabled: c.action.enabled } },
        dockOk: f.dockedId ? cur.length === 1 && cur[0] === f.dockedId : cur.length === 0, committedOk: com.length === 1 && com[0] === f.committedDestinationId,
        feedbackOk: !f.feedback || c.reason === f.feedback, flightOk: f.dockedId ? true : (!c.action && c.reason === (f.confirmReason || '航行中只能查看；停靠后再选择。')),
        taskOk, stages: [...new Set((f.taskLinks || []).map(t => t.stage))], nullWords: words.filter(w => /null|NaN|undefined/.test(String(w))) }; }), frames);
    for (const r of res) ok('native frame ' + r.k + ' adapts (dock / destination / feedback / in-flight / task intents)', !r.error && r.dockOk && r.committedOk && r.feedbackOk && r.flightOk && r.taskOk && r.nullWords.length === 0, r);
    R.nativeFrames = { source: NATIVE, frames: res }; }
  await p.close();
  // ---------------- 4. backup: marker-state board (each state glyph alone, rasterised in the page)
  const b = await open(1080, '&card=1');
  const MS = await b.evaluate(async () => {
    const NS = 'http://www.w3.org/2000/svg', states = { neutral: {}, current: { current: true }, committed: { committed: true }, preview: { preview: true }, task: { task: true, bare: true } };
    const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
    const raster = async st => { const s = document.createElementNS(NS, 'svg'); s.setAttribute('xmlns', NS); s.setAttribute('width', 200); s.setAttribute('height', 200); s.setAttribute('viewBox', '0 0 100 100'); const g = document.createElementNS(NS, 'g'); s.appendChild(g); mark(st, 50, 50, g);
      const img = new Image(); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(s)); await img.decode(); const cv = document.createElement('canvas'); cv.width = cv.height = 200; const x = cv.getContext('2d'); x.drawImage(img, 0, 0);
      const d = x.getImageData(0, 0, 200, 200).data, m = new Uint8Array(40000); let lsum = 0, n = 0; const W = [1, 3, 5].map(i => parseInt(C.well.slice(i, i + 2), 16)); const Gw = (0.2126 * W[0] + 0.7152 * W[1] + 0.0722 * W[2]) / 255;
      for (let i = 0; i < 40000; i++) { if (d[i * 4 + 3] <= 64) continue; const L = (0.2126 * d[i * 4] + 0.7152 * d[i * 4 + 1] + 0.0722 * d[i * 4 + 2]) / 255; if (Math.abs(L - Gw) < 0.08) continue; m[i] = 1; lsum += L; n++; }   /* ink only: pixels visibly off the map well */
      return { m, px: n, grey: n ? lsum / n : 0 }; };
    const R = {}; for (const k in states) R[k] = await raster(states[k]); const keys = Object.keys(states), iou = {};
    for (let i = 0; i < keys.length; i++) for (let j = i + 1; j < keys.length; j++) { let a = 0, u = 0; const A = R[keys[i]].m, B = R[keys[j]].m; for (let p = 0; p < 40000; p++) { if (A[p] && B[p]) a++; if (A[p] || B[p]) u++; } iou[keys[i] + '|' + keys[j]] = +(a / u).toFixed(3); }
    const well = C.well, Lw = lum(well); const out = {};                                        /* the template's map-well colour */
    for (const k of keys) { const g = R[k].grey, Lg = Math.pow(g, 2.2); out[k] = { pixels: R[k].px, meanGrey: +g.toFixed(3), contrastToWell: +(((Math.max(Lg, Lw) + 0.05) / (Math.min(Lg, Lw) + 0.05))).toFixed(2) }; }
    const both = async (a, b2) => { const r = await raster(Object.assign({}, states[a], states[b2], { bare: false })); return r.px; };
    const sheet = document.createElementNS(NS, 'svg'); sheet.setAttribute('xmlns', NS); sheet.setAttribute('viewBox', '0 0 300 60'); sheet.setAttribute('width', 600); sheet.setAttribute('height', 120);
    const bg = document.createElementNS(NS, 'rect'); bg.setAttribute('width', 300); bg.setAttribute('height', 60); bg.setAttribute('fill', C.well); sheet.appendChild(bg);
    keys.forEach((k, i) => { const g = document.createElementNS(NS, 'g'); g.setAttribute('id', 'mark-' + k); const t = document.createElementNS(NS, 'title'); t.textContent = k; g.appendChild(t); sheet.appendChild(g); mark(states[k], 30 + i * 60, 34, g); });
    const svgText = new XMLSerializer().serializeToString(sheet);
    return { svgText, glyphs: out, iou, combined: { 'preview+task': await both('preview', 'task'), 'committed+task': await both('committed', 'task'), 'current+task': await both('current', 'task') }, well }; });
  const maxIou = Math.max(...Object.values(MS.iou)); const minC = Math.min(...Object.values(MS.glyphs).map(g => g.contrastToWell));
  ok('backup: state glyphs differ in shape (pairwise IoU <= 0.5)', maxIou <= 0.5, MS.iou); ok('backup: every glyph >= 3:1 grey contrast to the map well', minC >= 3, MS.glyphs);
  fs.mkdirSync(path.join(OUT, 'marks'), { recursive: true }); fs.writeFileSync(path.join(OUT, 'marks', 'state-marks.svg'), MS.svgText + '\n'); delete MS.svgText;
  fs.writeFileSync(path.join(OUT, 'marker-state.json'), JSON.stringify({ rule: 'each state glyph drawn alone by the page mark() at 2x; shape = ink pixels (alpha > 64 and grey differing from the map well by >= 0.08, so a well-coloured fill does not count); IoU between shapes; contrast = WCAG ratio of the mean glyph grey to the map well colour; combined = pixel count of the stacked glyphs at one port', ...MS, maxIou, minContrast: minC }, null, 1));
  await b.close(); await br.close();
  R.note = 'CPU design sample in headless Edge; the in-page stub engine stands in for engineering fields (fixture.json); not a runtime or Slate observation';
  fs.writeFileSync(path.join(OUT, 'checks.json'), JSON.stringify(R, null, 1)); console.log('NM_SHOTS pass', R.pass, R.checks.filter(c => !c.pass).map(c => c.name + ' ' + JSON.stringify(c.detail)).join('\n'));
})().catch(e => { console.error('NM_SHOTS FAILED', e); process.exit(1); });

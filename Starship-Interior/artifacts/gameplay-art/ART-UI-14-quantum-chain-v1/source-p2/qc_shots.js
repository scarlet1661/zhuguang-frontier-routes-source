// ART-UI-14 quantum chain staging-p2 (Claude, MAIN442 repairs): only what E442-01 / 02 / 03 change.
//   A  the adapter on the six engineering probe inputs (Automation/Evidence/Quantum442/adapter-probes.json) and a few inputs of the same kind
//   B  the page: service panel at 380 SU, no destination list in flight, X from the guard input, no synthesised Interrupted
// Earlier checks (66 of staging-p0, 63 of staging-p1) are not repeated. Two images only: the changed route overview at 720p and 1080p.
// Usage: node qc_shots.js <playwright-core dir> <edge exe> <quantum-sample.html> <out dir> <adapter.js> <adapter-probes.json>
const [PW, EDGE, HTML, OUT, ADAPTER, PROBES] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adapt } = require(ADAPTER);
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const res = {}; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b); const lab = l => l && l.map(g => g.label + ':' + g.state);
(async () => {
  const rows = Object.fromEntries(JSON.parse(fs.readFileSync(PROBES, 'utf8')).rows.map(r => [r.id, r.input])); let a;
  a = adapt(rows.local_depart); check('A E442-01 probe local_depart: not docked, no 启航, no chain; the installed ModeId passes through', !a.docked && a.modeId === 'depart' && a.mode !== '停靠' && a.actions.c === null && a.strip === null && eq(a.overview.nodes.map(n => n.label), ['启明港', '远望站']) && !a.auto, a);
  a = adapt(rows.unknown_chain); check('A E442-02 probe unknown_chain: Count 0 gives no strip and the two ports only', a.strip === null && eq(lab(a.overview.nodes), ['启明港:done', '远望站:next']) && !a.legs.known && a.mode === '量子航行', [a.strip, lab(a.overview.nodes)]);
  a = adapt(rows.invalid_index); check('A E442-02 probe invalid_index: Index -1 marks no quantum leg current', eq(lab(a.strip), ['离港:done', '量子 1:next', '量子 2:next', '进近:next']) && a.legs.index === -1 && !a.overview.nodes.some(n => n.kind === 'quantum' && n.state === 'current'), lab(a.strip));
  a = adapt(rows.null_eta); check('A E442-02 probe null_eta: hidden, not zero', a.eta === -1 && a.progress === -1, a.eta);
  a = adapt(rows.braking); check('A probe braking still holds: 制动, layer on, no countdown', a.mode === '制动' && a.quantum.show && a.quantum.streaks > 0 && a.eta === -1, a.mode);
  a = adapt(rows.paused); check('A probe paused still holds: 暂停, layer shown and frozen, no countdown, no cue, no command', a.mode === '暂停' && a.quantum.show && !a.quantum.animate && a.eta === -1 && !a.allowCues && a.actions.c === null, a.mode);
  const S = o => Object.assign({ HasTransit: true, Valid: true, Suspended: false, ShowQuantum: true, Animate: true, AllowCues: true, Phase: 'cruise', QuantumPhase: 'cruise', Control: 'navigation', BlockReason: '', PhaseProgress: .5, QuantumLegIndex: 0, QuantumLegCount: 2, QuantumLegProgress: .5 }, o);
  const U = o => Object.assign({ docked: false, modeId: 'quantum_cruise', origin: '启明港', destination: '远望站', destinationType: '空间站', segment: 'quantum', eta: 20, progress: .5 }, o);
  for (const [nm, ui] of [['manual local flight', { modeId: 'manual', mode: '手动' }], ['local approach', { modeId: 'arrive', mode: '进港' }], ['docking flag missing', { modeId: 'idle', mode: '待命', docked: undefined }]]) {
    a = adapt({ snapshot: { HasTransit: false, Valid: true, QuantumLegCount: 0, QuantumLegIndex: -1 }, ui: U(Object.assign({ segment: '' }, ui)), preview: { valid: true, quantumLegs: 2 } });
    check('A E442-01 ' + nm + ' without a stellar transfer: never 停靠 / 启航; the installed word is passed through; a docked preview is not used', !a.docked && a.mode === ui.mode && a.actions.c === null && a.strip === null && a.overview.nodes.length === 2, a);
  }
  a = adapt({ snapshot: { HasTransit: false, Valid: true }, ui: U({ docked: true, modeId: 'docked', segment: '' }), preview: { valid: true, quantumLegs: 2 } }); check('A docked only from ui.docked: 停靠, preview legs upcoming, 启航', a.docked && a.mode === '停靠' && eq(lab(a.overview.nodes), ['启明港:current', '量子 1:next', '量子 2:next', '远望站:next']) && a.actions.c.caption === '启航', lab(a.overview.nodes));
  a = adapt({ snapshot: { HasTransit: false, Valid: true }, ui: U({ modeId: 'idle', mode: '待命', segment: '', travelCaption: '导航接管', travelEnabled: true }) }); check('A local flight shows the installed TravelCaption as given, nothing of its own', a.actions.c && a.actions.c.caption === '导航接管' && a.actions.c.enabled === true, a.actions);
  for (const e of [undefined, NaN, Infinity, -1, '12', null]) { a = adapt({ snapshot: S({}), ui: U({ eta: e }) }); check('A eta ' + String(e) + ' (' + typeof e + ') is hidden', a.eta === -1, a.eta); }
  a = adapt({ snapshot: S({}), ui: U({ eta: 0 }) }); check('A eta 0 is a real value and shows', a.eta === 0, a.eta);
  a = adapt({ snapshot: S({ QuantumLegCount: 3, QuantumLegIndex: 7 }), ui: U({}) }); check('A index beyond the count marks nothing current', a.legs.index === -1 && !a.strip.some(g => g.kind === 'quantum' && g.state === 'current'), lab(a.strip));
  for (const [sb, cs, show, en] of [[true, true, true, true], [true, false, true, false], [true, undefined, true, false], [false, true, false, false], [undefined, true, false, false]]) { a = adapt({ snapshot: S({}), ui: U({ showBrake: sb, canStop: cs }) }); check('A X from the guard inputs showBrake ' + sb + ' / canStop ' + cs, (a.actions.x !== null) === show && (!show || a.actions.x.enabled === en), a.actions.x); }
  // ---------------- B: the page
  const browser = await chromium.launch({ executablePath: EDGE, headless: true, args: ['--allow-file-access-from-files'] });
  async function open(r, route) { const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 }, deviceScaleFactor: 1 }); p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1&manual=1&reduced=0&route=${route}`); await p.waitForFunction(() => window.__ready && window.__tex() === 3); return p; }
  const St = p => p.evaluate(() => __state()); const key = (p, k) => p.evaluate(k => __key(k), k); const run = (p, s, st = 0.05) => p.evaluate(([s, st]) => __run(s, st), [s, st]); const set = (p, o) => p.evaluate(o => __set(o), o); const cues = s => s.delivered.map(d => d.cue);
  for (const r of [1080, 720]) {
    const t = 'B r' + r + ' '; let p = await open(r, 'chain2'), s = await St(p);
    check(t + 'E442-03 docked page: 380 SU wide, 32 from the right and top, hit areas inside the 352 SU inner width, bottom clear of the 100 SU margin', s.page && s.page.w === 380 && s.page.x === 1508 && s.page.y === 32 && s.hits.every(h => h.x >= 1522 && h.x + h.w <= 1874) && s.page.y + s.page.h <= 980, s.page);
    check(t + 'docked: seven selectable ports, the overview and 启航 · C', s.hits.filter(h => h.id.startsWith('port:')).length === 7 && s.hits.some(h => h.id === 'key:c') && eq(lab(s.A.overview.nodes), ['启明港:current', '量子 1:next', '量子 2:next', '远望站:next']), lab(s.A.overview.nodes));
    await key(p, 'c'); await run(p, 12); await p.evaluate(() => __click('services')); s = await St(p);
    check(t + 'E442-03 in flight the opened page is read-only: no port list, same width, overview with the current leg', s.pageOpen && s.page.w === 380 && !s.hits.some(h => h.id.startsWith('port:')) && eq(lab(s.A.overview.nodes), ['启明港:done', '量子 1:current', '量子 2:next', '远望站:next']) && !s.A.docked, [s.hits.map(h => h.id), lab(s.A.overview.nodes)]);
    await p.evaluate(() => __click('services')); const n0 = cues(s).length; await key(p, 'x'); await p.evaluate(() => __manual_report()); await run(p, 0.5); s = await St(p);
    check(t + 'manual report alone delivers no Interrupted (answer 5): 手动待命, layer off, no cue', s.A.mode === '手动待命' && !s.A.quantum.show && cues(s).length === n0 && s.shots.length === 0, cues(s));
    await p.evaluate(() => __cue('Interrupted')); s = await St(p); check(t + 'an Interrupted cue given as input is consumed once through the cursor', cues(s).length === n0 + 1 && cues(s).slice(-1)[0] === 'Interrupted', cues(s));
    await key(p, 'c'); await run(p, 1); await set(p, { handoff: null }); s = await St(p); check(t + 'guard not given: 制动 · X is drawn disabled and X does nothing', s.A.actions.x && s.A.actions.x.enabled === false && !s.hits.some(h => h.id === 'key:x'), s.A.actions.x); await key(p, 'x'); s = await St(p); check(t + 'X with the guard missing leaves 量子航行', s.A.mode === '量子航行', s.A.mode); await p.close();
    p = await open(r, 'unknown'); await key(p, 'c'); await run(p, 12); await p.evaluate(() => __click('services')); s = await St(p);
    check(t + 'E442-02 unknown chain in flight: no leg strip at all, overview = the two ports, no countdown', s.A.strip === null && eq(s.A.overview.nodes.map(n => n.label), ['启明港', '远望站']) && s.A.eta === -1, [s.A.strip, lab(s.A.overview.nodes)]); await p.close();
    p = await open(r, 'chain6'); await key(p, 'c'); await run(p, 30); await p.evaluate(() => __click('services')); s = await St(p); check(t + 'long chain in the 352 SU page: six rows, page still inside the screen', s.A.overview.nodes.length === 6 && s.page.y + s.page.h <= 980, s.page); await p.close();
    const dir = mk(path.join(OUT, 'frames', String(r))); p = await open(r, 'chain2'); s = await St(p); check(t + 'frame k01-flight-page-route-overview', s.pageOpen && s.A.docked, s.A.mode); await p.screenshot({ path: path.join(dir, 'k01-flight-page-route-overview.png') }); await p.close();
  }
  await browser.close(); const n = Object.keys(res).length, ok = Object.values(res).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'quantum-check.json'), JSON.stringify({ task: 'ART-UI-14 quantum chain staging-p2 (MAIN442 repairs)', passed: ok, total: n, errors, scope: 'only E442-01 / 02 / 03: adapter on the engineering probe inputs and similar inputs (node); page geometry and guards (headless Edge). Earlier checks not repeated.', checks: res }, null, 1));
  console.log('QC_SHOTS', ok + '/' + n, errors.length ? 'ERRORS\n' + errors.slice(0, 14).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

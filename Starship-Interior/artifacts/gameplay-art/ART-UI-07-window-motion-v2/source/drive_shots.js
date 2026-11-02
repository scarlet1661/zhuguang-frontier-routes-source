// ART-UI-07-WINDOW-DRIVE (Claude, MAIN307 + MAIN308): from the continuous-drive sample -
//   keyframes/<r>/      four moments (偏航 f26, 回正 f56, 港外停稳 f100, 已停靠 f310), seat and chase, readings hidden; 1080p (the 720p
//                       original upsampled) and 720p (the original)
//   readings/1080/      the same four with the readout on (the helm's own fields for the frame)
//   firstswitch/<r>/    the first V from the seat: re-flight A at frame 6, re-flight B at frame 260 - the seat just before (the
//                       continuous run), the re-flight's first chase frame readings hidden and as captured, the continuous chase one
//                       frame later
//   reduced/720/        the reduced-motion end states, each shown from its own measured frame
//   clips/09-drive, clips/10-first-switch-b   the sample played by keys (frames, keys.json)
//   drive-check.json    the checks; overlay-boxes.json the sample's own boxes on every shot (for the pixel check)
// Keyframes, end states and first-switch shots load the client PNGs (?pngroot); the clips and the checks the packaged sample's frames.
// Usage: node drive_shots.js <playwright-core dir> <edge exe> <drive-sample.html> <游戏 root> <out dir>
const [PW, EDGE, HTML, ROOT, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href, pngroot = encodeURIComponent(pathToFileURL(ROOT).href); const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(w, h, extra = '') {
    const p = await browser.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?clock=manual&ui=0${extra}`); await p.evaluate(() => document.fonts.ready); p.step = ms => p.evaluate(ms => __step(ms), ms); return p;
  }
  const TXT = {}, BOX = {};
  const shot = async (p, file, key) => { const r = await p.evaluate(() => __ready()); if (!r.every(([w, h, c]) => w >= 1280 && c)) errors.push('image not ready ' + file);
    await p.screenshot({ path: file }); const rel = path.relative(OUT, file).replace(/\\/g, '/');
    BOX[rel] = await p.evaluate(() => [...document.querySelectorAll('.info,.readout')].map(e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); }));
    if (key) TXT[key] = (await p.textContent('#frame')).replace(/\s+/g, ' ').trim(); };
  const KF = [[26, 'k1-yaw'], [56, 'k2-back'], [100, 'k3-stopped'], [310, 'k4-docked']];
  for (const r of [1080, 720]) { const dir = mk(path.join(OUT, 'keyframes', String(r))); const p = await open(r === 1080 ? 1920 : 1280, r === 1080 ? 1080 : 720, `&r=${r}&fit=0&reduced=0&pngroot=${pngroot}`);
    for (const [n, k] of KF) for (const v of ['seat', 'chase']) { await p.evaluate(([n, v]) => { __set({ view: v, read: false }); __go(n); }, [n, v]); await shot(p, path.join(dir, `${k}-${v}.png`), `${r}/${k}-${v}`); }
    if (r === 1080) { const rd = mk(path.join(OUT, 'readings', '1080'));
      for (const [n, k] of KF) for (const v of ['seat', 'chase']) { await p.evaluate(([n, v]) => { __set({ view: v, read: true }); __go(n); }, [n, v]); await shot(p, path.join(rd, `${k}-${v}.png`), `read/${k}-${v}`); } }
    // the first V from the seat (MAIN308 re-flights): seat before, the re-flight's first chase frame (hidden / as captured), the continuous chase next frame
    const fd = mk(path.join(OUT, 'firstswitch', String(r)));
    for (const fl of ['A', 'B']) { const n = await p.evaluate(fl => { __chapter(fl); __set({ read: false }); return __state().idx; }, fl);
      await shot(p, path.join(fd, `${fl}-f${n}-0seat.png`), `first/${r}/${fl}-0seat`); await p.keyboard.press('v');
      await shot(p, path.join(fd, `${fl}-f${n}-1first-hidden.png`), `first/${r}/${fl}-1first-hidden`); await p.evaluate(() => __set({ read: true }));
      await shot(p, path.join(fd, `${fl}-f${n}-2first-readings.png`), `first/${r}/${fl}-2first-readings`); await p.evaluate(() => __set({ read: false })); await p.keyboard.press('ArrowRight');
      await shot(p, path.join(fd, `${fl}-f${n + 1}-3continuous.png`), `first/${r}/${fl}-3continuous`); }
    await p.close(); }
  const CUT = [[0, 'r0-approach'], [26, 'r1-yaw-end'], [56, 'r2-back-end'], [57, 'r3-x'], [79, 'r4-stopped'], [105, 'r5-c'], [127, 'r6-autodock'], [310, 'r7-docked']];
  { const dir = mk(path.join(OUT, 'reduced', '720')); const p = await open(1280, 720, `&r=720&fit=0&reduced=1&pngroot=${pngroot}`);
    for (const [n, k] of CUT) for (const v of ['seat', 'chase']) { await p.evaluate(([n, v]) => { __set({ view: v, read: false, mode: 'replay' }); __go(n); }, [n, v]); await shot(p, path.join(dir, `${k}-${v}.png`), `reduced/${k}-${v}`); }
    await p.close(); }
  // ---------- clips (1280 x 720, the 1080p tier scaled; 40 ms per picture = real time, each client frame shown twice) ----------
  async function clip(name, setup, script) { const dir = mk(path.join(OUT, 'clips', name)); const p = await open(1280, 720, '&r=1080&fit=1&reduced=0'); const keys = []; let i = 0, guard = 0;
    const snap = async () => { await p.evaluate(() => __ready()); await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); i++; await p.step(40); };
    const S = () => p.evaluate(() => __state());
    const api = { snap, hold: async n => { for (let k = 0; k < n; k++) await snap(); }, key: async k => { await p.keyboard.press(k); keys.push([i, k]); },
      until: async n => { while ((await S()).idx < n && guard++ < 3000) await snap(); }, gate: async g => { while ((await S()).gate !== g && guard++ < 3000) await snap(); } };
    await p.evaluate(setup); await script(api); fs.writeFileSync(path.join(dir, 'keys.json'), JSON.stringify(keys)); await p.close(); return i; }
  await clip('09-drive', () => { __set({ mode: 'hand', view: 'seat', chaseSeen: false, read: false }); __go(0); }, async c => {
    await c.hold(8); await c.key(' '); await c.gate('V'); await c.hold(15); await c.key('v'); await c.until(20); await c.key('h'); await c.until(45); await c.key('v');
    await c.gate('X'); await c.hold(12); await c.key('x'); await c.until(70); await c.key('h'); await c.until(90); await c.key('v'); await c.gate('C'); await c.hold(12); await c.key('c');
    await c.until(120); await c.key(' '); await c.hold(6); for (const k of ['ArrowLeft', 'ArrowLeft', 'ArrowRight', 'ArrowRight']) { await c.key(k); await c.hold(6); } await c.key(' ');
    await c.until(160); await c.key('v'); await c.until(205); await c.key('v'); await c.until(290); await c.key('h'); await c.until(310); await c.hold(30); });
  await clip('10-first-switch-b', () => { __set({ read: false }); __chapter('B'); }, async c => { await c.hold(12); await c.key('v'); await c.hold(10); await c.key(' '); await c.until(310); await c.hold(25); });
  fs.writeFileSync(path.join(OUT, 'overlay-boxes.json'), JSON.stringify(BOX));
  // ---------- checks (the packaged sample, its own frames) ----------
  const run = {}, notes = {}; const p = await open(1920, 1080, '&r=1080&fit=0&reduced=0'); const S = () => p.evaluate(() => __state());
  notes.frames = await p.evaluate(async () => { const dec = async u => { const im = new Image(); im.src = u; await im.decode(); return im.naturalWidth + 'x' + im.naturalHeight; }; const out = {};
    for (const v of ['seat', 'chase']) { let ok = 0; for (const u of __frames(v)) if (await dec(u) === '1280x720') ok++; out[v] = [__frames(v).length, ok]; }
    for (const [fl, R] of Object.entries(__re())) for (const [r, ph] of Object.entries(R)) { let ok = 0, n = 0; for (const e of Object.values(ph)) for (const u of [e.orig, e.hidden]) { n++; if (await dec(u) === (r === '1080' ? '1920x1080' : '1280x720')) ok++; } out[`${fl}${r}`] = [n, ok]; }
    return out; });
  run.allFramesEmbedded = Object.entries(notes.frames).every(([k, [n, ok]]) => n === ok && n === (k === 'seat' || k === 'chase' ? 311 : 24)) && Object.keys(notes.frames).length === 6;
  const EV = await p.evaluate(() => __run.events), R = await p.evaluate(() => __run.frames); notes.events = EV;
  run.eventsFromRun = JSON.stringify(EV) === JSON.stringify({ yaw: 10, back: 27, x: 57, stop: 79, c: 105, align: 127, dock: 310 });
  // the readout of every frame is that frame's helm fields; empty where the helm had none; once docked the approach readings are away
  const rows = await p.evaluate(() => { const out = []; __set({ read: true, view: 'seat' }); for (let n = 0; n <= 310; n++) { __go(n);
      out.push({ n, st: __state().status, cells: [...document.querySelectorAll('.readout td')].map(td => td.textContent), tag: document.querySelector('.tag').textContent }); } return out; });
  const cell = (r, k) => r.cells[r.cells.indexOf(k) + 1], vv = s => s === '—' ? '' : s;
  run.helmReadoutEveryFrame = rows.every(r => { const h = R[r.n].helm;
    return cell(r, '模式') === h.mode && cell(r, '航速') === vv(h.readout) && cell(r, '航速变化') === h.trend && cell(r, '距港') === h.range.replace(/^距港 /, '') && cell(r, '距港变化') === h.closing &&
      (r.n === 310 ? cell(r, '横偏') === '' : cell(r, '横偏').endsWith(' m')); });
  const st = n => rows[n].st;
  run.fourMoments = st(56) === '手动' && st(57) === '制动' && cell(rows[57], '航速') === '35 m/s' && rows.findIndex(r => r.st === '待命') === 79 && rows.slice(79, 105).every(r => r.st === '待命') &&
    st(105) === '进港' && cell(rows[105], '距港') === '137 m' && rows.findIndex(r => r.st === '已停靠') === 310 && ['航速', '航速变化', '距港', '距港变化', '横偏'].every(k => cell(rows[310], k) === '');
  notes.moments = Object.fromEntries([57, 79, 87, 105, 310].map(n => [n, rows[n].cells.join(' ')]));
  // X: the sample holds on frame 56; X shows frame 57 at once - 制动 35 m/s, not stopped; 待命 comes 22 frames later
  await p.evaluate(() => { __set({ read: true, mode: 'hand', reduced: false, view: 'chase' }); __go(30); __set({ playing: true }); }); await p.keyboard.press('x'); const early = await S();
  await p.step(4000); const atGate = await S(); await p.keyboard.press('x'); const afterX = await S(); const xText = await p.textContent('.readout');
  let t = 0; while ((await S()).status !== '待命' && t < 5000) { await p.step(40); t += 40; } notes.x = { early: early.idx, atGate: [atGate.idx, atGate.gate], afterX: [afterX.shown, afterX.status], stopAfterMs: t };
  run.xHoldsThenBrakes = atGate.idx === 56 && atGate.gate === 'X' && afterX.shown === 57 && afterX.status === '制动' && /35 m\/s/.test(xText) && t >= 22 * 80 - 40;
  await p.evaluate(() => { __go(60); }); await p.keyboard.press('c'); const earlyC = await S();
  await p.evaluate(() => { __go(90); }); await p.keyboard.press('c'); const afterC = await S(); const cText = await p.textContent('.readout');
  let dockedEarly = false; for (let k = 0; k < 205 * 2 + 10; k++) { const s = await S(); if (s.idx < 310 && s.status === '已停靠') dockedEarly = true; if (s.idx >= 310) break; await p.step(40); }
  const end = await S(); notes.c = { earlyC: earlyC.idx, afterC: [afterC.shown, afterC.status], end: [end.idx, end.status] };
  run.cHandsOverNotDocked = earlyC.idx === 60 && afterC.shown === 105 && afterC.status === '进港' && cText.includes('137 m') && !dockedEarly && end.idx === 310 && end.status === '已停靠';
  run.earlyKeysIgnored = early.idx === 30 && earlyC.idx === 60 && earlyC.ignored.C >= 1 && early.ignored.X >= 1;
  // the run's own presses (R): no hold, X at 57 and C at 105 lit on those frames only
  await p.evaluate(() => { __set({ mode: 'replay', read: false, view: 'seat' }); __go(0); __set({ playing: true }); }); const lit = {};
  for (let k = 0; k < 340 * 2; k++) { const s = await S(); if (s.idx >= 310) break; const on = await p.evaluate(() => [...document.querySelectorAll('.stage:first-child .kc.on')].map(e => e.dataset.k));
    for (const q of on) (lit[q] = lit[q] || new Set()).add(s.idx); await p.step(40); }
  notes.lit = Object.fromEntries(Object.entries(lit).map(([k, s]) => [k, [Math.min(...s), Math.max(...s), s.size]]));
  run.replayPressesAtTheRunsFrames = [...lit.X].join() === '57' && [...lit.C].join() === '105' && Math.min(...lit.A) === 10 && Math.min(...lit.W) === 10 && Math.max(...lit.W) === 26 && !lit.V;
  // switching views or the readout never moves the time
  await p.evaluate(() => { __set({ mode: 'replay', read: false, view: 'seat', rate: 1 }); __go(0); __set({ playing: true }); }); await p.step(400); const k0 = (await S()).idx;
  const seen = []; for (const k of ['v', 'h', 'v', 'h', 'b', 'v', 'v']) { await p.keyboard.press(k); const s = await S(); seen.push([k, s.idx, s.view, s.stages.map(x => x.n).join('/')]); }
  await p.step(800); const k1 = (await S()).idx; notes.keepTime = { k0, seen, k1 };
  run.viewAndReadingsKeepTime = seen.every(([, i, , ns]) => i === k0 && ns.split('/').every(n => +n === k0)) && k1 === k0 + 10 && seen.map(s => s[2]).join() === 'chase,chase,seat,seat,both,seat,chase';
  // the first V from the seat: re-flight A's frame 6 (then the continuous chase), re-flight B's frame 260; only the first switch is a re-flight's
  const reSuffix = (fl, n, v) => p.evaluate(([fl, n, v]) => __re()[fl]['1080'][n][v].slice(-64), [fl, n, v]);
  await p.evaluate(() => { __set({ mode: 'hand', read: false, view: 'seat', chaseSeen: false }); __go(0); __set({ playing: true }); }); await p.step(1000); const gA = await S();
  await p.keyboard.press('v'); const fA = await S(); await p.step(80); const nA = await S();
  run.firstSwitchA = gA.idx === 6 && gA.gate === 'V' && fA.stages[0].re === 'A' && fA.stages[0].n === 6 && fA.stages[0].src === await reSuffix('A', 6, 'hidden') && /复飞 A · 第 6 帧.*MAIN308 独立复飞 1080p 原图/.test(fA.stages[0].tag)
    && nA.idx === 7 && nA.stages[0].re === '' && /MAIN307 r2 连续/.test(nA.stages[0].tag);
  await p.keyboard.press('v'); await p.evaluate(() => { __go(255); __set({ playing: true }); }); let gateAt260 = false; for (let k = 0; k < 30; k++) { const s = await S(); if (s.gate === 'V') gateAt260 = true; await p.step(40); }
  await p.evaluate(() => __go(260)); await p.keyboard.press('v'); const again = await S();
  run.firstSwitchOnlyOnce = !gateAt260 && again.view === 'chase' && again.stages[0].re === '' && again.stages[0].n === 260;
  await p.evaluate(() => { __set({ read: true }); __chapter('B'); }); const gB = await S(); await p.keyboard.press('v'); const fB = await S();
  run.firstSwitchB = gB.idx === 260 && gB.view === 'seat' && fB.stages[0].re === 'B' && fB.stages[0].n === 260 && fB.stages[0].src === await reSuffix('B', 260, 'orig') && /复飞 B · 第 260 帧.*现装读数/.test(fB.stages[0].tag);
  notes.first = { A: [gA.idx, gA.gate, fA.stages[0].tag, nA.stages[0].tag], B: [gB.idx, fB.stages[0].tag], gateAt260 };
  // right mouse in the chase view: kept over V and back; Home drops it
  await p.evaluate(() => { __set({ read: false, view: 'chase' }); __go(200); }); await p.click('.stage', { button: 'right' }); const o1 = (await S()).orbit;
  await p.keyboard.press('v'); await p.keyboard.press('v'); const o2 = await S(); await p.keyboard.press('Home'); const o3 = await S();
  run.lookAroundKeptHomeResets = o1 === true && o2.orbit === true && o2.view === 'chase' && /右键观察/.test(o2.stages[0].tag) && o3.orbit === false && !/右键观察/.test(o3.stages[0].tag);
  // the re-flight viewer: every photo in order, its own input on it, hidden or as captured with H
  const viewerSeq = async fl => { await p.evaluate(fl => { __set({ read: false }); __viewer(fl, 0); }, fl); const out = [];
    for (let k = 0; k < 12; k++) { const s = await S(); out.push({ n: s.rf.n, re: s.stages[0].re, on: await p.evaluate(() => [...document.querySelectorAll('.kc.on')].map(e => e.dataset.k).join('+')),
      since: await p.textContent('.since'), hidden: s.stages[0].src === await p.evaluate(([fl, n]) => __re()[fl]['1080'][n].hidden.slice(-64), [fl, s.rf.n]) }); await p.keyboard.press('ArrowRight'); }
    await p.keyboard.press('h'); const s = await S(); const orig = s.stages[0].src === await p.evaluate(([fl, n]) => __re()[fl]['1080'][n].orig.slice(-64), [fl, s.rf.n]); await p.keyboard.press('h'); return { out, orig }; };
  const vA = await viewerSeq('A'), vB = await viewerSeq('B'); await p.keyboard.press('Escape'); notes.viewer = { A: vA.out.map(o => `${o.n}:${o.on}`), B: vB.out.map(o => `${o.n}:${o.on}`) };
  const inp = (o, n) => o.out.find(x => x.n === n).on;
  run.reflightViewer = vA.out.map(o => o.n).join() === '0,5,6,7,99,100,105,267,270,275,278,310' && vB.out.map(o => o.n).join() === '0,99,100,105,259,260,261,267,270,275,278,310' &&
    [vA, vB].every(v => v.orig && v.out.every(o => o.hidden && o.re) && inp(v, 267) === '右键' && inp(v, 270) === 'V' && inp(v, 275) === 'V' && inp(v, 278) === 'Home' && inp(v, 105) === 'C') &&
    inp(vA, 6) === 'V' && inp(vB, 260) === 'V' && /第 15 帧 V/.test(vA.out.find(x => x.n === 99).since) && (await S()).rf === null;
  // readings hidden unless asked; labels: continuous / re-flight, upsampled / original
  // (with the readout on, the docked frame shows only 模式 - its approach readings are put away)
  run.readingsHiddenByDefault = Object.entries(TXT).filter(([k]) => !k.startsWith('read/') && !k.includes('readings')).every(([, s]) => !/m\/s|模式|距港|横偏/.test(s)) &&
    Object.entries(TXT).filter(([k]) => k.startsWith('read/')).every(([k, s]) => /模式/.test(s) && (k.includes('docked') ? !/m\/s/.test(s) : /m\/s/.test(s)));
  run.labelsSourceAndTier = Object.entries(TXT).every(([k, s]) => k.includes('1first') || k.includes('2first') ? /复飞 [AB] · 第 (6|260) 帧 .*MAIN308 独立复飞 (1080|720)p 原图/.test(s) && (k.startsWith('first/720') ? /720p 原图/.test(s) : /1080p 原图/.test(s))
      : /实拍 · 第 \d+ 帧 .*MAIN307 r2 连续/.test(s) && (k.startsWith('720/') || k.startsWith('reduced/') || k.startsWith('first/720') ? /720p 原图(?!升)/.test(s) : /720p 原图升采样/.test(s))) && rows.every(r => r.tag.startsWith(`实拍 · 第 ${r.n} 帧`));
  // pause and frame steps
  await p.evaluate(() => { __set({ mode: 'hand', view: 'seat' }); __go(40); __set({ playing: true }); }); await p.keyboard.press(' '); const a0 = (await S()).idx; await p.step(1000); const a1 = (await S()).idx;
  await p.keyboard.press('ArrowRight'); const a2 = (await S()).idx; await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); const a3 = (await S()).idx;
  run.pauseAndFrameSteps = a1 === a0 && a2 === a0 + 1 && a3 === a0 - 1; notes.pause = { a0, a1, a2, a3 };
  // reduced motion: only the cuts are ever shown, each first at its own frame (X shows 57, the stop 79; C shows 105, the berth 310)
  await p.evaluate(() => { __set({ reduced: true, mode: 'replay', view: 'seat' }); __go(0); __set({ playing: true }); }); const cut = new Map();
  for (let k = 0; k < 340 * 2; k++) { const s = await S(); if (!cut.has(s.shown)) cut.set(s.shown, s.idx); if (s.idx >= 310) break; await p.step(40); }
  notes.reduced = [...cut.entries()]; run.reducedShowsEndStatesOnTime = JSON.stringify([...cut.keys()]) === JSON.stringify([0, 26, 56, 57, 79, 105, 127, 310]) && [...cut.entries()].every(([sh, at]) => sh === at);
  await p.evaluate(() => { __set({ reduced: false }); __go(0); }); await p.keyboard.press('l'); const loop = new Set(); for (let k = 0; k < 40; k++) { loop.add((await S()).idx); await p.step(40); } await p.keyboard.press('l');
  run.loop39 = [...loop].sort((a, b) => a - b).join() === '3,4,5,6,7,8,9'; notes.loop = [...loop];
  await p.close();
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'drive-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, notes, pageErrors: errors }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), notes, pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();

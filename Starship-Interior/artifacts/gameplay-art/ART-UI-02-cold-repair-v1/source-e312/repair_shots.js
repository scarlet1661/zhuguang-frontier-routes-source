// ART-UI-02-COLD-REPAIR (Claude): from the repair sample -
//   keyframes/<r>/   the 20 steps (shared fault, 9 of yours, 10 of the engineer's), card at 1080p / 720p, normal motion, settled
//   reduced/<r>/     the same steps reached by keys in reduced-motion mode, 16 ms after each key
//   clip/            both routes played by keys on the 720p card (steps.json) for compose_repair.py
//   repair-check.json  the checks
// Usage: node repair_shots.js <playwright-core dir> <edge exe> <repair-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const crypto = require('crypto'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } : { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const p0 = await open(1080, '', false); const D = await p0.evaluate(() => D); const ids = (await p0.evaluate(() => __data())).ids.filter(x => x !== 'e-00');
  // ---------- every embedded render is the kit's file, byte for byte ----------
  let ok = true;
  for (const r of Object.values(D.routes)) for (const st of r) for (const e of Object.values(st.files)) {
    const u = await p0.evaluate(n => __img(n), e.file); ok = ok && !!u && sha(Buffer.from(u.split(',')[1], 'base64')) === e.sha256; }
  check('rendersEmbeddedByteIdentical', ok); await p0.close();
  const ALL = {}; for (const [a, r] of Object.entries(D.routes)) for (const st of r) ALL[st.id] = Object.assign({ route: a }, st);
  // ---------- keyframes (normal motion, still) ----------
  // MAIN311: the reused renders' pixels, the text layout and the motion stop are checked apart, and the whole-card pixel
  // differences are kept (compose_repair.py writes them) instead of asking for byte-equal screenshots
  const REG = {}, BOX = {}, VIS = {};
  const shot = async (p, rel) => { const s = await S(p); await p.locator('#card').screenshot({ path: path.join(OUT, ...rel.split('/')) }); REG[rel] = { s: s.s, tier: s.tier, imgs: s.imgs };
    VIS[rel] = { s: s.s, card: s.card, settle: s.stages.find(x => x.name === '结算') }; return s; };
  for (const r of [1080, 720]) { mk(path.join(OUT, 'keyframes', String(r))); const p = await open(r, '&reduced=0');
    for (const [i, id] of ids.entries()) { await p.evaluate(s => __set({ s }), id); const s = await shot(p, `keyframes/${r}/${String(i).padStart(2, '0')}-${id}.png`); BOX[r + id] = s.boxes; }
    await p.close(); }
  // ---------- both routes by keys, reduced motion, 16 ms after each key ----------
  const ROUTES = { player: ['2', 'Enter', 'Enter', 'Enter', 'Enter', 'Enter', 'Enter', 'c', 'Enter'], engineer: ['1', ' ', ' ', ' ', 'Enter', 'Enter', ' ', ' ', ' ', 'Enter'] };
  let layout = true, still = true; const visited = {}, layoutBad = [];
  for (const r of [1080, 720]) { mk(path.join(OUT, 'reduced', String(r)));
    for (const [a, keys] of Object.entries(ROUTES)) { const p = await open(r, '&reduced=1&s=p-00'); visited[r + a] = ['p-00'];
      if (a === 'player') { const s0 = await shot(p, `reduced/${r}/00-p-00.png`); if (JSON.stringify(s0.boxes) !== JSON.stringify(BOX[r + 'p-00'])) { layout = false; layoutBad.push(r + 'p-00'); } }
      for (const k of keys) { await p.evaluate(k => __key(k), k); await p.waitForTimeout(16); let s = await S(p); visited[r + a].push(s.s);
        still = still && s.settledIn === 0 && await p.evaluate(() => document.getAnimations().length === 0);
        s = await shot(p, `reduced/${r}/${String(ids.indexOf(s.s)).padStart(2, '0')}-${s.s}.png`);
        if (JSON.stringify(s.boxes) !== JSON.stringify(BOX[r + s.s])) { layout = false; layoutBad.push(r + s.s); } }
      await p.close(); } }
  const want = { player: D.routes.player.map(x => x.id), engineer: ['p-00'].concat(D.routes.engineer.slice(1).map(x => x.id)) };
  check('playerRouteByKeys', [1080, 720].every(r => JSON.stringify(visited[r + 'player']) === JSON.stringify(want.player)), visited);
  check('engineerRouteByKeys', [1080, 720].every(r => JSON.stringify(visited[r + 'engineer']) === JSON.stringify(want.engineer)), visited);
  check('reducedNoMotion', still); check('reducedTextLayoutEqualsKeyframes', layout, layoutBad);
  // ---------- E312-01: no net income before the recorded payment, on every keyframe and reduced end state, both resolutions ----------
  { const NET = { player: D.receipts.player.net, engineer: D.receipts.engineer.net }; const bad = []; const count = {};
    for (const [rel, v] of Object.entries(VIS)) { const st = ALL[v.s], paid = st.record.event === 'paid', key = rel.split('/').slice(0, 2).join('/');
      count[key] = count[key] || { unsettled: 0, settled: 0 }; count[key][paid ? 'settled' : 'unsettled']++;
      const shows = Object.values(NET).some(n => v.card.includes('+' + n + ' CR')) || v.card.includes('净收入');
      const good = paid ? v.settle.done && v.settle.tag === '净收入 +' + NET[st.route] + ' CR' && v.card.includes('+' + NET[st.route] + ' CR') && !v.card.includes('待结算')
                        : !v.settle.done && v.settle.tag === '待结算' && !shows;
      if (!good) bad.push([rel, v.settle]); }
    const counts = ['keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720'].every(k => count[k] && count[k].unsettled === 18 && count[k].settled === 2);
    check('settlementShownOnlyWhenPaid', bad.length === 0 && counts, { bad: bad.slice(0, 6), count }); }
  // ---------- normal motion: a fade on moving to the next step, then it stops; none at all into a failed save ----------
  { const p = await open(1080, '&reduced=0&s=p-05'); await p.evaluate(() => __key('Enter')); const s = await S(p); const n = await p.evaluate(() => document.getAnimations().length);
    await p.waitForTimeout(s.settledIn + 300); const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
    const s2 = await S(p); check('normalMotionStops', n > 0 && left === 0 && JSON.stringify(s2.boxes) === JSON.stringify(BOX['1080' + s2.s]), { n, left, s: s.s });
    await p.evaluate(() => __set({ s: 'p-03', fail: true })); await p.evaluate(() => __key('Enter')); const f = await S(p);
    const m = await p.evaluate(() => document.getAnimations().length);
    check('noMotionIntoFailedSave', f.s === 'p-04' && m === 0 && f.settledIn === 0, { s: f.s, m }); await p.close(); }
  // ---------- interaction and content checks ----------
  for (const r of [1080, 720]) { const p = await open(r, '&reduced=1');
    const at = async s => p.evaluate(s => __set({ s }), s);
    // a failed replacement save: the same pump, the same action, nothing booked; off = straight on
    await at('p-03'); await p.evaluate(() => __key('Enter')); let a = await S(p); await p.evaluate(() => __key('Enter')); let b2 = await S(p);
    await p.evaluate(() => __set({ s: 'p-03', fail: false })); await p.evaluate(() => __key('Enter')); let c = await S(p); await p.evaluate(() => __set({ fail: true }));
    const f3 = ALL['p-03'].record, f4 = ALL['p-04'].record;
    check(`retryInPlace${r}`, a.s === 'p-04' && a.go[1] === '留在冷却泵组' && a.decide.a.length === 1 && a.decide.a[0][1].startsWith('重试') && b2.s === 'p-05' && c.s === 'p-05' &&
      ALL['p-04'].device.station === 'pump' && f4.spare === f3.spare && f4.materialCr === f3.materialCr && f4.step === f3.step, [a.s, a.go, b2.s, c.s]);
    // one decision per step (two only at the fork); the card shows exactly those buttons
    ok = true;
    for (const id of ids) { await at(id); const s = await S(p); const n = await p.locator('#card .act').count(); ok = ok && n === s.decide.a.length && (id === 'p-00' ? n === 2 : n === 1); }
    check(`oneDecisionPerStep${r}`, ok);
    // where and who, from the record
    ok = true; const bad = [];
    for (const id of ids) { await at(id); const s = await S(p), f = ALL[id].record, ST = { engineering: '系统诊断台', equipment: '备件柜', pump: '冷却泵组', crew: '船员管理', bridge: '驾驶座' };
      let good = true;
      if (f.owner === 'player') good = s.who[1] === '你来处理' && s.go[1].endsWith(ST[f.station]);
      else if (f.owner === 'engineer') good = s.who[1] === '轮机员处理' && (f.crewPhase === 'permission' && !f.partsAuthorized ? s.go[1] === '去 船员管理' : !s.go[1].startsWith('去'));
      else if (f.dock) good = f.event === 'arrived' ? s.who[1] === '你来处理' && s.go[1] === '留在驾驶座' : s.who[1] === '搬运车';
      else good = f.seated ? s.go[1] === '留在驾驶座' : s.go[1] === '去 驾驶座';
      if (!good) bad.push([id, s.go, s.who]); ok = ok && good; }
    check(`whereAndWhoFromRecord${r}`, ok, bad);
    // 领件 / 授权 / 实际更换 / 到港结算 are separate: each ticks at its own recorded step, money only at settlement
    const tick = async (id, name) => { await at(id); return (await S(p)).stages.find(x => x.name === name); };
    const pairs = [['p-02', 'p-03', '领件'], ['p-04', 'p-05', '更换'], ['e-04', 'e-05', '授权'], ['e-05', 'e-06', '领件'], ['e-06', 'e-07', '更换'], ['p-08', 'p-09', '结算'], ['e-09', 'e-10', '结算']];
    ok = true; const why = [];
    for (const [x, y, n] of pairs) { const A = await tick(x, n), B = await tick(y, n); if (!(A && B && !A.done && B.done)) { ok = false; why.push([x, y, n]); } }
    await at('p-03'); let card = (await S(p)).card; ok = ok && card.includes('领件 · 不扣款') && card.includes('已记材料 0 CR');
    await at('p-05'); card = (await S(p)).card; ok = ok && card.includes('实际更换 · 记材料 120 CR') && card.includes('已记材料 120 CR') && card.includes('余额 2,308 CR');
    await at('e-05'); card = (await S(p)).card; ok = ok && card.includes('授权 · 不扣款') && card.includes('已记材料 0 CR');
    await at('p-09'); card = (await S(p)).card; ok = ok && card.includes('+710 CR') && card.includes('-120');
    await at('e-10'); card = (await S(p)).card; ok = ok && card.includes('+584 CR') && card.includes('-126');
    check(`spareAuthReplaceSettleSeparate${r}`, ok, why);
    // 待授权 / 已领泵芯 / 已更换 / 复测通过: the one lit chip follows the record
    ok = true; const fb = [];
    for (const id of ids) { await at(id); const s = await S(p), f = ALL[id].record, eng = ALL[id].route === 'engineer' && id !== 'p-00';
      const want4 = !f.broken ? 'retest' : f.step >= 3 ? 'replaced' : f.spare ? 'spare' : eng && f.crewPhase === 'permission' && !f.partsAuthorized ? 'auth' : null;
      const lit = s.four.filter(x => x.cls === 'now').map(x => x.k); const authPast = s.four[0].cls === 'past';
      if (JSON.stringify(lit) !== JSON.stringify(want4 ? [want4] : []) || authPast !== (eng && f.partsAuthorized)) { ok = false; fb.push([id, lit, want4]); } }
    await at('e-04'); const fa = (await S(p)).four[0]; await at('e-05'); const fbb = (await S(p)).four[0]; await at('p-04'); const ff = (await S(p)).four;
    ok = ok && fa.t === '待授权' && fa.cls === 'now' && fbb.t === '已授权' && fbb.cls === 'past' && ff[1].cls === 'now' && ff[2].cls === '';
    check(`fourStatesFromRecord${r}`, ok, fb);
    // the seat shows the fault and the entry only: no device screen, the F3 bench devices with 离座检修 while broken
    ok = true; const sb = [];
    for (const id of ids) { await at(id); const s = await S(p), f = ALL[id].record;
      const good = f.seated ? !s.device && (f.dock ? !s.bench : s.bench && (s.card.includes('离座检修') === f.broken)) : !s.bench;
      if (!good) { ok = false; sb.push(id); } }
    check(`seatShowsFaultAndEntryOnly${r}`, ok, sb);
    // keys that are not this step's do nothing
    await at('e-01'); await p.evaluate(() => __key('Enter')); const k1 = await S(p); await at('p-01'); await p.evaluate(() => __key(' ')); const k2 = await S(p);
    await at('p-05'); await p.evaluate(() => __key('c')); const k3 = await S(p);
    check(`otherKeysIgnored${r}`, k1.s === 'e-01' && k2.s === 'p-01' && k3.s === 'p-05' && k1.log[0].includes('不用这个键'));
    // the map: ◆ where you go, ■ where you are (seat or open terminal), ▲ only while the engineer has the job
    ok = true; const mb = [];
    for (const id of ids) { await at(id); const f = ALL[id].record, st = ALL[id];
      const n = await p.locator('#card .map svg g.mk').count(), tri = await p.locator('#card .map svg path').count();
      const want_ = (st.go ? 1 : 0) + (f.owner === 'engineer' ? 1 : 0) + (f.seated || ['engineering', 'equipment', 'pump', 'crew'].includes(f.panel) ? 1 : 0);
      if (n !== want_ || tri !== (f.owner === 'engineer' ? 1 : 0)) { ok = false; mb.push([id, n, want_, tri]); } }
    check(`mapMarkers${r}`, ok, mb);
    // text: nothing spills out of its box; at 720p no sample text under 12 px
    ok = true; let minpx = 99; const sp = [];
    for (const id of ids) { await at(id);
      const m = await p.evaluate(() => { const c = document.getElementById('card'); let spill = [], min = 99;
        for (const el of c.querySelectorAll('.go b,.who b,.who em,.go small,.decide p,.act,.stages li,.rcpt,.stepno b,.tag,.map .legend,.mid h3,.ribbon .st,.ribbon .src,.bench .r,.bench .e')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 20));
        const rb = c.querySelector('.ribbon'); if (rb && rb.scrollWidth > rb.clientWidth + 1) spill.push('ribbon');
        // the map's viewBox is its size in CSS px, so an SVG font-size attribute is CSS px too
        for (const el of c.querySelectorAll('*')) { if (!el.childNodes.length || ![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
          min = Math.min(min, el.closest('svg') ? parseFloat(el.getAttribute('font-size')) : parseFloat(getComputedStyle(el).fontSize)); }
        return { spill, min }; });
      if (m.spill.length) { ok = false; sp.push([id, m.spill]); } minpx = Math.min(minpx, m.min); }
    check(`textFits${r}`, ok, sp);
    if (r === 720) check('fontFloor720', minpx >= 11.99, { minpx });
    // resolution keeps the step and the history
    await at('p-03'); await p.evaluate(() => __key('Enter')); const before = await S(p); await p.evaluate(t => __set({ tier: t }), r === 1080 ? 720 : 1080); const other = await S(p); await p.evaluate(t => __set({ tier: t }), r);
    check(`tierKeepsStep${r}`, other.s === before.s && JSON.stringify(other.hist) === JSON.stringify(before.hist));
    await p.close(); }
  // ---------- the clip: both routes by keys on the 720p card ----------
  { const dir = mk(path.join(OUT, 'clip')); const steps = []; let i = 0;
    for (const [a, keys] of Object.entries(ROUTES)) { const p = await open(720, '&reduced=1&s=p-00');
      const shot = async (k, s) => { const f = path.join(dir, `s${String(i++).padStart(2, '0')}.png`); await p.locator('#card').screenshot({ path: f }); steps.push({ file: path.basename(f), route: a, key: k, s: s.s, log: s.log[0] || '' }); };
      await shot('', await S(p));
      for (const k of keys) { await p.evaluate(k => __key(k), k); await shot(k === ' ' ? '空格' : k === 'c' ? 'C' : k, await S(p)); }
      await p.close(); }
    fs.writeFileSync(path.join(dir, 'steps.json'), JSON.stringify(steps, null, 1)); check('clipBothRoutes', steps.length === 21); }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'repair-check.json'), JSON.stringify(res, null, 1)); fs.writeFileSync(path.join(OUT, 'regions.json'), JSON.stringify(REG));
  console.log('REPAIR_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

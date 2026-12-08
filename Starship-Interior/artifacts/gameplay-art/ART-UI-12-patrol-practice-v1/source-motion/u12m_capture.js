// ART-UI-12 motion stage (Claude): browser captures of the increment page in capture mode (time advances only by U12M.step, so frames are
// exact). Two short samples at 720p, 30 fps, events on fixed frames; and per tier four key frames. Frames go to <out>/<name>/NNN.png and a
// timeline <out>/capture.json (frame -> event) for u12m_media.py.
// Usage: node u12m_capture.js <playwright-core dir> <edge exe> <motion.html> <out dir>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs'), path = require('path');
const FPS = 30, DT = 1000 / FPS;
const SAMPLES = {
  'a-repair-steps': {preset: 'depart', frames: 150, title: '抢修阶段连续切换', events: [[12, 'next', '受击'], [30, 'practice:balance', '配平推力'], [48, 'patch:dispatch', '派轮机员抢修'],
    [69, 'next', '轮机员到岗'], [90, 'patch:authorize', '领用抢修包'], [108, 'next', '旁路中'], [126, 'next', '临修完成']]},
  'b-pause-result': {preset: 'enroute', frames: 150, title: '暂停 / 恢复 / 结果', events: [[12, 'next', '轮机员到岗'], [24, 'esc', '暂停（Esc）'], [54, 'esc', '继续（Esc）'],
    [66, 'patch:authorize', '领用抢修包'], [69, 'next', '旁路中（快切）'], [90, 'next', '临修完成'], [105, 'next', '接近接应区'], [120, 'next', '进入接应区']]},
};
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true}); const log = {fps: FPS, samples: {}, keys: {}}; const errs = [];
  const open = async tier => { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1}); p.on('pageerror', e => errs.push(String(e)));
    await p.goto('file:///' + html.replace(/\\/g, '/') + '?card=1&capture=1&r=' + tier); await p.evaluate(() => document.fonts.ready); return p; };
  const act = async (p, a) => {
    if (a === 'next') return p.evaluate(() => U12API.next());
    if (a === 'esc') return p.keyboard.press('Escape');
    if (a === 'blocked') return p.evaluate(() => { U12API.opt({blocked: true}); return U12API.next(); });
    const e = await p.evaluate(c => { const x = [...document.querySelectorAll('#card .btn')].find(b => b.dataset.cmd === c && b.dataset.style !== 'off'); if (!x) return null; const r = x.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }, a);
    if (!e) throw new Error('no control for ' + a); await p.mouse.click(e[0], e[1]); return e;
  };
  const shot = async (p, f) => { await p.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; })))); await p.locator('#card').screenshot({path: f}); };
  // ---- short samples (720p) ----
  for (const [name, S] of Object.entries(SAMPLES)) {
    const p = await open(720), dir = path.join(out, name); fs.mkdirSync(dir, {recursive: true}); await p.evaluate(s => U12API.go(s), S.preset);
    const ev = new Map(S.events.map(e => [e[0], e])), rec = [];
    for (let f = 0; f < S.frames; f++) {
      if (ev.has(f)) { const [, a, label] = ev.get(f); const at = await act(p, a); rec.push({frame: f, t: +(f / FPS).toFixed(3), action: a, label, click: at || null}); }
      await shot(p, path.join(dir, String(f).padStart(3, '0') + '.png')); await p.evaluate(dt => U12M.step(dt), DT);
    }
    log.samples[name] = {title: S.title, frames: S.frames, seconds: S.frames / FPS, events: rec, final: (await p.evaluate(() => U12API.get())).fields}; await p.close();
  }
  // ---- key frames, both tiers ----
  for (const tier of [720, 1080]) {
    const p = await open(tier), dir = path.join(out, 'keys'); fs.mkdirSync(dir, {recursive: true}); const k = [];
    await p.evaluate(() => U12API.go('depart')); await act(p, 'next'); await shot(p, path.join(dir, `k1-hit-start-${tier}.png`)); k.push(['k1', '受击 · 提示首帧', (await p.evaluate(() => U12M.state()))]);
    await p.evaluate(() => U12M.step(200)); await shot(p, path.join(dir, `k2-hit-end-${tier}.png`)); k.push(['k2', '受击 · 200 ms 后终态', (await p.evaluate(() => U12M.state()))]);
    await p.evaluate(() => U12API.go('enroute')); await act(p, 'next'); await shot(p, path.join(dir, `k3-arrived-start-${tier}.png`)); k.push(['k3', '轮机员到岗 · 提示首帧', (await p.evaluate(() => U12M.state()))]);
    await p.keyboard.press('Escape'); await shot(p, path.join(dir, `k4-paused-first-${tier}.png`)); k.push(['k4', '暂停 · 首帧即终态', (await p.evaluate(() => U12M.state()))]);
    log.keys[tier] = k.map(([id, label, s]) => ({id, label, stageLeft: s.stage.left, readyLeft: s.ready.left, readySlot: s.ready.slot})); await p.close();
  }
  await b.close(); log.pageErrors = errs; fs.writeFileSync(path.join(out, 'capture.json'), JSON.stringify(log, null, 1));
  console.log('U12M_CAPTURE samples', Object.keys(log.samples).length, 'keys', Object.values(log.keys).flat().length, 'pageErrors', errs.length);
})().catch(e => { console.error(e); process.exit(1); });

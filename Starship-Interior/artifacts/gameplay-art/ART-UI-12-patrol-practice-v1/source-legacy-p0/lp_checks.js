// ART-UI-12 legacy panes (Claude): interaction and layout checks of the candidate in headless Edge (playwright-core, GPU off), card mode.
//  frame     the shared frame reproduces the installed patch HUD (Review390 phase-112 rects) at 1080 and x0.666 at 720
//  states    9 presets + every state reachable by the runtime commands / keys / focus loss: each enabled control passes its installed
//            guard, each disabled one fails it; <= 1 amber; no stacked controls; no overflow; 720 font floors; result wins over pause;
//            pause / result draw no executable thrust or turn control; running draws no exit; no focusable element in the HUD
//  exits     restart / other / back sit on the same rects in pause and result, in all three drills, and where the installed patch has them
//  dblclick  a real double click on every enabled control runs one command and ends where one click ends; the rect under the cursor
//            after the click is empty, the same command family or disabled
//  esc/blur  a held Esc toggles pause once; focus loss pauses and leaves the toggle disabled and inert
//  leave     restart reloads the drill's start fields; other -> light running; zone entries reach every profile the old pane reached
//  narrow    16:10 (1728 SU) and 4:3 (1440 SU): no overlaps, cards lifted 107 SU like the installed patch, exits still shared
//  tier      720 <-> 1080 keeps fields and controls, positions scale by 1/0.666
// Usage: node lp_checks.js <playwright-core dir> <edge exe> <legacy.html> <out json>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs');
const FAM = {'practice:turnaft': 'stance', 'practice:turnside': 'stance', 'practice:balance': 'trim', 'practice:fullthrust': 'trim'};
const fam = c => FAM[c] || c;
const res = {checks: 0, failures: [], counts: {}};
const ok = (cond, what) => { res.checks++; if (!cond) res.failures.push(what); return cond; };
const count = k => { res.counts[k] = (res.counts[k] || 0) + 1; };
const ACT = ['practice:turnaft', 'practice:turnside', 'practice:balance', 'practice:fullthrust'];
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true, args: ['--disable-gpu']});
  const url = (tier, w) => 'file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier + (w ? '&w=' + w : '');
  async function open(tier, w) { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.failures.push('pageerror ' + e)); await p.goto(url(tier, w)); await p.evaluate(() => document.fonts.ready); return p; }
  const hud = p => p.evaluate(() => [...document.querySelectorAll('#card .btn, #card .t, #card .plate')].map(e => { const r = e.getBoundingClientRect(), c = document.getElementById('card').getBoundingClientRect();
    return {cls: e.className.split(' ')[0], cmd: e.dataset.cmd || '', style: e.dataset.style || '', text: e.textContent, x0: r.left - c.left, y0: r.top - c.top, x1: r.right - c.left, y1: r.bottom - c.top,
            fpx: parseFloat(getComputedStyle(e).fontSize), over: e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0, sec: e.style.color === 'var(--sec)'}; }));
  const get = p => p.evaluate(() => LPAPI.get());
  const guardOf = (p, cmd) => p.evaluate(c => LP.GUARD[c](LPAPI.get().fields), cmd);
  async function audit(p, tier, tag) {
    const els = await hud(p), btns = els.filter(e => e.cls === 'btn'), st = await get(p), f = st.fields, run = f.result === 'Pursuing';
    for (const e of btns) { const g = await guardOf(p, e.cmd); ok(e.style === 'off' ? !g : g, `${tag}: ${e.text} (${e.cmd}) drawn ${e.style} but guard ${g}`); }
    ok(btns.filter(e => e.style === 'confirm').length <= 1, `${tag}: more than one amber`);
    for (let i = 0; i < btns.length; i++) for (let j = i + 1; j < btns.length; j++) { const a = btns[i], c = btns[j];
      ok(!(a.x0 < c.x1 - 0.5 && c.x0 < a.x1 - 0.5 && a.y0 < c.y1 - 0.5 && c.y0 < a.y1 - 0.5), `${tag}: ${a.text} overlaps ${c.text}`); }
    for (const e of els) if (e.cls !== 'plate') { ok(!e.over, `${tag}: overflow ${e.text}`); if (tier === 720) ok(e.fpx >= (e.sec ? 12 : 14), `${tag}: ${e.text} ${e.fpx}px below the 720 floor`); }
    const texts = els.filter(e => e.cls === 't').map(e => e.text);
    if (!run) { ok(!texts.includes('演练已暂停'), `${tag}: pause title over a result`); ok(!btns.some(e => e.cmd === 'practice:pause'), `${tag}: pause / resume control on a result`);
                ok(!btns.some(e => ACT.includes(e.cmd)), `${tag}: thrust / turn control on a result`); }
    else if (f.paused) { ok(btns.filter(e => ACT.includes(e.cmd)).every(e => e.style === 'off'), `${tag}: executable thrust / turn control while paused`);
                         ok(btns.filter(e => e.cmd === 'practice:pause').length === 1 && texts.includes('演练已暂停'), `${tag}: pause page incomplete`); }
    else ok(!btns.some(e => ['practice:back'].includes(e.cmd)) && !texts.includes('演练已暂停'), `${tag}: exits or pause title drawn while running`);
    ok(await p.evaluate(() => !document.querySelector('#card [tabindex], #card button, #card input, #card a')), `${tag}: focusable element in the HUD`);
    return els;
  }
  const near = (a, b, t = 0.75) => Math.abs(a - b) <= t;
  for (const tier of [720, 1080]) {
    const p = await open(tier), S = tier === 1080 ? 1 : 0.666, ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    // ---- shared frame against the installed patch HUD (phase-112 rects in SU, bottom-anchored; 720 = x 0.666) ----
    for (const sid of ids) {
      await p.evaluate(s => LPAPI.go(s), sid); const els = await audit(p, tier, `${tier}/${sid}`); count('presets');
      const plate = els.filter(e => e.cls === 'plate')[0]; ok(near(plate.x0, 24 * S) && near(plate.y0, tier - 192 * S) && near(plate.x1, 500 * S), `${tier}/${sid}: status card off the installed rect ${JSON.stringify(plate)}`);
      const pause = els.find(e => e.cmd === 'practice:pause' && e.y0 > 600 * S && e.x0 < 520 * S);
      if (pause) ok(near(pause.x0, 338 * S) && near(pause.x1 - pause.x0, 142 * S), `${tier}/${sid}: pause slot off the installed rect`);
      const tog = els.find(e => ACT.includes(e.cmd)); if (tog) ok(near(tog.x0, 516 * S) && near(tog.x1 - tog.x0, 192 * S), `${tier}/${sid}: toggle off the installed column`);
      const ex = els.filter(e => ['practice:light', 'practice:shield', 'practice:limp', 'practice:back'].includes(e.cmd) && e.text.match(/^(重新演练|其他演练|返回开始界面)$/));
      for (const e of ex) { const want = {'重新演练': 1356, '其他演练': 1510, '返回开始界面': 1664}[e.text], vw = tier === 1080 ? 1920 : 1280;   // right-anchored like the installed card
        ok(near(e.x0, vw - (1920 - want) * S, 1) && near(e.y1, tier - 40 * S, 1), `${tier}/${sid}: exit ${e.text} off the installed rect (${e.x0}, ${e.y1})`); }   // bottom 1040 SU at 1080
    }
    // ---- closure under the runtime commands, keys and focus loss from every preset ----
    const reach = await p.evaluate(() => { const KEY = f => JSON.stringify(f); const seen = new Map(), q = D.groups.flatMap(g => g.states).map(s => Object.assign({drill: D.state[s].drill}, D.state[s].fields));
      const cmds = Object.keys(LP.GUARD).filter(c => !/^practice:(light|full|defend|incoming|shield|limp|damaged|patrol|reserve|escort|patch|back)$/.test(c));
      while (q.length && seen.size < 2000) { const f = q.shift(), k = KEY(f); if (seen.has(k)) continue; seen.set(k, f);
        for (const c of cmds) { const g = JSON.parse(JSON.stringify(f)); if (LP.exec(c, g).ok) q.push(g); }
        for (const key of ['C', 'X']) { const g = JSON.parse(JSON.stringify(f)); LP.key(key, g); q.push(g); }
        { const g = JSON.parse(JSON.stringify(f)); LP.blur(g); q.push(g); } }
      return {n: seen.size, done: !q.length, states: [...seen.values()]}; });
    ok(reach.done, `${tier}: reachability did not converge`); res.counts['reachable' + tier] = reach.n;
    for (const f of reach.states) { await p.evaluate(x => LPAPI.set(x), f); await audit(p, tier, `${tier}/reach:${JSON.stringify(f)}`); }
    // ---- exits share their rects: pause vs result per drill, and across drills ----
    const exitRects = {};
    for (const sid of ids) { await p.evaluate(s => LPAPI.go(s), sid); const st = await get(p); if (st.fields.result === 'Pursuing' && !st.fields.paused) continue;
      for (const e of (await hud(p)).filter(e => e.cls === 'btn' && /^(重新演练|其他演练|返回开始界面)$/.test(e.text))) {
        const k = e.text; if (!exitRects[k]) exitRects[k] = e; else ok(near(exitRects[k].x0, e.x0, 0.5) && near(exitRects[k].y0, e.y0, 0.5), `${tier}/${sid}: ${k} moves (${e.x0},${e.y0}) vs (${exitRects[k].x0},${exitRects[k].y0})`); count('exitRects'); } }
    // ---- double click + landing ----
    for (const sid of ids) {
      await p.evaluate(s => LPAPI.go(s), sid);
      const targets = (await hud(p)).filter(e => e.cls === 'btn' && e.style !== 'off');
      for (const t of targets) {
        const cx = (t.x0 + t.x1) / 2, cy = (t.y0 + t.y1) / 2, box = await p.evaluate(() => document.getElementById('card').getBoundingClientRect().toJSON());
        await p.evaluate(s => LPAPI.go(s), sid); const before = (await get(p)).ops;
        await p.mouse.click(box.x + cx, box.y + cy); const one = await get(p);
        const under = await p.evaluate(([x, y]) => { const e = document.elementFromPoint(x, y); return e && e.dataset.cmd ? {cmd: e.dataset.cmd, style: e.dataset.style, text: e.textContent} : null; }, [box.x + cx, box.y + cy]);
        const landing = one.leave ? 'left the drill' : !under ? 'empty' : fam(under.cmd) === fam(t.cmd) ? 'same family' : under.style === 'off' ? 'disabled' : 'OTHER ' + under.text;
        res.landing = res.landing || {}; res.landing[`${tier}/${sid}/${t.text}`] = landing; count('landing:' + landing.split(' ')[0]);
        ok(!landing.startsWith('OTHER'), `${tier}/${sid}: after ${t.text} the cursor rests on ${landing}`);
        ok(one.ops === before + 1, `${tier}/${sid}: one click on ${t.text} ran ${one.ops - before} commands`);
        await p.evaluate(s => LPAPI.go(s), sid); const before2 = (await get(p)).ops;
        await p.mouse.dblclick(box.x + cx, box.y + cy); const two = await get(p);
        ok(two.ops === before2 + 1, `${tier}/${sid}: double click on ${t.text} ran ${two.ops - before2} commands`);
        ok(JSON.stringify(two.fields) === JSON.stringify(one.fields) && two.leave === one.leave, `${tier}/${sid}: double click on ${t.text} ends elsewhere than one click`);
        count('dblclick');
      }
    }
    // ---- held Esc, focus loss ----
    for (const sid of ['light-running', 'shield-paused', 'limp-running']) {
      await p.evaluate(s => LPAPI.go(s), sid); const f0 = await get(p);
      for (let i = 0; i < 8; i++) await p.keyboard.down('Escape'); await p.keyboard.up('Escape'); const f1 = await get(p);
      ok(f1.ops === f0.ops + 1 && f1.fields.paused === !f0.fields.paused, `${tier}/${sid}: held Esc toggled ${f1.ops - f0.ops} times`); count('heldEsc');
      for (const k of ['Enter', ' ']) { await p.keyboard.press(k); const f2 = await get(p); ok(JSON.stringify(f2.fields) === JSON.stringify(f1.fields) && f2.ops === f1.ops, `${tier}/${sid}: ${k} changed the drill`); count('enterSpace'); }
    }
    for (const sid of ['shield-running', 'limp-running', 'light-running']) {
      await p.evaluate(s => LPAPI.go(s), sid); await p.evaluate(() => LPAPI.blur()); const f1 = await get(p); ok(f1.fields.paused, `${tier}/${sid}: focus loss did not pause`);
      const box = await p.evaluate(() => document.getElementById('card').getBoundingClientRect().toJSON());
      for (const e of (await hud(p)).filter(e => e.cls === 'btn' && ACT.includes(e.cmd))) { ok(e.style === 'off', `${tier}/${sid}: ${e.text} live after focus loss`); await p.mouse.click(box.x + (e.x0 + e.x1) / 2, box.y + (e.y0 + e.y1) / 2); }
      ok((await get(p)).ops === f1.ops, `${tier}/${sid}: a disabled control ran a command`); count('focusLoss');
    }
    // ---- leaving: restart / other / back / zone ----
    const reached = new Set();
    for (const sid of ids) { await p.evaluate(s => LPAPI.go(s), sid); const st0 = await get(p); if (st0.fields.result === 'Pursuing' && !st0.fields.paused) continue;
      const box = await p.evaluate(() => document.getElementById('card').getBoundingClientRect().toJSON());
      const cmds = (await hud(p)).filter(e => e.cls === 'btn' && e.style !== 'off' && e.cmd.startsWith('practice:') && e.cmd !== 'practice:pause' && !ACT.includes(e.cmd)).map(e => [e.cmd, e.text, (e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2]);
      for (const [cmd, label, x, y] of cmds) { await p.evaluate(s => LPAPI.go(s), sid); await p.mouse.click(box.x + x, box.y + y); const st = await get(p); reached.add(cmd);
        const tgt = cmd.slice(9);
        if (['light', 'shield', 'limp'].includes(tgt)) { const want = await p.evaluate(t => Object.assign({drill: t}, D.state[t + '-running'].fields), tgt);
          ok(!st.leave && JSON.stringify(st.fields) === JSON.stringify(want), `${tier}/${sid}: ${label} did not reload ${tgt} at its start fields`); }
        else ok(!!st.leave, `${tier}/${sid}: ${label} did not leave`); count('leaveClicks'); } }
    for (const c of ['light', 'full', 'defend', 'incoming', 'shield', 'limp', 'damaged', 'patrol', 'reserve', 'escort', 'patch', 'back']) ok(reached.has('practice:' + c), `${tier}: practice:${c} not reachable from any pause / result page`);
    await p.close();
  }
  { // ---- tier switch ----
    const p = await open(720); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) {
      await p.evaluate(s => LPAPI.go(s), sid); const a = await hud(p), fa = (await get(p)).fields;
      await p.evaluate(() => LPAPI.setTier(1080)); const c = await hud(p), fc = (await get(p)).fields;
      ok(JSON.stringify(fa) === JSON.stringify(fc), `tier switch changed the fields at ${sid}`);
      const ba = a.filter(e => e.cls === 'btn'), bc = c.filter(e => e.cls === 'btn'); ok(ba.length === bc.length, `tier switch changed the controls at ${sid}`);
      // every element hangs from the bottom edge and from the left (status card, toggle) or the right (cards) edge, as in Slate
      for (let i = 0; i < Math.min(ba.length, bc.length); i++) { const A = ba[i], B = bc[i];
        const xs = Math.abs(B.x0 - A.x0 / 0.666) < 1.5 || Math.abs((1920 - B.x0) - (1280 - A.x0) / 0.666) < 1.5, ys = Math.abs((1080 - B.y0) - (720 - A.y0) / 0.666) < 1.5;
        ok(A.cmd === B.cmd && xs && ys, `tier switch moved ${A.text} at ${sid}`); }
      await p.evaluate(() => LPAPI.setTier(720)); count('tierSwitch');
    }
    await p.close();
  }
  for (const tier of [720, 1080]) for (const w of [1728, 1440]) { // ---- narrow canvases ----
    const p = await open(tier, w); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states)); const ex = {};
    for (const sid of ids) { await p.evaluate(s => LPAPI.go(s), sid); await audit(p, tier, `w${w}@${tier}/${sid}`); const st = await get(p);
      ok(st.lift === 107, `w${w}@${tier}/${sid}: cards not lifted`);
      for (const e of (await hud(p)).filter(e => e.cls === 'btn' && /^(重新演练|其他演练|返回开始界面)$/.test(e.text))) { if (!ex[e.text]) ex[e.text] = e; else ok(near(ex[e.text].x0, e.x0, 0.5) && near(ex[e.text].y0, e.y0, 0.5), `w${w}@${tier}/${sid}: ${e.text} moves`); }
      await p.evaluate(s => { LPAPI.go(s); LPAPI.blur(); }, sid); await audit(p, tier, `w${w}@${tier}/${sid}+blur`); count('narrow'); }
    await p.close();
  }
  await b.close();
  res.passed = res.failures.length === 0; fs.writeFileSync(out, JSON.stringify(res, null, 1));
  console.log('LP_CHECKS', res.checks, 'failures', res.failures.length, JSON.stringify(res.counts), res.failures.slice(0, 8).join(' | '));
})().catch(e => { console.error(e); process.exit(1); });

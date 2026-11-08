// ART-UI-12 remaining variants (Claude): data and input assertions for all 25 presets plus probes (headless Edge, GPU off, card mode).
//  frame     status card / pause slot / action column / exits on the installed MAIN393 rects (1080 and x0.666 at 720, right-anchored card)
//  states    presets + every state reachable by the runtime commands / keys / focus loss + visual probes (each stage text, widest readouts):
//            enabled control passes its installed guard, disabled fails; <= 1 amber; no stacked controls; no overflow; 720 font floors;
//            result wins over pause; pause / result show no executable in-flight action; running shows no exit; no focusable element
//  entries   each variant's pause / result cards reach every entry its old pane had; exits share rects across variants and pause / result
//  input     single click = 1 command; double click = 1 command, same end state, cursor lands on empty / same family / disabled / left;
//            cancelled click (press, move off, release) = 0; long press (0.8 s) = 1; held Esc toggles once; Enter / Space change nothing;
//            focus loss pauses and leaves the action disabled and inert; after switching variant from a card, Esc acts on the new drill
//  motion    no CSS animation or transition on any HUD element (reduced motion end state = normal end state)
//  narrow    16:10 / 4:3: no overlaps, cards lifted 107 SU, exits fixed;  tier  720 <-> 1080 keeps fields and anchored positions
// Usage: node vp_checks.js <playwright-core dir> <edge exe> <variants.html> <out json>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs');
const ACT = ['practice:turnaft', 'practice:turnside', 'practice:balance', 'practice:fullthrust', 'practice:permit', 'practice:evade'];
const FAM = {'practice:turnaft': 'stance', 'practice:turnside': 'stance', 'practice:balance': 'trim', 'practice:fullthrust': 'trim'};
const fam = c => FAM[c] || c;
const LIST = ['light', 'full', 'defend', 'incoming', 'shield', 'limp', 'damaged', 'patrol'];
const OLD = {full: [...LIST, 'back'], damaged: [...LIST, 'back'], patrol: [...LIST, 'back'], defend: [...LIST, 'back'], incoming: [...LIST, 'back'],   // ClientHUD.cpp:841-846
             reserve: ['shield', 'reserve', 'light', 'back'], escort: ['patch', 'limp', 'escort', 'light', 'back']};                                     // ClientHUD.cpp:830-839, 846
const res = {checks: 0, failures: [], counts: {}};
const ok = (cond, what) => { res.checks++; if (!cond) res.failures.push(what); return cond; };
const count = k => { res.counts[k] = (res.counts[k] || 0) + 1; };
const near = (a, b, t = 0.75) => Math.abs(a - b) <= t;
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true, args: ['--disable-gpu']});
  const url = (tier, w) => 'file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier + (w ? '&w=' + w : '');
  async function open(tier, w) { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.failures.push('pageerror ' + e)); await p.goto(url(tier, w)); await p.evaluate(() => document.fonts.ready); return p; }
  const hud = p => p.evaluate(() => { const c = document.getElementById('card').getBoundingClientRect();
    return [...document.querySelectorAll('#card .btn, #card .t, #card .plate')].map(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      return {cls: e.className.split(' ')[0], cmd: e.dataset.cmd || '', style: e.dataset.style || '', text: e.textContent, x0: r.left - c.left, y0: r.top - c.top, x1: r.right - c.left, y1: r.bottom - c.top,
              fpx: parseFloat(cs.fontSize), over: e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0, sec: e.style.color === 'var(--sec)',
              motion: cs.animationName !== 'none' || parseFloat(cs.transitionDuration) > 0}; }); });
  const get = p => p.evaluate(() => VPAPI.get());
  const guardOf = (p, cmd) => p.evaluate(c => VP.GUARD[c](VPAPI.get().fields), cmd);
  const box = p => p.evaluate(() => document.getElementById('card').getBoundingClientRect().toJSON());
  async function audit(p, tier, tag) {
    const els = await hud(p), btns = els.filter(e => e.cls === 'btn'), f = (await get(p)).fields, run = f.result === 'Pursuing';
    for (const e of btns) { const g = await guardOf(p, e.cmd); ok(e.style === 'off' ? !g : g, `${tag}: ${e.text} (${e.cmd}) drawn ${e.style} but guard ${g}`); }
    ok(btns.filter(e => e.style === 'confirm').length <= 1, `${tag}: more than one amber`);
    for (let i = 0; i < btns.length; i++) for (let j = i + 1; j < btns.length; j++) { const a = btns[i], c = btns[j];
      ok(!(a.x0 < c.x1 - 0.5 && c.x0 < a.x1 - 0.5 && a.y0 < c.y1 - 0.5 && c.y0 < a.y1 - 0.5), `${tag}: ${a.text} overlaps ${c.text}`); }
    for (const e of els) { ok(!e.motion, `${tag}: ${e.text} animates`); if (e.cls === 'plate') continue;
      ok(!e.over, `${tag}: overflow ${e.text}`); if (tier === 720) ok(e.fpx >= (e.sec ? 12 : 14), `${tag}: ${e.text} ${e.fpx}px below the 720 floor`); }
    const texts = els.filter(e => e.cls === 't').map(e => e.text);
    if (!run) { ok(!texts.includes('演练已暂停') && !btns.some(e => e.cmd === 'practice:pause'), `${tag}: pause page over a result`); ok(!btns.some(e => ACT.includes(e.cmd)), `${tag}: in-flight action on a result`); }
    else if (f.paused) { ok(btns.filter(e => ACT.includes(e.cmd)).every(e => e.style === 'off'), `${tag}: executable in-flight action while paused`);
                         ok(btns.filter(e => e.cmd === 'practice:pause').length === 1 && texts.includes('演练已暂停'), `${tag}: pause page incomplete`); }
    else ok(!btns.some(e => e.cmd === 'practice:back') && !texts.includes('演练已暂停'), `${tag}: exits drawn while running`);
    ok(await p.evaluate(() => !document.querySelector('#card [tabindex], #card button, #card input, #card a')), `${tag}: focusable element in the HUD`);
    return els;
  }
  const probes = await (async () => { const p = await open(1080); const r = await p.evaluate(() => {   // every stage text and the widest realistic readouts
    const P = [], base = s => Object.assign({drill: D.state[s].drill}, JSON.parse(JSON.stringify(D.state[s].fields)));
    for (const [sep, rate] of [[3.2, -45], [3.2, 125], [2.15, 120]]) for (const d of ['full', 'patrol']) for (const auto of [true, false]) P.push(Object.assign(base(d + '-running'), {sep, rate, auto, zone: 3.17}));
    for (const authorized of [true, false]) for (const ammo of [18, 0]) for (const arc of [true, false]) for (const onAim of [true, false]) P.push(Object.assign(base('defend-running'), {authorized, ammo, arc, onAim, sep: 3.2, rate: 125}));
    for (const held of [0, 0.5]) for (const fired of [false, true]) for (const strafe of [0, 5]) P.push(Object.assign(base('incoming-running'), {held, fired, strafe, sep: 3.2, rate: -45}));
    for (const broadside of [false, true]) for (const fired of [false, true]) P.push(Object.assign(base('reserve-running'), {broadside, fired}));
    P.push(Object.assign(base('reserve-result'), {integrity: 0.39, through: 0.2, plate: 'StarboardDrive'}));
    for (const port of [1, 0.39]) for (const balanced of [false, true]) for (const firstShot of ['Pursuing', 'ShieldStop', 'HullHit']) for (const fired of [false, true])
      P.push(Object.assign(base('escort-running'), {port, balanced, firstShot, fired, speed: 105}));
    return P; }); await p.close(); return r; })();
  res.counts.probes = probes.length;
  for (const tier of [720, 1080]) {
    const p = await open(tier), S = tier === 1080 ? 1 : 0.666, vw = tier === 1080 ? 1920 : 1280, ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) {     // ---- presets on the installed frame ----
      await p.evaluate(s => VPAPI.go(s), sid); const els = await audit(p, tier, `${tier}/${sid}`); count('presets');
      const plate = els.filter(e => e.cls === 'plate')[0]; ok(near(plate.x0, 24 * S) && near(plate.y0, tier - 192 * S) && near(plate.x1, 500 * S), `${tier}/${sid}: status card off the installed rect`);
      const pause = els.find(e => e.cmd === 'practice:pause' && e.x0 < 520 * S); if (pause) ok(near(pause.x0, 338 * S) && near(pause.x1 - pause.x0, 142 * S), `${tier}/${sid}: pause slot moved`);
      const act = els.find(e => ACT.includes(e.cmd)); if (act) ok(near(act.x0, 516 * S) && near(act.x1 - act.x0, 192 * S) && near(act.y1, tier - 24 * S), `${tier}/${sid}: action off the installed column`);
      for (const e of els.filter(e => /^(重新演练|其他演练|返回开始界面)$/.test(e.text) && e.cls === 'btn')) { const want = {'重新演练': 1356, '其他演练': 1510, '返回开始界面': 1664}[e.text];
        ok(near(e.x0, vw - (1920 - want) * S, 1) && near(e.y1, tier - 40 * S, 1), `${tier}/${sid}: exit ${e.text} off the installed rect`); count('exitRects'); }
    }
    for (const f of probes) { await p.evaluate(x => VPAPI.set(x), f); await audit(p, tier, `${tier}/probe:${JSON.stringify(f)}`); count('probe'); }
    const reach = await p.evaluate(() => { const seen = new Map(), q = D.groups.flatMap(g => g.states).map(s => Object.assign({drill: D.state[s].drill}, D.state[s].fields));
      const cmds = Object.keys(VP.GUARD).filter(c => !/^practice:(light|full|defend|incoming|shield|limp|damaged|patrol|reserve|escort|patch|back)$/.test(c));
      while (q.length && seen.size < 4000) { const f = q.shift(), k = JSON.stringify(f); if (seen.has(k)) continue; seen.set(k, f);
        for (const c of cmds) { const g = JSON.parse(JSON.stringify(f)); if (VP.exec(c, g).ok) q.push(g); }
        for (const key of ['C', 'X']) { const g = JSON.parse(JSON.stringify(f)); VP.key(key, g); q.push(g); }
        { const g = JSON.parse(JSON.stringify(f)); VP.blur(g); q.push(g); } }
      return {n: seen.size, done: !q.length, states: [...seen.values()]}; });
    ok(reach.done, `${tier}: reachability did not converge`); res.counts['reachable' + tier] = reach.n;
    for (const f of reach.states) { await p.evaluate(x => VPAPI.set(x), f); await audit(p, tier, `${tier}/reach:${JSON.stringify(f)}`); }
    // ---- exits share rects across all seven variants, pause and result ----
    const ex = {};
    for (const sid of ids) { await p.evaluate(s => VPAPI.go(s), sid); const f = (await get(p)).fields; if (f.result === 'Pursuing' && !f.paused) continue;
      for (const e of (await hud(p)).filter(e => e.cls === 'btn' && /^(重新演练|其他演练|返回开始界面)$/.test(e.text))) { if (!ex[e.text]) ex[e.text] = e;
        else ok(near(ex[e.text].x0, e.x0, 0.5) && near(ex[e.text].y0, e.y0, 0.5), `${tier}/${sid}: ${e.text} moves`); } }
    // ---- input on every enabled control of every preset ----
    for (const sid of ids) {
      await p.evaluate(s => VPAPI.go(s), sid); const targets = (await hud(p)).filter(e => e.cls === 'btn' && e.style !== 'off'); const bx = await box(p);
      for (const t of targets) {
        const cx = bx.x + (t.x0 + t.x1) / 2, cy = bx.y + (t.y0 + t.y1) / 2;
        await p.evaluate(s => VPAPI.go(s), sid); const o0 = (await get(p)).ops; await p.mouse.click(cx, cy); const one = await get(p);
        const under = await p.evaluate(([x, y]) => { const e = document.elementFromPoint(x, y); return e && e.dataset.cmd ? {cmd: e.dataset.cmd, style: e.dataset.style, text: e.textContent} : null; }, [cx, cy]);
        const landing = one.leave ? 'left' : !under ? 'empty' : fam(under.cmd) === fam(t.cmd) ? 'same' : under.style === 'off' ? 'disabled' : one.sid && one.sid.endsWith('-running') && !one.leave ? 'switched' : 'OTHER ' + under.text;
        count('landing:' + landing.split(' ')[0]); ok(!landing.startsWith('OTHER'), `${tier}/${sid}: after ${t.text} the cursor rests on ${landing}`);
        ok(one.ops === o0 + 1, `${tier}/${sid}: click on ${t.text} ran ${one.ops - o0}`);
        ok(await p.evaluate(() => document.activeElement === document.body), `${tier}/${sid}: ${t.text} took focus`);
        await p.evaluate(s => VPAPI.go(s), sid); const o2 = (await get(p)).ops; await p.mouse.dblclick(cx, cy); const two = await get(p);
        ok(two.ops === o2 + 1 && JSON.stringify(two.fields) === JSON.stringify(one.fields) && two.leave === one.leave, `${tier}/${sid}: double click on ${t.text} differs from one click`); count('dblclick');
        await p.evaluate(s => VPAPI.go(s), sid); const o3 = (await get(p)).ops, f3 = JSON.stringify((await get(p)).fields);
        await p.mouse.move(cx, cy); await p.mouse.down(); await p.mouse.move(bx.x + 640 * S, bx.y + 300 * S, {steps: 4}); await p.mouse.up(); const c3 = await get(p);
        ok(c3.ops === o3 && JSON.stringify(c3.fields) === f3 && !c3.leave, `${tier}/${sid}: cancelled press on ${t.text} ran a command`); count('cancel');
        await p.evaluate(s => VPAPI.go(s), sid); const o4 = (await get(p)).ops; await p.mouse.move(cx, cy); await p.mouse.down(); await p.waitForTimeout(800); await p.mouse.up(); const c4 = await get(p);
        ok(c4.ops === o4 + 1 && JSON.stringify(c4.fields) === JSON.stringify(one.fields), `${tier}/${sid}: long press on ${t.text} ran ${c4.ops - o4}`); count('longPress');
      }
    }
    // ---- keys, focus loss, switching keeps the keyboard on the new drill ----
    for (const sid of ['full-running', 'defend-running', 'incoming-aimed', 'reserve-paused', 'escort-shieldstop']) {
      await p.evaluate(s => VPAPI.go(s), sid); const f0 = await get(p);
      for (let i = 0; i < 8; i++) await p.keyboard.down('Escape'); await p.keyboard.up('Escape'); const f1 = await get(p);
      ok(f1.ops === f0.ops + 1 && f1.fields.paused === !f0.fields.paused, `${tier}/${sid}: held Esc toggled ${f1.ops - f0.ops}`); count('heldEsc');
      for (const k of ['Enter', ' ']) { await p.keyboard.press(k); const f2 = await get(p); ok(f2.ops === f1.ops && JSON.stringify(f2.fields) === JSON.stringify(f1.fields), `${tier}/${sid}: ${k} changed the drill`); count('enterSpace'); }
    }
    for (const sid of ['defend-running', 'incoming-aimed', 'reserve-running', 'escort-running']) {
      await p.evaluate(s => VPAPI.go(s), sid); await p.evaluate(() => VPAPI.blur()); const f1 = await get(p); ok(f1.fields.paused, `${tier}/${sid}: focus loss did not pause`);
      const bx = await box(p);
      for (const e of (await hud(p)).filter(e => e.cls === 'btn' && ACT.includes(e.cmd))) { ok(e.style === 'off', `${tier}/${sid}: ${e.text} live after focus loss`); await p.mouse.click(bx.x + (e.x0 + e.x1) / 2, bx.y + (e.y0 + e.y1) / 2); }
      ok((await get(p)).ops === f1.ops, `${tier}/${sid}: a disabled control ran a command`); count('focusLoss');
    }
    const reached = {};
    for (const sid of ids) { await p.evaluate(s => VPAPI.go(s), sid); const f0 = (await get(p)).fields; if (f0.result === 'Pursuing' && !f0.paused) continue;
      const bx = await box(p), cmds = (await hud(p)).filter(e => e.cls === 'btn' && e.style !== 'off' && e.cmd.startsWith('practice:') && e.cmd !== 'practice:pause' && !ACT.includes(e.cmd)).map(e => [e.cmd, e.text, (e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2]);
      for (const [cmd, label, x, y] of cmds) { await p.evaluate(s => VPAPI.go(s), sid); await p.mouse.click(bx.x + x, bx.y + y); const st = await get(p); (reached[f0.drill] = reached[f0.drill] || new Set()).add(cmd.slice(9));
        const tgt = cmd.slice(9);
        if (await p.evaluate(t => !!D.drills[t], tgt)) { const want = await p.evaluate(t => Object.assign({drill: t}, D.state[t + '-running'].fields), tgt);
          ok(!st.leave && JSON.stringify(st.fields) === JSON.stringify(want), `${tier}/${sid}: ${label} did not open ${tgt} at its start fields`);
          await p.keyboard.press('Escape'); const k1 = await get(p); ok(k1.fields.drill === tgt && k1.fields.paused, `${tier}/${sid}: Esc after switching to ${tgt} did not pause it`); count('switchThenEsc'); }
        else ok(!!st.leave, `${tier}/${sid}: ${label} did not leave`); count('entryClicks'); } }
    for (const [d, need] of Object.entries(OLD)) for (const c of need) ok(reached[d] && reached[d].has(c), `${tier}: ${d} lost the old-pane entry practice:${c}`);
    await p.close();
  }
  { const p = await open(720); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));   // ---- tier switch ----
    for (const sid of ids) { await p.evaluate(s => VPAPI.go(s), sid); const a = await hud(p), fa = (await get(p)).fields;
      await p.evaluate(() => VPAPI.setTier(1080)); const c = await hud(p), fc = (await get(p)).fields; ok(JSON.stringify(fa) === JSON.stringify(fc), `tier switch changed fields at ${sid}`);
      const ba = a.filter(e => e.cls === 'btn'), bc = c.filter(e => e.cls === 'btn'); ok(ba.length === bc.length, `tier switch changed the controls at ${sid}`);
      for (let i = 0; i < Math.min(ba.length, bc.length); i++) { const A = ba[i], B = bc[i];
        const xs = Math.abs(B.x0 - A.x0 / 0.666) < 1.5 || Math.abs((1920 - B.x0) - (1280 - A.x0) / 0.666) < 1.5, ys = Math.abs((1080 - B.y0) - (720 - A.y0) / 0.666) < 1.5;
        ok(A.cmd === B.cmd && xs && ys, `tier switch moved ${A.text} at ${sid}`); }
      await p.evaluate(() => VPAPI.setTier(720)); count('tierSwitch'); }
    await p.close(); }
  for (const tier of [720, 1080]) for (const w of [1728, 1440]) {   // ---- narrow canvases ----
    const p = await open(tier, w); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states)); const ex = {};
    for (const sid of ids) { await p.evaluate(s => VPAPI.go(s), sid); await audit(p, tier, `w${w}@${tier}/${sid}`); ok((await get(p)).lift === 107, `w${w}@${tier}/${sid}: cards not lifted`);
      for (const e of (await hud(p)).filter(e => e.cls === 'btn' && /^(重新演练|其他演练|返回开始界面)$/.test(e.text))) { if (!ex[e.text]) ex[e.text] = e; else ok(near(ex[e.text].x0, e.x0, 0.5) && near(ex[e.text].y0, e.y0, 0.5), `w${w}@${tier}/${sid}: ${e.text} moves`); }
      await p.evaluate(s => { VPAPI.go(s); VPAPI.blur(); }, sid); await audit(p, tier, `w${w}@${tier}/${sid}+blur`); count('narrow'); }
    await p.close();
  }
  await b.close();
  res.passed = res.failures.length === 0; fs.writeFileSync(out, JSON.stringify(res, null, 1));
  console.log('VP_CHECKS', res.checks, 'failures', res.failures.length, JSON.stringify(res.counts), res.failures.slice(0, 8).join(' | '));
})().catch(e => { console.error(e); process.exit(1); });

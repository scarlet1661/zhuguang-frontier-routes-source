// ART-UI-12 (Claude): interaction checks of the clickable sample in headless Edge (playwright-core), card mode, both tiers.
//  guards   every drawn enabled control passes its runtime guard, every disabled one fails it, at most one amber, no stacked hit targets,
//           720 font floors (primary >= 14 px, secondary >= 12 px), no overflow - on every preset and on every state reachable by the
//           12 commands + time steps (+ the blocked / miss / no-kit / focus-loss switches) from the start
//  dblclick a real double click on every enabled control of every preset runs the command once and ends where a single click ends;
//           the rect under the cursor right after the click is empty or the same command family
//  esc      a held Esc (1 press + 7 auto-repeats) toggles pause once, both ways
//  blur     focus loss pauses; every action-row control is then disabled and clicking it runs nothing; views stay live
//  result   entered / missed: no action row, no pause control, three run-ending buttons that restart / leave
//  tier     720 <-> 1080 keeps the fields and scales every control by 1.5
//  narrow   on 4:3 (1440 SU) and 16:10 (1728 SU) canvases no two controls overlap (cards lift above the action row)
//  flows    the crew path, the takeover path and the miss, played by clicks and time steps, end in the expected result page
// Usage: node u12_checks.js <playwright-core dir> <edge exe> <session.html> <out json>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs');
const FAM = {'practice:balance': 'trim', 'practice:fullthrust': 'trim', 'practice:pause': 'pause', 'patch:locker': 'locker', 'patch:view': 'view'};
const fam = c => FAM[c] || c;
const res = {checks: 0, failures: [], counts: {}};
const ok = (cond, what) => { res.checks++; if (!cond) res.failures.push(what); return cond; };
const count = k => { res.counts[k] = (res.counts[k] || 0) + 1; };
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true});
  const url = (tier, w) => 'file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier + (w ? '&w=' + w : '');
  async function open(tier, w) { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.failures.push('pageerror ' + e)); await p.goto(url(tier, w)); await p.evaluate(() => document.fonts.ready); return p; }
  const hud = p => p.evaluate(() => [...document.querySelectorAll('#card .btn, #card .chip, #card .t')].map(e => { const r = e.getBoundingClientRect();
    return {cls: e.className.split(' ')[0], cmd: e.dataset.cmd || '', style: e.dataset.style || '', text: e.textContent, x0: r.left, y0: r.top, x1: r.right, y1: r.bottom,
            fpx: parseFloat(getComputedStyle(e).fontSize), over: e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0, sec: e.style.color === 'var(--sec)'}; }));
  const fields = p => p.evaluate(() => U12API.get());
  const guardOf = (p, cmd) => p.evaluate(c => U12.GUARD[c](U12API.get().fields), cmd);
  async function audit(p, tier, tag) {          // guards / amber / stacking / fonts / overflow on the state drawn now
    const els = await hud(p), btns = els.filter(e => e.cls === 'btn');
    for (const e of btns) { const g = await guardOf(p, e.cmd);
      ok(e.style === 'off' ? !g : g, `${tag}: ${e.text} (${e.cmd}) drawn ${e.style} but guard ${g}`); }
    ok(btns.filter(e => e.style === 'confirm').length <= 1, `${tag}: more than one amber`);
    for (let i = 0; i < btns.length; i++) for (let j = i + 1; j < btns.length; j++) { const a = btns[i], c = btns[j];
      ok(!(a.x0 < c.x1 - 0.5 && c.x0 < a.x1 - 0.5 && a.y0 < c.y1 - 0.5 && c.y0 < a.y1 - 0.5), `${tag}: ${a.text} overlaps ${c.text}`); }
    for (const e of els) { ok(!e.over, `${tag}: overflow ${e.text}`);
      if (tier === 720) ok(e.fpx >= (e.sec ? 12 : 14), `${tag}: ${e.text} ${e.fpx}px below the 720 floor`); }
    return els;
  }
  for (const tier of [720, 1080]) {
    const p = await open(tier); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    // ---- guards on presets + reachable states ----
    for (const sid of ids) { await p.evaluate(s => U12API.go(s), sid); await audit(p, tier, `${tier}/${sid}`); count('presets'); }
    // closure under the 12 commands + time steps (+ blocked / miss / no-kit), keyed by what the HUD reads (clock and speed values left out)
    const reach = await p.evaluate(() => { const KEY = f => JSON.stringify([f.firstShot, f.result, f.stage, f.paused, f.balanced, f.operator, f.crewBlocked, f.crewPresent, f.kits > 0, f.console, f.locker, f.port < 1, f.elapsed >= 25.1, f.elapsed >= 46.7]);
      const seen = new Map(), q = [U12.INIT()];
      while (q.length && seen.size < 5000) { const f = q.shift(), k = KEY(f); if (seen.has(k)) continue; seen.set(k, f); const outs = [];
        for (const c of Object.keys(U12.GUARD)) { if (['practice:patch', 'practice:light', 'practice:back'].includes(c)) continue; const g = JSON.parse(JSON.stringify(f)); if (U12.exec(c, g).ok) outs.push(g); }
        for (const o of [{blocked: false, miss: false}, {blocked: true, miss: false}, {blocked: false, miss: true}]) { const g = JSON.parse(JSON.stringify(f)); if (U12.next(g, o) === true) outs.push(g); }
        if (f.stage === 'Permission' && f.kits > 0) outs.push(Object.assign(JSON.parse(JSON.stringify(f)), {kits: 0}));
        for (const g of outs) if (!seen.has(KEY(g))) q.push(g); }
      return {n: seen.size, done: !q.length, states: [...seen.values()]}; });
    ok(reach.done, `${tier}: reachability did not converge`); res.counts['reachable' + tier] = reach.n;
    for (const f of reach.states) { await p.evaluate(x => U12API.set(x), f); await audit(p, tier, `${tier}/reach:${JSON.stringify(f)}`); }
    // ---- double click + landing ----
    for (const sid of ids) {
      await p.evaluate(s => U12API.go(s), sid);
      const targets = (await hud(p)).filter(e => e.cls === 'btn' && e.style !== 'off');
      for (const t of targets) {
        const cx = (t.x0 + t.x1) / 2, cy = (t.y0 + t.y1) / 2;
        await p.evaluate(s => U12API.go(s), sid); const before = (await fields(p)).ops;
        await p.mouse.click(cx, cy); const one = await fields(p);
        const under = await p.evaluate(([x, y]) => { const e = document.elementFromPoint(x, y); return e && e.dataset.cmd ? {cmd: e.dataset.cmd, style: e.dataset.style, text: e.textContent} : null; }, [cx, cy]);
        const landing = !under ? 'empty' : fam(under.cmd) === fam(t.cmd) ? 'same family' : under.style === 'off' ? 'disabled' : 'OTHER ' + under.text;
        res.landing = res.landing || {}; res.landing[`${tier}/${sid}/${t.text}`] = landing; count('landing:' + landing.split(' ')[0]);
        ok(!landing.startsWith('OTHER'), `${tier}/${sid}: after ${t.text} the cursor rests on ${landing}`);
        ok(one.ops === before + 1, `${tier}/${sid}: one click on ${t.text} ran ${one.ops - before} commands`);
        await p.evaluate(s => U12API.go(s), sid); const before2 = (await fields(p)).ops;
        await p.mouse.dblclick(cx, cy); const two = await fields(p);
        ok(two.ops === before2 + 1, `${tier}/${sid}: double click on ${t.text} ran ${two.ops - before2} commands`);
        ok(JSON.stringify(two.fields) === JSON.stringify(one.fields) && two.leave === one.leave, `${tier}/${sid}: double click on ${t.text} ends elsewhere than one click`);
        count('dblclick');
      }
    }
    // ---- held Esc ----
    for (const sid of ['enroute', 'paused']) {
      await p.evaluate(s => U12API.go(s), sid); const f0 = await fields(p);
      for (let i = 0; i < 8; i++) await p.keyboard.down('Escape'); await p.keyboard.up('Escape'); const f1 = await fields(p);
      ok(f1.ops === f0.ops + 1 && f1.fields.paused === !f0.fields.paused, `${tier}/${sid}: held Esc toggled ${f1.ops - f0.ops} times`); count('heldEsc');
    }
    // ---- focus loss ----
    for (const sid of ids) {
      await p.evaluate(s => U12API.go(s), sid); const f0 = (await fields(p)).fields; if (f0.result !== 'Pursuing' || f0.paused) continue;
      await p.evaluate(() => U12API.blur()); const f1 = await fields(p); ok(f1.fields.paused, `${tier}/${sid}: focus loss did not pause`);
      const els = await hud(p), row = els.filter(e => e.cls === 'btn' && ['practice:balance', 'practice:fullthrust', 'patch:dispatch', 'patch:authorize', 'patch:bypass', 'patch:take'].includes(e.cmd));
      for (const e of row) { ok(e.style === 'off', `${tier}/${sid}: ${e.text} still enabled after focus loss`); await p.mouse.click((e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2); }
      ok((await fields(p)).ops === f1.ops, `${tier}/${sid}: a disabled control ran a command`);
      ok(els.some(e => e.cmd === 'patch:view' && e.style !== 'off') && els.some(e => e.cmd === 'patch:locker' && e.style !== 'off'), `${tier}/${sid}: views not live while paused`);
      count('focusLoss');
    }
    // ---- result pages ----
    for (const sid of ['entered', 'missed']) for (const [cmd, want] of [['practice:patch', 'restart'], ['practice:light', 'practice:light'], ['practice:back', 'practice:back']]) {
      await p.evaluate(s => U12API.go(s), sid); const els = await hud(p);
      ok(!els.some(e => ['practice:balance', 'practice:fullthrust', 'patch:dispatch', 'patch:authorize', 'patch:bypass', 'patch:take', 'practice:pause'].includes(e.cmd)), `${tier}/${sid}: run-time control drawn on the result page`);
      const t = els.find(e => e.cmd === cmd); ok(!!t, `${tier}/${sid}: ${cmd} missing`); if (!t) continue;
      await p.mouse.click((t.x0 + t.x1) / 2, (t.y0 + t.y1) / 2); const f = await fields(p);
      ok(want === 'restart' ? !f.leave && JSON.stringify(f.fields) === JSON.stringify(await p.evaluate(() => U12.INIT())) : f.leave === want, `${tier}/${sid}: ${cmd} ended in ${JSON.stringify(f).slice(0, 120)}`); count('resultClicks');
    }
    // ---- pause page buttons sit where the result page has them ----
    await p.evaluate(() => U12API.go('paused')); const pe = (await hud(p)).filter(e => ['practice:patch', 'practice:light', 'practice:back'].includes(e.cmd));
    await p.evaluate(() => U12API.go('entered')); const re = (await hud(p)).filter(e => ['practice:patch', 'practice:light', 'practice:back'].includes(e.cmd));
    for (const e of pe) { const q = re.find(r => r.cmd === e.cmd); ok(q && Math.abs(q.x0 - e.x0) < 0.5 && Math.abs(q.y0 - e.y0) < 0.5, `${tier}: ${e.text} moves between pause and result pages`); }
    // ---- flows ----
    const status = () => p.evaluate(() => document.querySelector('#card .t').textContent);
    const click = async cmd => { const e = (await hud(p)).find(x => x.cmd === cmd && x.style !== 'off'); ok(!!e, `${tier}: flow could not click ${cmd}`); if (e) await p.mouse.click((e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2); };
    const step = () => p.evaluate(() => U12API.next());
    for (const [name, script, want] of [
      ['crew', [step, 'practice:balance', 'patch:dispatch', step, 'patch:authorize', step, step, step, step], 'Patrol'],
      ['takeover', [step, 'practice:balance', 'patch:take', 'patch:view', 'patch:authorize', step, 'patch:bypass', step, step, step], 'Patrol'],
      ['blocked', [step, 'practice:balance', 'patch:dispatch', () => p.evaluate(() => U12API.opt({blocked: true})), step, 'patch:take', 'patch:authorize', step, 'patch:bypass', step, step, step], 'Patrol'],
      ['miss', [() => p.evaluate(() => U12API.opt({miss: true})), step, 'practice:balance', 'patch:dispatch', step, 'patch:authorize', step, step, step, step], 'MissedGate']]) {
      await p.evaluate(() => { U12API.go('depart'); U12API.opt({blocked: false, miss: false}); }); const seq = [await status()];
      for (const s of script) { if (typeof s === 'string') await click(s); else await s(); seq.push(await status()); }
      const f = (await fields(p)).fields; ok(f.result === want, `${tier}: flow ${name} ended in ${f.result}`); res.flows = res.flows || {}; res.flows[`${tier}/${name}`] = seq; count('flows');
    }
    await p.close();
    // ---- tier switch ----
  }
  {
    const p = await open(720); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) {
      await p.evaluate(s => U12API.go(s), sid); const a = await hud(p), fa = (await fields(p)).fields;
      await p.evaluate(() => U12API.setTier(1080)); const c = await hud(p), fc = (await fields(p)).fields;
      ok(JSON.stringify(fa) === JSON.stringify(fc), `tier switch changed the fields at ${sid}`);
      const ba = a.filter(e => e.cls === 'btn'), bc = c.filter(e => e.cls === 'btn'); ok(ba.length === bc.length, `tier switch changed the controls at ${sid}`);
      for (let i = 0; i < Math.min(ba.length, bc.length); i++) ok(ba[i].cmd === bc[i].cmd && Math.abs(bc[i].x0 - 1.5 * ba[i].x0) < 1.5 && Math.abs(bc[i].y0 - 1.5 * ba[i].y0) < 1.5, `tier switch moved ${ba[i].text} at ${sid}`);
      await p.evaluate(() => U12API.setTier(720)); count('tierSwitch');
    }
    await p.close();
  }
  for (const w of [1440, 1728]) {
    const p = await open(1080, w); const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) { await p.evaluate(s => U12API.go(s), sid); await audit(p, 1080, `w${w}/${sid}`);
      await p.evaluate(s => { U12API.go(s); if (U12API.get().fields.stage === 'Permission') U12API.noKit(); }, sid); await audit(p, 1080, `w${w}/${sid}+nokit`);
      await p.evaluate(s => { U12API.go(s); U12API.blur(); }, sid); await audit(p, 1080, `w${w}/${sid}+paused`); count('narrow'); }
    await p.close();
  }
  await b.close();
  res.passed = res.failures.length === 0; fs.writeFileSync(out, JSON.stringify(res, null, 1));
  console.log('U12_CHECKS', res.checks, 'failures', res.failures.length, JSON.stringify(res.counts), res.failures.slice(0, 6).join(' | '));
})().catch(e => { console.error(e); process.exit(1); });

// ART-UI-12 motion stage (Claude): checks of the new motion only (contract: quick switching, double click, long press, pause, rebuild),
// plus the backup's reduced-motion / input-reachability table. Headless Edge, card mode, capture mode (time advances only by U12M.step).
//  cues      every event of four flows starts exactly the expected cues (and nothing on load, restart, tier switch, overlay, view toggle,
//            pause, resume, result)
//  quick     a second event of the same cue inside its duration continues from the current value; one decoration per cue
//  dblclick  a double click during a running cue runs one command
//  hold      a press held across a drill rebuild runs nothing on release
//  pause     pause ends every cue at once, resume replays nothing, a held Esc toggles once
//  geometry  no control moves or resizes while a cue runs; nothing on the card has a transform; decorations never take pointer events
//  reduced   with reduced motion no decoration is ever drawn and no cue is logged
//  endstate  writes the end state of every P0 preset (and of three states reached by events after their cues end) for a pixel compare
//            with the P0 player images (u12m_media.py compare)
//  access    Tab never focuses a drill control, Enter / Space run nothing, Esc toggles pause - at rest and mid-cue
// Usage: node u12m_checks.js <playwright-core dir> <edge exe> <motion.html> <out dir>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs'), path = require('path');
const res = {checks: 0, failures: [], counts: {}, cueTable: {}, access: {}};
const ok = (c, what) => { res.checks++; if (!c) res.failures.push(what); return c; };
const count = k => { res.counts[k] = (res.counts[k] || 0) + 1; };
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true});
  const open = async (tier, extra) => { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.failures.push('pageerror ' + e)); await p.goto('file:///' + html.replace(/\\/g, '/') + '?card=1&capture=1&r=' + tier + (extra || ''));
    await p.evaluate(() => document.fonts.ready); return p; };
  const st = p => p.evaluate(() => ({m: U12M.state(), deco: document.querySelectorAll('#card .mdeco').length, f: U12API.get()}));
  const btns = p => p.evaluate(() => [...document.querySelectorAll('#card .btn')].map(e => { const r = e.getBoundingClientRect(); return {cmd: e.dataset.cmd, style: e.dataset.style, text: e.textContent, x0: r.left, y0: r.top, x1: r.right, y1: r.bottom}; }));
  const press = async (p, cmd) => { const e = (await btns(p)).find(x => x.cmd === cmd && x.style !== 'off'); ok(!!e, 'no enabled control for ' + cmd); if (e) await p.mouse.click((e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2); };
  const ACT = {next: p => p.evaluate(() => U12API.next()), blocked: p => p.evaluate(() => { U12API.opt({blocked: true}); return U12API.next(); }),
               nokit: p => p.evaluate(() => U12API.noKit()), esc: p => p.keyboard.press('Escape'), tier: p => p.evaluate(() => U12API.setTier(U12API.get() && document.getElementById('card').offsetWidth === 1920 ? 720 : 1080)),
               overlay: p => p.evaluate(() => document.getElementById('bOv').click())};
  for (const tier of [720, 1080]) {
    // ---- cues: [action, expected new cue starts] ----
    const FLOWS = {
      crew: ['depart', [['next', 'stage+ready:trim'], ['practice:balance', 'ready:step'], ['patch:dispatch', 'stage'], ['next', 'stage+ready:step'], ['patch:authorize', 'stage'],
                        ['next', 'stage'], ['next', 'stage'], ['next', ''], ['next', ''], ['practice:patch', '']]],
      takeover: ['depart', [['next', 'stage+ready:trim'], ['practice:balance', 'ready:step'], ['patch:take', 'stage+ready:step'], ['patch:view', ''], ['patch:authorize', 'stage'],
                            ['next', 'stage+ready:step'], ['patch:bypass', 'stage'], ['next', 'stage'], ['next', ''], ['next', '']]],
      blocked: ['depart', [['next', 'stage+ready:trim'], ['practice:balance', 'ready:step'], ['patch:dispatch', 'stage'], ['blocked', 'stage+ready:take'], ['patch:take', 'stage+ready:step']]],
      untrim: ['balanced', [['practice:fullthrust', ''], ['practice:balance', 'ready:step']]],
      nokit: ['arrived', [['nokit', 'stage+ready:exit'], ['practice:patch', '']]],
      quiet: ['limited', [['patch:view', ''], ['patch:view', ''], ['patch:locker', ''], ['patch:locker', ''], ['esc', ''], ['esc', ''], ['overlay', ''], ['overlay', '']]],
    };
    const p = await open(tier);
    for (const [name, [preset, steps]] of Object.entries(FLOWS)) {
      await p.evaluate(s => { U12API.opt({blocked: false, miss: false}); U12API.go(s); }, preset); let s0 = await st(p); const seq = [];
      ok(s0.m.stage.left === 0 && s0.m.ready.left === 0 && s0.deco === 0, `${tier}/${name}: cue after load`);
      for (const [a, want] of steps) {
        if (ACT[a]) await ACT[a](p); else await press(p, a);
        const s1 = await st(p), fresh = s1.m.starts.slice(s0.m.starts.length);
        const got = fresh.map(x => x.cue === 'ready' ? 'ready:' + s1.m.ready.slot : x.cue).sort().join('+').replace('ready:' + s1.m.ready.slot + '+stage', 'stage+ready:' + s1.m.ready.slot);
        seq.push(a + ' -> ' + (got || '-')); ok(got === want, `${tier}/${name}: ${a} started [${got}] want [${want}]`);
        ok(s1.deco === (s1.m.stage.left > 0 ? 1 : 0) + (s1.m.ready.left > 0 ? 1 : 0), `${tier}/${name}: decoration count after ${a}`);
        await p.evaluate(() => U12M.step(400)); const s2 = await st(p); ok(s2.deco === 0 && s2.m.stage.left === 0 && s2.m.ready.left === 0, `${tier}/${name}: cue did not end after ${a}`);
        s0 = s2; count('cueSteps');
      }
      res.cueTable[`${tier}/${name}`] = seq;
    }
    // ---- rebuild mid-cue: tier switch and overlay end the cue at once ----
    for (const a of ['tier', 'overlay']) {
      await p.evaluate(() => { U12API.setTier(+new URLSearchParams(location.search).get('r')); U12API.go('depart'); }); await ACT.next(p);
      const s1 = await st(p); ok(s1.deco === 2, `${tier}: no cue before ${a}`); await ACT[a](p); const s2 = await st(p);
      ok(s2.deco === 0 && s2.m.stage.left === 0 && s2.m.ready.left === 0 && s2.m.starts.length === s1.m.starts.length, `${tier}: ${a} mid-cue did not end it`); count('rebuild');
      if (a === 'overlay') await ACT.overlay(p);
    }
    await p.evaluate(t => U12API.setTier(t), tier);
    // ---- quick switching: second event inside the duration continues from the current value ----
    for (const [preset, a1, a2, cue] of [['balanced', 'patch:dispatch', 'blocked', 'stage'], ['hit', 'practice:balance', 'patch:take', 'ready']]) {
      await p.evaluate(s => { U12API.opt({blocked: false}); U12API.go(s); }, preset);
      if (ACT[a1]) await ACT[a1](p); else await press(p, a1); await p.evaluate(() => U12M.step(60)); const mid = (await st(p)).m[cue].p;
      if (ACT[a2]) await ACT[a2](p); else await press(p, a2); const s2 = await st(p), last = [...s2.m.starts].reverse().find(x => x.cue === cue);
      ok(last.cue === cue && Math.abs(last.from - mid) < 0.01 && mid > 0.2, `${tier}: quick ${a1}->${a2} restarted ${cue} from ${last.from} (was ${mid})`);
      ok(s2.deco <= 2 && (await p.evaluate(c => document.querySelectorAll(c === 'stage' ? '#card .mband' : '#card .mlift').length, cue)) === 1, `${tier}: quick switch duplicated the ${cue} decoration`); count('quick');
    }
    // ---- double click during a cue; a press held across a rebuild ----
    await p.evaluate(() => U12API.go('depart')); await ACT.next(p);
    { const t = (await btns(p)).find(e => e.cmd === 'practice:balance'), o0 = (await st(p)).f.ops; await p.mouse.dblclick((t.x0 + t.x1) / 2, (t.y0 + t.y1) / 2); const s1 = await st(p);
      ok(s1.f.ops === o0 + 1 && s1.f.fields.balanced, `${tier}: double click mid-cue ran ${s1.f.ops - o0} commands`); count('dblclick'); }
    await p.evaluate(() => U12API.go('enroute'));
    { const t = (await btns(p)).find(e => e.cmd === 'patch:take'), o0 = (await st(p)).f.ops; await p.mouse.move((t.x0 + t.x1) / 2, (t.y0 + t.y1) / 2); await p.mouse.down();
      await ACT.next(p); await p.mouse.up(); const s1 = await st(p);
      ok(s1.f.ops === o0 && s1.f.fields.stage === 'Permission' && !s1.f.fields.operator, `${tier}: a press held across a rebuild ran ${s1.f.ops - o0} commands`); count('hold'); }
    // ---- pause / resume / held Esc ----
    await p.evaluate(() => U12API.go('depart')); await ACT.next(p);
    { const s1 = await st(p); await p.keyboard.press('Escape'); const s2 = await st(p);
      ok(s2.f.fields.paused && s2.deco === 0 && s2.m.stage.left === 0 && s2.m.ready.left === 0, `${tier}: pause did not end the cues`);
      await p.keyboard.press('Escape'); const s3 = await st(p);
      ok(!s3.f.fields.paused && s3.deco === 0 && s3.m.starts.length === s1.m.starts.length, `${tier}: resume replayed a cue`);
      for (let i = 0; i < 8; i++) await p.keyboard.down('Escape'); await p.keyboard.up('Escape'); const s4 = await st(p);
      ok(s4.f.ops === s3.f.ops + 1 && s4.f.fields.paused, `${tier}: held Esc toggled ${s4.f.ops - s3.f.ops} times`); count('pause'); }
    // ---- geometry: controls never move during a cue; no transforms; decorations are click-through ----
    for (const [preset, a] of [['depart', 'next'], ['enroute', 'next'], ['balanced', 'patch:dispatch']]) {
      await p.evaluate(s => U12API.go(s), preset); if (ACT[a]) await ACT[a](p); else await press(p, a);
      const g0 = await btns(p); await p.evaluate(() => U12M.step(80)); const g1 = await btns(p); await p.evaluate(() => U12M.step(400)); const g2 = await btns(p);
      ok(JSON.stringify(g0) === JSON.stringify(g1) && JSON.stringify(g1) === JSON.stringify(g2), `${tier}/${preset}: a control moved during the cue`);
      ok(await p.evaluate(() => [...document.querySelectorAll('#card *')].every(e => getComputedStyle(e).transform === 'none')), `${tier}/${preset}: transform on the card`);
      count('geometry');
    }
    await p.evaluate(() => U12API.go('depart')); await ACT.next(p);
    ok(await p.evaluate(() => [...document.querySelectorAll('#card .mdeco')].every(e => getComputedStyle(e).pointerEvents === 'none')), `${tier}: decoration takes pointer events`);
    { const r = (await btns(p)).find(e => e.cmd === 'practice:balance'), o0 = (await st(p)).f.ops; await p.mouse.click(r.x0 + 3, r.y0 + 3); // under the lift overlay
      ok((await st(p)).f.ops === o0 + 1, `${tier}: a click under the lift overlay did not reach the button`); count('clickThrough'); }
    // ---- access (backup): Tab / Enter / Space / Esc at rest and mid-cue ----
    for (const [phase, prep] of [['rest', p => p.evaluate(() => U12API.go('arrived'))], ['mid-cue', async p => { await p.evaluate(() => U12API.go('enroute')); await ACT.next(p); }]]) {
      await prep(p); const s0 = await st(p); const focus = [];
      for (let i = 0; i < 6; i++) { await p.keyboard.press('Tab'); focus.push(await p.evaluate(() => { const a = document.activeElement; return a ? (a.className || a.tagName) : 'none'; })); }
      ok(!focus.some(f => /\bbtn\b/.test(f)), `${tier}/${phase}: Tab reached a drill control (${focus})`);
      await p.keyboard.press('Enter'); await p.keyboard.press(' '); const s1 = await st(p);
      ok(s1.f.ops === s0.f.ops && JSON.stringify(s1.f.fields) === JSON.stringify(s0.f.fields), `${tier}/${phase}: Enter/Space changed the drill`);
      await p.keyboard.press('Escape'); const s2 = await st(p); ok(s2.f.ops === s0.f.ops + 1 && s2.f.fields.paused === !s0.f.fields.paused, `${tier}/${phase}: Esc`);
      await p.keyboard.press('Escape');
      res.access[`${tier}/${phase}`] = {tabTargets: [...new Set(focus)], enterSpace: 'no command', esc: 'pause toggled once'}; count('access');
    }
    await p.close();
    // ---- reduced motion ----
    const q = await open(tier, '&reduced=1');
    for (const [preset, steps] of [['depart', ['next', 'practice:balance', 'patch:dispatch', 'next', 'patch:authorize', 'next', 'next']], ['enroute', ['blocked', 'patch:take']]]) {
      await q.evaluate(s => { U12API.opt({blocked: false}); U12API.go(s); }, preset);
      for (const a of steps) { if (ACT[a]) await ACT[a](q); else await press(q, a); const s = await st(q); ok(s.deco === 0 && s.m.starts.length === 0, `${tier}/reduced: decoration after ${a}`); count('reduced'); }
    }
    await q.close();
    // ---- end states for the pixel compare ----
    const r = await open(tier); fs.mkdirSync(path.join(out, String(tier)), {recursive: true});
    const ids = await r.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) { await r.evaluate(s => U12API.go(s), sid); await r.locator('#card').screenshot({path: path.join(out, String(tier), `preset-${sid}.png`)}); count('endPreset'); }
    for (const [sid, preset, acts] of [['hit', 'depart', ['next']], ['arrived', 'enroute', ['next']], ['limited', 'depart', ['next', 'practice:balance', 'patch:dispatch', 'next', 'patch:authorize', 'next', 'next', 'next']]]) {
      await r.evaluate(s => U12API.go(s), preset); for (const a of acts) { if (ACT[a]) await ACT[a](r); else await press(r, a); }
      await r.evaluate(() => U12M.step(400)); await r.locator('#card').screenshot({path: path.join(out, String(tier), `event-${sid}.png`)}); count('endEvent');
    }
    await r.close();
  }
  await b.close(); res.passed = !res.failures.length;
  fs.writeFileSync(path.join(out, 'motion-checks.json'), JSON.stringify(res, null, 1));
  console.log('U12M_CHECKS', res.checks, 'failures', res.failures.length, JSON.stringify(res.counts), res.failures.slice(0, 6).join(' | '));
})().catch(e => { console.error(e); process.exit(1); });

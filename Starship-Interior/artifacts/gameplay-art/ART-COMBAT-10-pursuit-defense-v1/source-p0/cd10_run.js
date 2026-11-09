// ART-COMBAT-10 (Claude, MAIN405): headless Edge (playwright-core, --disable-gpu) over work/defense.html.
//  1) 3 illustration keyframes x 720 / 1080 (T1 等待射界, T5 敌艇规避, T8 继续脱离): the moments without a MAIN405 original
//  2) per-state rules: originals shown pixel-identical with hotspots only; illustrations draw only row 4 and one action
//  3) fixture rules and flow / guard / event scenarios -> data/checks.json (exit 1 on any failure)
// Usage: node cd10_run.js <config.json>  config = {playwright, edge, html, work}
const fs = require('fs'), path = require('path');
const C = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')); const {chromium} = require(C.playwright);
const FIX = JSON.parse(fs.readFileSync(path.join(C.work, 'data', 'snapshot-fixtures.json'), 'utf8'));
const LAY = JSON.parse(fs.readFileSync(path.join(C.work, 'data', 'layout.json'), 'utf8'));
const HTML = fs.readFileSync(C.html, 'utf8');
const url = q => 'file:///' + C.html.replace(/\\/g, '/') + '?' + q;
const R = {checks: [], fail: 0, errors: []};
function check(name, ok, detail) { R.checks.push({name, ok: !!ok, detail: ok ? undefined : detail}); if (!ok) R.fail++; }
const ST = {waiting: '等待射界', aiming: '瞄准中', firing: '点射中', evading: '敌艇规避', empty: '弹药耗尽', ready: '炮塔待命'};
const status = g => (g.authorized ? (!g.arc ? ST.waiting : !g.onAim ? ST.aiming : ST.firing) : g.breakRemaining > 0 ? ST.evading : g.ammo === 0 ? ST.empty : ST.ready) + '　' + g.ammo + ' / 18';
const near = (a, b, t) => Math.abs(a - b) <= t, byId = id => FIX.states.find(s => s.id === id);
const VICTORY = /胜|击退|击毁|击沉|安全|已脱离|摆脱|消灭/, REAL = ['T3', 'R0', 'T9'];
(async () => {
  // file:// originals would taint the comparison canvas; this flag lets the local page read its own local images
  const b = await chromium.launch({executablePath: C.edge, headless: true, args: ['--disable-gpu', '--allow-file-access-from-files']});
  const page = async (tier, q) => { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => R.errors.push(String(e))); p.on('requestfailed', r => R.errors.push('requestfailed ' + r.url()));
    await p.goto(url(q)); await p.evaluate(() => document.fonts.ready); return p; };
  const settle = p => p.evaluate(async () => { const im = document.querySelector('#card img.base'); if (im) { try { await im.decode(); } catch (e) { return false; } } return true; });
  // ---------------------------------------------------------------- keyframes (unannotated card only)
  const shots = [], GEO = {};
  for (const tier of [720, 1080]) {
    const p = await page(tier, 'card=1&r=' + tier);
    for (const [sid] of FIX.images) {
      await p.evaluate(([s, t]) => CP.go(s, t, 'worktree'), [sid, tier]); await settle(p);
      const g = await p.evaluate(() => CP.geometry()); check(`keyframe ${tier}/${sid}: an illustration (no original exists for this moment)`, g.info.drawn === 'illustration' && g.baseLoaded === null, g.info);
      const f = path.join(C.work, 'shots', String(tier), `illustration-${sid}.png`); fs.mkdirSync(path.dirname(f), {recursive: true});
      await p.locator('#card').screenshot({path: f}); shots.push({path: path.relative(C.work, f).replace(/\\/g, '/'), state: sid, title: byId(sid).title, tier, illustration: true, status: g.info.status, button: g.info.button});
    }
    await p.close();
  }
  // ---------------------------------------------------------------- per state
  for (const tier of [720, 1080]) {
    const p = await page(tier, 'card=1&r=' + tier);
    for (const st of FIX.states) {
      await p.evaluate(([s, t]) => CP.go(s, t, 'worktree'), [st.id, tier]); await settle(p);
      const g = await p.evaluate(() => CP.geometry()); GEO[`${tier}/${st.id}`] = g; const E = g.elements, S = g.S, I = g.info, one = id => E.find(e => e.id === id), tag = `${tier}/${st.id}: `;
      check(tag + 'no text overflows', !E.some(e => e.overflow), E.filter(e => e.overflow).map(e => e.id));
      check(tag + 'no victory / safety wording drawn', !E.some(e => e.text && VICTORY.test(e.text)), E.filter(e => e.text && VICTORY.test(e.text)).map(e => e.text));
      if (REAL.includes(st.id)) {
        const hs = E.filter(e => e.hotspot);
        check(tag + 'shown as its MAIN405 original with nothing painted', I.drawn === 'original' && g.baseLoaded === true && I.painted.length === 0 && /Defense405\/terminal\/shipping\//.test(I.base), {drawn: I.drawn, painted: I.painted, base: I.base});
        const want = st.id === 'T3' ? [['defense-button', 'encounter:cease', '停止点射']] : st.id === 'R0' ? [['retry-button', 'travel', '重试保存 C']] : [['route-button', 'travel', '导航接管 C']];
        check(tag + 'clickable hotspots only where the original shows the control', hs.length === want.length && want.every(([id, cmd, cap]) => { const h = hs.find(x => x.id === id); return h && h.cmd === cmd && h.caption === cap && h.bg === 'rgba(0, 0, 0, 0)' && h.text === ''; }), hs);
        if (st.id === 'T3') check(tag + 'the rule gives what the original shows: 点射中　17 / 18 and 停止点射', I.status === '点射中　17 / 18' && I.button && I.button.caption === '停止点射' && I.button.enabled, I);
        continue;
      }
      check(tag + 'illustration on the neutral plate', I.drawn === 'illustration' && g.baseLoaded === null && I.base === null, I);
      const line = one('status-line'), btn = one('defense-button'), row = one('row4');
      check(tag + 'status line reads the state fields', line && line.text === status(st.gun) && I.status === line.text, {got: line && line.text, want: status(st.gun)});
      const want = {caption: st.gun.authorized ? '停止点射' : '自卫点射', cmd: st.gun.authorized ? 'encounter:cease' : 'encounter:defend', enabled: st.gun.ammo > 0};
      check(tag + 'button caption / command / enabled (installed rule)', btn && !btn.hotspot && btn.text === want.caption && btn.cmd === want.cmd && btn.disabled === !want.enabled, {btn, want});
      check(tag + 'button colours follow BenchButton (primary amber, or the disabled brush and ink)', btn && (want.enabled ? btn.bg === 'rgb(255, 181, 71)' && btn.color === 'rgb(35, 23, 5)' : btn.bg === 'rgb(19, 28, 31)' && btn.color === 'rgb(86, 104, 108)'), btn && [btn.bg, btn.color]);
      check(tag + 'row 4 strip at the installed place (32..358 x 236..274) in the box fill', row && near(row.x0, 32 * S, 1) && near(row.x1, 358 * S, 1) && near(row.y0, 236 * S, 1) && near(row.y1, 274 * S, 1) && row.bg === 'rgb(30, 41, 47)', row);
      check(tag + 'one action at (32, 282), same size as the measured original control when it reads 停止点射', btn && near(btn.x0, 32 * S, 1) && near(btn.y0, 282 * S, 1) &&
            (btn.text !== '停止点射' || (near(btn.x1, 160 * S, 2.5) && near(btn.y1, 329 * S, 2.5))), btn);
      if (st.observed) check(tag + 'rows 1-3 left empty (no measured values)', !one('box') && !one('row1'), E.map(e => e.id));
      else check(tag + 'unobserved: the whole box with row 1 「目标位置不明」 only', one('box') && one('row1') && one('row1').text === '目标位置不明', E.map(e => [e.id, e.text]));
    }
    // originals are shown untouched: every pixel of the card equals the original
    for (const sid of REAL) {
      await p.evaluate(([s, t]) => CP.go(s, t, 'worktree'), [sid, tier]); await settle(p);
      const shot = await p.locator('#card').screenshot();
      const res = await p.evaluate(async ([b64, tier]) => {
        const W = tier === 1080 ? 1920 : 1280, H = tier, load = src => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = src; });
        const a = await load('data:image/png;base64,' + b64), base = document.querySelector('#card img.base');
        const ca = document.createElement('canvas'); ca.width = W; ca.height = H; const xa = ca.getContext('2d'); xa.drawImage(a, 0, 0); const A = xa.getImageData(0, 0, W, H).data;
        const cb = document.createElement('canvas'); cb.width = W; cb.height = H; const xb = cb.getContext('2d'); xb.drawImage(base, 0, 0, W, H); const B = xb.getImageData(0, 0, W, H).data;
        let max = 0, n = 0; for (let i = 0; i < A.length; i += 4) { const d = Math.max(Math.abs(A[i] - B[i]), Math.abs(A[i + 1] - B[i + 1]), Math.abs(A[i + 2] - B[i + 2])); if (d > max) max = d; if (d) n++; }
        return {max, n}; }, [shot.toString('base64'), tier]);
      check(`${tier}/${sid}: the original is shown pixel for pixel (hotspots paint nothing)`, res.max === 0, res);
    }
    await p.close();
  }
  // ---------------------------------------------------------------- fixture rules (no page needed)
  const moves = FIX.states.flatMap(s => Object.entries(s.on).filter(([, t]) => byId(t)).map(([k, t]) => ({from: s, via: k, to: byId(t)})));
  const ends = moves.filter(m => m.to.outcome !== 'none');
  check('only T3, R0 and T9 stand on originals', FIX.states.filter(s => s.measured).map(s => s.id).join(',') === 'T3,T9,R0', FIX.states.filter(s => s.measured).map(s => s.id));
  check('native order: the first shot and the evasion come in the same step, then two more shots, then 敌艇规避 after the burst',
        byId('T3').gun.fired === 1 && byId('T3').gun.breaks === 1 && byId('T4').gun.fired === 2 && byId('T5').gun.fired === 3 && !byId('T5').gun.authorized && byId('T5').gun.breakRemaining > 0, 'order');
  check('main path has zero hits like the native run; the hit exists only as an illustration branch', ['T0', 'T1', 'T2', 'T3', 'T4', 'T5', 'T8', 'T9'].every(i => byId(i).gun.hits === 0) && byId('H1').branch && byId('H1').gun.hits === 1, 'hits');
  check('hits / breaks increments never change the outcome', moves.filter(m => m.to.gun.hits > m.from.gun.hits || m.to.gun.breaks > m.from.gun.breaks).every(m => m.to.outcome === m.from.outcome), moves.map(m => m.from.id + '>' + m.to.id));
  check('the pursuit ends only by an outcome change on an unchanged gun record (no shot, hit or evasion ends it)',
        ends.length > 0 && ends.every(m => m.from.outcome === 'none' && m.via === 'next' && ['fired', 'hits', 'breaks', 'ammo'].every(k => m.to.gun[k] === m.from.gun[k])), ends.map(m => m.from.id + '>' + m.to.id));
  check('evasion (breakRemaining > 0) is never an ended state', FIX.states.filter(s => s.gun.breakRemaining > 0).every(s => s.outcome === 'none'), 'found');
  check('a repeated order while armed never extends the burst (fixtures)', FIX.states.filter(s => s.gun.authorized && s.on.defend).every(s => s.on.defend === s.id), FIX.states.filter(s => s.gun.authorized).map(s => [s.id, s.on.defend]));
  check('an order allows at most 3 shots and the starting load is 18', FIX.states.every(s => s.gun.ammo + s.gun.fired === 18 && s.gun.burstEnd <= 18 && (!s.gun.authorized || s.gun.burstEnd - s.gun.fired <= 3)), FIX.states.map(s => [s.id, s.gun.ammo, s.gun.fired, s.gun.burstEnd]));
  // ---------------------------------------------------------------- flows (fresh page each)
  // flows run on the card only, so every control of the 1920 x 1080 card is inside the viewport
  const flow = async (state, steps, rule) => { const p = await page(1080, 'card=1&r=1080'); await p.evaluate(([s, r]) => CP.go(s, 1080, r || 'worktree'), [state, rule]);
    const seen = [];
    for (const s of steps) {
      if (s === 'next') await p.evaluate(() => CP.next()); else if (s === 'hit') await p.evaluate(() => CP.branch('hit')); else if (s === 'refuse') await p.evaluate(() => CP.armRefusal());
      else if (s === 'load') await p.evaluate(() => CP.load()); else if (s === 'C') await p.keyboard.press('c'); else if (s === 'Esc') await p.keyboard.press('Escape');
      else if (s.startsWith('click:')) { const id = s.slice(6); await settle(p); const r = await p.evaluate(id => { const e = document.querySelector(`#card [data-id="${id}"]`); if (!e) return null; const b = e.getBoundingClientRect(); return {x: b.left + b.width / 2, y: b.top + b.height / 2}; }, id);
        if (r) await p.mouse.click(r.x, r.y); else seen.push({missing: id}); }
      else if (s === 'direct-defend') await p.evaluate(() => CP.command('encounter:defend', 'direct'));
      seen.push(await p.evaluate(() => { const I = CP.geometry().info; return {state: I.state, status: I.status, button: I.button ? I.button.caption + (I.button.enabled ? '' : '(灰)') : null, drawn: I.drawn, paused: I.paused}; }));
    }
    const out = await p.evaluate(() => ({events: CP.events.slice(), log: CP.log.slice()})); await p.close(); return {seen, ...out}; };
  const evs = o => o.events.map(e => e.events.join('+') || '-').join(' ');
  let o = await flow('T0', ['click:defense-button', 'next', 'next', 'next', 'next', 'next', 'next']);
  check('flow: 自卫点射 → 等待射界 → 瞄准中 → 首发（实拍）→ 第 2 发 → 敌艇规避 → 继续脱离 → 已脱离（实拍）', o.seen.map(s => s.state).join(',') === 'T1,T2,T3,T4,T5,T8,T9', o.seen.map(s => s.state));
  check('flow: status per step read from the fields', o.seen.map(s => s.status || '—').join('|') === '等待射界　18 / 18|瞄准中　18 / 18|点射中　17 / 18|点射中　16 / 18|敌艇规避　15 / 18|炮塔待命　15 / 18|—', o.seen.map(s => s.status));
  check('flow: one action, 停止点射 while armed, 自卫点射 after the third shot, gone after the end', o.seen.map(s => s.button || '—').join('|') === '停止点射|停止点射|停止点射|停止点射|自卫点射|自卫点射|—', o.seen.map(s => s.button));
  check('flow: originals at the first shot and at the end, illustrations between', o.seen.map(s => s.drawn).join(',') === 'illustration,illustration,original,illustration,illustration,illustration,original', o.seen.map(s => s.drawn));
  check('events come only from committed increments: 3 shots, 1 evasion with the first, no hit, nothing at the end', evs(o) === '- - muzzle+tracer+evasion muzzle+tracer muzzle+tracer - -', evs(o));
  o = await flow('T3', ['click:defense-button']);
  check('停止点射 on the first-shot original (hotspot): disarmed, the round stays airborne, the evasion continues, no new event', o.seen[0].state === 'T3c' && o.seen[0].status === '敌艇规避　17 / 18' && o.seen[0].button === '自卫点射' && o.events.every(e => !e.events.length), o);
  o = await flow('T3', ['direct-defend']);
  check('a defend command while armed returns true without extending the burst', o.seen[0].state === 'T3' && o.events.length === 0 && o.log.some(l => l.ok && /not extended/.test(l.note || '')), o);
  o = await flow('T5', ['hit']);
  check('illustration branch: Hits +1 gives one metal hit and changes nothing else (still 敌艇规避, no outcome)', o.seen[0].state === 'H1' && o.seen[0].status === '敌艇规避　15 / 18' && evs(o) === 'metal_hit', o);
  o = await flow('T0', ['refuse', 'click:defense-button', 'click:retry-button', 'click:defense-button']);
  check('refusal: nothing committed, 重试保存 C on the original resumes, the order is given again', o.seen.map(s => s.state).join(',') === 'T0,R0,T0,T1' && o.seen[1].status === null && o.seen[1].button === null && o.seen[1].drawn === 'original' &&
        o.events.every(e => !e.events.length) && o.log.some(l => l.cmd === 'encounter:defend' && !l.ok) && o.log.some(l => l.cmd === 'travel' && l.ok), o.seen);
  o = await flow('R0', ['C']);
  check('C key on the refused original does the same retry', o.seen[0].state === 'T0' && o.log.some(l => l.cmd === 'travel' && l.via === 'key:C' && l.ok), o);
  o = await flow('T4', ['Esc', 'next', 'Esc', 'next']);
  check('pause: frozen and hidden, resume replays nothing, then only the new shot', o.seen[0].paused && o.seen[0].status === null && o.seen[1].state === 'T4' && o.seen[2].state === 'T4' && o.seen[3].state === 'T5' && evs(o) === 'muzzle+tracer', o);
  o = await flow('T0', ['load', 'next']);
  check('load after the first shot: a baseline, the first shot never replays; the second sounds once', o.seen[0].state === 'L4' && o.seen[0].status === '点射中　17 / 18' && evs(o) === '- muzzle+tracer', o.events);
  o = await flow('U0', ['click:defense-button']);
  check('I-01 (installed): unseen target, button enabled, click refused before the checkpoint without a message', o.seen[0].state === 'U0' && o.seen[0].button === '自卫点射' && o.log.some(l => /3200/.test(l.why || '')), o);
  o = await flow('U0', ['click:defense-button'], 'proposed');
  check('I-01 (proposed): unseen target, button disabled; row 1 states the reason', o.seen[0].button === '自卫点射(灰)' && o.log.some(l => l.why === 'button disabled'), o);
  o = await flow('E0', ['click:defense-button']);
  check('ammo empty: status 弹药耗尽 beside a disabled button', o.seen[0].status === '弹药耗尽　0 / 18' && o.seen[0].button === '自卫点射(灰)', o);
  o = await flow('T9', ['direct-defend', 'click:route-button']);
  check('after the end: a defend command is refused (Result != Pursuing); 导航接管 C on the original resumes the route', o.seen[0].state === 'T9' && o.log.some(l => !l.ok && /Pursuing/.test(l.why || '')) && o.log.some(l => l.cmd === 'travel' && l.ok && /route resumes/.test(l.note || '')), o);
  check('only encounter:defend / encounter:cease / travel / pause are used; no practice:* command or new key', !/practice:/.test(HTML) && !/key:[ABD-Z]\b|EKeys/.test(HTML), 'found');
  check('the page reads snapshots only: no timers or clocks', !/setTimeout|setInterval|requestAnimationFrame|Date\.now|performance\.now/.test(HTML), 'found');
  check('no MAIN404 original is used in this slice', !/Pursuit404\/terminal/.test(HTML), 'found');
  check('no page errors or failed requests', R.errors.length === 0, R.errors.slice(0, 5));
  fs.writeFileSync(path.join(C.work, 'data', 'geometry.json'), JSON.stringify(GEO));
  fs.writeFileSync(path.join(C.work, 'data', 'checks.json'), JSON.stringify({passed: R.fail === 0, total: R.checks.length, failed: R.fail, shots, checks: R.checks}, null, 1));
  console.log('CD10_RUN keyframes', shots.length, 'checks', R.checks.length, 'failed', R.fail, R.checks.filter(c => !c.ok).slice(0, 6).map(c => c.name + ' ' + String(JSON.stringify(c.detail)).slice(0, 260)).join(' | '));
  await b.close(); process.exit(R.fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });

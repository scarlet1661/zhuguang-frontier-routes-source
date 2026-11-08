// ART-COMBAT-09 p1 (Claude, MAIN403 follow-up): headless Edge (playwright-core, --disable-gpu) over work-p1/pursuit-p1.html.
//  1) the 6 representative stills: closing (cockpit) / unseen (exterior) on the candidate-p0 neutral plate, patrol (cockpit) over the
//     read-only MAIN403 original - x 720 / 1080, final state
//  2) DOM geometry of every state x view x tier -> data/geometry.json
//  3) state / input / guard / replay assertions -> data/checks.json (exit code 1 on any failure)
// Usage: node cp1_run.js <config.json>  config = {playwright, edge, html, work}
const fs = require('fs'), path = require('path');
const C = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')); const {chromium} = require(C.playwright);
const FIX = JSON.parse(fs.readFileSync(path.join(C.work, 'data', 'snapshot-fixtures.json'), 'utf8'));
const HTML = fs.readFileSync(C.html, 'utf8');
const url = (q) => 'file:///' + C.html.replace(/\\/g, '/') + '?' + q;
const TIERS = [720, 1080], VIEWS = ['cockpit', 'exterior'], IDS = ['travel', 'stop', 'external', 'pause'];
const R = {checks: [], fail: 0, errors: []};
function check(name, ok, detail) { R.checks.push({name, ok: !!ok, detail: ok ? undefined : detail}); if (!ok) R.fail++; }
const ov = (a, b) => a.x0 < b.x1 - .5 && b.x0 < a.x1 - .5 && a.y0 < b.y1 - .5 && b.y0 < a.y1 - .5;
const metresInt = m => Math.round(m) + ' m';
const SAFE = ['rgb(94, 211, 197)', 'rgb(116, 211, 154)'], WARN = 'rgb(255, 154, 77)', ERR = 'rgb(255, 98, 90)';
const TREND = {closing: ['逼近', WARN], opening: ['拉开', 'rgb(94, 211, 197)'], steady: ['持平', 'rgb(169, 188, 186)']};
const ALLLOG = [];
(async () => {
  const b = await chromium.launch({executablePath: C.edge, headless: true, args: ['--disable-gpu']});
  const page = async (tier, q) => { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => R.errors.push(String(e))); p.on('requestfailed', r => R.errors.push('requestfailed ' + r.url()));
    await p.goto(url(q)); await p.evaluate(() => document.fonts.ready); return p; };
  const settle = p => p.evaluate(async () => { const im = document.querySelector('#card img.base'); if (im) { try { await im.decode(); } catch (e) { return false; } } return true; });
  const GEO = {};
  // ---------------------------------------------------------------- stills
  const shots = [];
  for (const tier of TIERS) {
    const p = await page(tier, 'card=1&rm=1&bg=raw&r=' + tier);
    for (const [sid, view] of FIX.images) {
      await p.evaluate(([s, v, t]) => CP.go(s, v, t, true, 'raw'), [sid, view, tier]); const ok = await settle(p);
      const g = await p.evaluate(() => CP.geometry());
      const expectRaw = sid === 'patrol';
      check(`still ${tier}/${view}-${sid}: base ${expectRaw ? 'read-only original' : 'candidate-p0 neutral plate'}`, ok && g.info.raw === expectRaw && (!expectRaw || g.baseLoaded === true), {ok, raw: g.info.raw, loaded: g.baseLoaded});
      const f = path.join(C.work, 'shots', String(tier), `${view}-${sid}.png`); fs.mkdirSync(path.dirname(f), {recursive: true});
      await p.locator('#card').screenshot({path: f}); shots.push({path: path.relative(C.work, f).replace(/\\/g, '/'), base: g.info.base, state: sid, view, tier, mockup: true});
    }
    await p.close();
  }
  // ---------------------------------------------------------------- geometry + per-state rules
  for (const tier of TIERS) {
    const p = await page(tier, 'bg=raw&r=' + tier);
    for (const st of FIX.states) for (const view of VIEWS) {
      await p.evaluate(([s, v, t]) => CP.go(s, v, t, false, 'raw'), [st.id, view, tier]); await settle(p);
      const g = await p.evaluate(() => { document.getAnimations().forEach(a => { if (a.effect && a.effect.getTiming().iterations !== Infinity) a.finish(); }); return CP.geometry(); });
      const v = g.info.view, key = `${tier}/${st.id}/${v}`; GEO[key] = g; const s = st.snapshot, E = g.elements, S = g.S;
      const has = id => E.some(e => e.id === id), all = id => E.filter(e => e.id === id), one = id => E.find(e => e.id === id), tag = `${key}:`;
      const confirmed = s.outcome === 'patrol' || s.outcome === 'lost_contact', live = g.info.live;
      if (g.info.raw) { check(tag + 'original loaded', g.baseLoaded === true, g.baseLoaded);
        const pr = g.info.pane, ip = g.info.installedPane; check(tag + 'pane fully covers the installed pane in the original', pr && pr.x0 <= ip.x0 + .5 && pr.y0 <= ip.y0 + .5 && pr.x1 >= ip.x1 - .5 && pr.y1 >= ip.y1 - .5, {pr, ip}); }
      check(tag + 'no text overflows', !E.some(e => e.overflow), E.filter(e => e.overflow).map(e => e.id + ' ' + e.text));
      const fit = e => e.x0 >= -.5 && e.y0 >= -.5 && e.x1 <= g.W + .5 && e.y1 <= g.H + .5;
      check(tag + 'everything inside the viewport', E.filter(e => !['scene', 'hud', 'marker', 'frame', 'base'].includes(e.id)).every(fit), E.filter(e => !fit(e)).map(e => e.id));
      const panels = E.filter(e => ['tab', 'control', 'status', 'readout', 'pane'].includes(e.id));
      check(tag + 'HUD panels do not overlap', panels.every((a, i) => panels.every((c, j) => i >= j || !ov(a, c))), panels.map(e => e.id));
      if (s.hold === 'pause') { check(tag + 'pause hides every pursuit element', !['status', 'marker', 'frame', 'arrow', 'control', 'pane'].some(has) && has('pause-dim'), E.map(e => e.id)); continue; }
      if (s.hold === 'terminal') { check(tag + 'terminal adds no pursuit element', !['status', 'marker', 'frame', 'arrow', 'control', 'pane', 'trend-glyph'].some(has), E.map(e => e.id)); continue; }
      if (live) {
        const sb = one('status'); check(tag + 'status box at 32,110, 326 SU wide', sb && Math.abs(sb.x0 - 32 * S) < 1 && Math.abs(sb.y0 - 110 * S) < 1 && Math.abs(sb.x1 - sb.x0 - 326 * S) < 1.5, sb);
        const ctl = all('control').map(e => [e.text, e.cmd || '']);
        check(tag + 'right controls state the corrected C / X', JSON.stringify(ctl) === JSON.stringify([['导航接管 · C', 'travel'], ['手动驾驶 · X', 'stop'], [v === 'cockpit' ? '离座 · E' : '进入船内 · E', '']]), ctl);
        check(tag + 'no centre pane while the pursuit is live', !has('pane'), E.map(e => e.id));
        const acc = one('status-accent');
        if (s.contact.observed) {
          const d = one('status-distance'), w = one('status-trend'), gl = all('trend-glyph');
          check(tag + 'enemy distance once, %.0f m, in the status box', d && d.text === metresInt(s.contact.rangeMetres) && !has('tag') && !has('pill') && E.filter(e => e.text === d.text).length === 1, d);
          check(tag + 'trend glyph + word after the distance, trend colour', gl.length === 1 && w && w.text === TREND[s.contact.trend][0] && w.color === TREND[s.contact.trend][1] && gl[0].x0 >= d.x1 && w.x0 >= gl[0].x1, {gl: gl.length, w});
          check(tag + 'accent says threat (state.error), never the trend colour', acc && acc.bg === ERR, acc && acc.bg);
        } else {
          const u = one('status-unseen'); check(tag + 'unseen: 截击艇　位置不明, warn text and accent, no marker / distance / trend', u && u.text === '位置不明' && u.color === WARN && acc && acc.bg === WARN && !has('marker') && !has('status-distance') && !has('trend-glyph'), {u, acc: acc && acc.bg});
          check(tag + 'unseen: no safe / success colour, no tracking or safety wording', !E.some(e => SAFE.includes(e.color)) && !E.some(e => e.text && /追踪|跟踪|锁定|安全|tracking/i.test(e.text)), E.filter(e => SAFE.includes(e.color)).map(e => e.id));
        }
        const x = one('status-exit-text'); check(tag + 'exit row: 接应区　%.0f m', x && x.text === '接应区　' + metresInt(s.exit.boundaryMetres), x);
        const M = s.contact.observed && s.contact.marker && s.contact.marker[v], mk = g.info.marker || {};
        if (M && M.screen === 'on') check(tag + 'on-screen target never becomes an arrow', !has('arrow'), {mk});
        const masks = g.info.masks, arrow = one('arrow');
        if (arrow) { const cx = (arrow.x0 + arrow.x1) / 2, cy = (arrow.y0 + arrow.y1) / 2, h = 12 * S, A = {x0: cx - h, y0: cy - h, x1: cx + h, y1: cy + h};   // native half-size box, not the rotated bounds
          check(tag + 'arrow clear of every opaque mask', !masks.some(q => ov(A, q)), {A, masks}); }
        if (mk.pieces) { const hit = mk.pieces.filter(([A, B]) => masks.some(q => { const r = {x0: Math.min(A[0], B[0]), y0: Math.min(A[1], B[1]), x1: Math.max(A[0], B[0]) + .01, y1: Math.max(A[1], B[1]) + .01}; return ov(r, q); }));
          check(tag + 'frame strokes clear of every opaque mask (instrument included)', hit.length === 0, hit); }
        if (M && M.screen === 'on' && has('frame')) { const T = {x0: (M.centre[0] - M.size[0] / 2) * S, y0: (M.centre[1] - M.size[1] / 2) * S, x1: (M.centre[0] + M.size[0] / 2) * S, y1: (M.centre[1] + M.size[1] / 2) * S};
          check(tag + 'nothing covers the current target', !panels.some(q => ov(T, q)), panels.filter(q => ov(T, q)).map(e => e.id)); }
        if (st.id === 'under-instrument' && v === 'cockpit') check(tag + 'on screen behind the instrument: no frame, no arrow; distance + trend stay in the box', mk.mode === 'hidden' && mk.screen === 'on' && !has('arrow') && has('status-distance'), mk);
        if (st.id === 'behind-low') check(tag + (v === 'cockpit' ? 'behind with the ray over the console: arrow hidden (native rule), box keeps the range' : 'behind-low exterior: arrow on the true bearing'),
                                          v === 'cockpit' ? mk.mode === 'hidden' && mk.reason === 'arrow-under-ui' && has('status-distance') : mk.mode === 'arrow' && has('arrow'), mk);
        if (v === 'exterior') { const vals = all('readout-value').map(e => e.text);
          check(tag + 'exterior readout: destination, mode, speed, distance once', JSON.stringify(vals) === JSON.stringify(['远望站', s.mode === 'navigation' ? '导航' : '手动', s.speedMps + ' m/s', '3999 m']), vals); }
      } else check(tag + 'no live box, marker or C / X controls outside the live pursuit', !has('status') && !has('marker') && !E.some(e => e.id === 'control' && e.cmd), E.map(e => e.id));
      if (confirmed) { const line = one('pane-outcome'), btn = one('pane-button');
        check(tag + 'confirmed outcome pane', line && line.text === (s.outcome === 'patrol' ? '已进入接应区' : '已脱离截击艇'), line);
        check(tag + 'C resumes only with canResumeRoute', s.canResumeRoute ? btn && btn.cmd === 'travel' && btn.text === '导航接管   C' : !btn, btn); }
      else if (s.hold === 'save_failed') { const line = one('pane-hold'), btn = one('pane-button');
        check(tag + 'save failure: reason beside the retry, nothing live', line && line.text === '保存失败，遭遇已暂缓' && btn && btn.cmd === 'travel' && btn.text === '重试保存   C' && !has('status') && !has('marker'), [line, btn]); }
      else check(tag + 'no success cue or resume before a confirmed outcome', !has('pane-outcome') && !E.some(e => e.id === 'pane-button'), E.filter(e => e.id === 'pane-button'));
      const dist = E.filter(e => e.text && /\d+(\.\d)?\s?k?m$/.test(e.text) && !['status-distance', 'readout-value'].includes(e.id) && !e.text.startsWith('接应区'));
      check(tag + 'no other distance text', dist.length === 0, dist.map(e => e.id + ' ' + e.text));
      if (v === 'cockpit') check(tag + 'cockpit HUD repeats no speed / mode', !E.some(e => e.text && /m\/s/.test(e.text)) && !has('readout') && !E.some(e => e.text && /^(导航|手动)$/.test(e.text)), E.filter(e => e.text && /m\/s|^(导航|手动)$/.test(e.text)).map(e => e.id));
    }
    for (const st of FIX.states) for (const view of VIEWS) {
      const sig = await p.evaluate(async ([s, v, t]) => { const out = [];
        for (const rm of [false, true]) { CP.go(s, v, t, rm, 'raw'); const im = document.querySelector('#card img.base'); if (im) { try { await im.decode(); } catch (e) {} }
          document.getAnimations().forEach(a => { if (a.effect && a.effect.getTiming().iterations !== Infinity) a.finish(); });
          const g = CP.geometry(); out.push({sig: JSON.stringify(g.elements.map(e => [e.id, e.text, Math.round(e.x0), Math.round(e.y0), Math.round(e.x1), Math.round(e.y1), e.cmd])),
            running: document.getAnimations().filter(a => a.playState === 'running').length}); }
        return out; }, [st.id, view, tier]);
      check(`${tier}/${st.id}/${view}: reduced motion final state equals default`, sig[0].sig === sig[1].sig, 'differs');
      check(`${tier}/${st.id}/${view}: reduced motion runs no animation`, sig[1].running === 0, sig[1].running);
    }
    await p.close();
  }
  // ---------------------------------------------------------------- inputs: corrected C / X, supplied guards (fresh page per scenario)
  const scen = async (name, state, view, steps, expect) => {
    const p = await page(1080, 'bg=raw&r=1080'); await p.evaluate(([s, v]) => CP.go(s, v, 1080, false, 'raw'), [state, view]);
    for (const st of steps) { if (st.startsWith('click:')) await p.evaluate(id => CP.click(id), st.slice(6)); else if (st.startsWith('cmd:')) await p.evaluate(c => CP.clickCmd(c), st.slice(4)); else await p.keyboard.press(st); }
    const out = await p.evaluate(() => ({log: CP.log.slice(), geo: CP.geometry()})); await p.close();
    ALLLOG.push(...out.log);
    const got = out.log.map(l => (l.ok ? '+' : '-') + l.cmd + (l.meaning ? ':' + l.meaning : '')).join(' ');
    check(`input ${name}: ${got}`, got === expect, {expect, got}); return out;
  };
  const ids = o => o.geo.elements.map(e => e.id), vals = o => o.geo.elements.filter(e => e.id === 'readout-value').map(e => e.text);
  let o = await scen('closing cockpit C X C V Esc Esc', 'closing', 'cockpit', ['c', 'x', 'c', 'v', 'Escape', 'Escape'], '+travel:navigation +stop:manual +travel:navigation +external +pause +pause');
  check('closing: X hands the helm to manual, C takes navigation back', o.log.slice(0, 3).map(l => l.modeAfter).join(',') === 'navigation,manual,navigation', o.log.map(l => l.modeAfter));
  o = await scen('closing C C (never toggles)', 'closing', 'cockpit', ['c', 'c'], '+travel:navigation +travel:navigation');
  check('closing: C twice stays navigation', o.log.every(l => l.modeAfter === 'navigation'), o.log.map(l => l.modeAfter));
  o = await scen('closing exterior buttons 手动驾驶 then 导航接管', 'closing', 'exterior', ['cmd:stop'], '+stop:manual');
  check('exterior: the readout shows 手动 after X / 手动驾驶', vals(o)[1] === '手动', vals(o));
  o = await scen('unseen exterior X C', 'unseen', 'exterior', ['x', 'cmd:travel'], '+stop:manual +travel:navigation');
  check('exterior: the readout shows 导航 again after C', vals(o)[1] === '导航', vals(o));
  o = await scen('patrol click resume, then C', 'patrol', 'cockpit', ['click:pane-button', 'c'], '+travel:resume +travel:navigation');
  check('patrol: after the resume no pane, box or marker remains', !['pane', 'status', 'marker'].some(i => ids(o).includes(i)), ids(o));
  await scen('lost-contact C', 'lost-contact', 'exterior', ['c'], '+travel:resume');
  await scen('patrol paused C', 'patrol', 'exterior', ['Escape', 'c'], '+pause -travel');
  await scen('save failure C X V click', 'hold-save', 'cockpit', ['c', 'x', 'v', 'click:pane-button'], '+travel:retry -stop +external +travel:retry');
  o = await scen('hold-pause Esc then C', 'hold-pause', 'cockpit', ['Escape', 'c'], '+pause +travel:navigation');
  check('hold-pause: Esc returns to the live pursuit HUD', ids(o).includes('status') && !ids(o).includes('pause-dim'), ids(o));
  await scen('terminal C X V Esc', 'hold-terminal', 'cockpit', ['c', 'x', 'v', 'Escape'], '-travel -stop -external -pause');
  check('every key / click result equals the supplied guard', ALLLOG.length > 0 && ALLLOG.every(l => l.ok === (l.supplied === true)), ALLLOG.filter(l => l.ok !== (l.supplied === true)));
  check('only existing command ids are issued', ALLLOG.every(l => IDS.includes(l.cmd)), [...new Set(ALLLOG.map(l => l.cmd))]);
  check('C never hands the helm to manual', ALLLOG.filter(l => l.cmd === 'travel' && l.ok).every(l => l.modeAfter !== 'manual'), ALLLOG.filter(l => l.cmd === 'travel'));
  check('no practice:* command id anywhere in the sample', !/practice:/.test(HTML), 'practice: found');
  // ---------------------------------------------------------------- no replay
  { const p = await page(1080, 'bg=raw&r=1080');
    const r = await p.evaluate(() => { const n = () => document.querySelectorAll('#card .enter').length; CP.go('patrol', 'exterior', 1080, false, 'raw'); const first = n();
      CP.rerender(); const re = n(); CP.key('v'); const view = n(); CP.go('closing', 'exterior', 1080, false, 'raw'); const older = n(); CP.go('patrol', 'exterior', 1080, false, 'raw'); const back = n(); return {first, re, view, older, back}; });
    check('one-shot fade plays once for a newer snapshot only', r.first > 0 && r.re === 0 && r.view === 0 && r.older === 0 && r.back === 0, r); await p.close(); }
  for (const s of ['patrol', 'unseen', 'hold-save', 'closing']) { const p = await page(1080, `bg=raw&r=1080&v=exterior&s=${s}`);
    const n = await p.evaluate(() => document.querySelectorAll('#card .enter').length); check(`reload into ${s}: nothing replays`, n === 0, n); await p.close(); }
  check('no page errors or failed requests', R.errors.length === 0, R.errors.slice(0, 5));
  fs.writeFileSync(path.join(C.work, 'data', 'geometry.json'), JSON.stringify(GEO));
  fs.writeFileSync(path.join(C.work, 'data', 'checks.json'), JSON.stringify({passed: R.fail === 0, total: R.checks.length, failed: R.fail, shots, checks: R.checks}, null, 1));
  console.log('CP1_RUN', 'stills', shots.length, 'checks', R.checks.length, 'failed', R.fail, R.checks.filter(c => !c.ok).slice(0, 8).map(c => c.name + ' ' + String(JSON.stringify(c.detail)).slice(0, 200)).join(' | '));
  await b.close(); process.exit(R.fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });

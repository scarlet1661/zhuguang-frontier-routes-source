// ART-COMBAT-09 (Claude, MAIN403): headless Edge (playwright-core, --disable-gpu) over work/pursuit.html.
//  1) the 12 representative stills: 3 groups (closing / unseen / patrol) x cockpit / chase x 720 / 1080, card mode, final state
//  2) DOM geometry of every state x view x tier -> data/geometry.json
//  3) state / input assertions -> data/checks.json (exit code 1 on any failure)
// Usage: node cp_run.js <config.json>  config = {playwright, edge, html, work}
const fs = require('fs'), path = require('path');
const C = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')); const {chromium} = require(C.playwright);
const FIX = JSON.parse(fs.readFileSync(path.join(C.work, 'data', 'snapshot-fixtures.json'), 'utf8'));
const HTML = fs.readFileSync(C.html, 'utf8');
const url = (q) => 'file:///' + C.html.replace(/\\/g, '/') + '?' + q;
const TIERS = [720, 1080], VIEWS = ['cockpit', 'chase', 'walking'], IDS = ['travel', 'stop', 'external', 'pause'];
const R = {checks: [], fail: 0, errors: []};
function check(name, ok, detail) { R.checks.push({name, ok: !!ok, detail: ok ? undefined : detail}); if (!ok) R.fail++; }
const ov = (a, b) => a.x0 < b.x1 - .5 && b.x0 < a.x1 - .5 && a.y0 < b.y1 - .5 && b.y0 < a.y1 - .5;
function inPoly(x, y, P) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j];
  if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; }
function hitsPoly(r, P) { return [[r.x0, r.y0], [r.x1, r.y0], [r.x0, r.y1], [r.x1, r.y1], [(r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2]].some(q => inPoly(q[0], q[1], P)); }
const metres = m => m >= 10000 ? (m / 1000).toFixed(1) + ' km' : Math.round(m) + ' m';
const SAFE = ['rgb(94, 211, 197)', 'rgb(116, 211, 154)'];   // accent.teal, state.ok: never in an unobserved state
const ALLLOG = [];
(async () => {
  const b = await chromium.launch({executablePath: C.edge, headless: true, args: ['--disable-gpu']});
  const page = async (tier, q) => { const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => R.errors.push(String(e))); p.on('requestfailed', r => R.errors.push('requestfailed ' + r.url()));
    await p.goto(url(q)); await p.evaluate(() => document.fonts.ready); return p; };
  const GEO = {};
  // ---------------------------------------------------------------- stills (final state: reduced motion, identical by the check below)
  const shots = [];
  for (const tier of TIERS) {
    const p = await page(tier, 'card=1&rm=1&r=' + tier);
    for (const [sid, view] of FIX.images) {
      await p.evaluate(([s, v, t]) => CP.go(s, v, t, true), [sid, view, tier]);
      const f = path.join(C.work, 'shots', String(tier), `${view}-${sid}.png`); fs.mkdirSync(path.dirname(f), {recursive: true});
      await p.locator('#card').screenshot({path: f}); shots.push(path.relative(C.work, f).replace(/\\/g, '/'));
    }
    await p.close();
  }
  // ---------------------------------------------------------------- geometry + per-state rules
  for (const tier of TIERS) {
    const p = await page(tier, 'r=' + tier);
    for (const st of FIX.states) for (const view of VIEWS) {
      const g = await p.evaluate(([s, v, t]) => { CP.go(s, v, t, false); document.getAnimations().forEach(a => { if (a.effect && a.effect.getTiming().iterations !== Infinity) a.finish(); }); return CP.geometry(); }, [st.id, view, tier]);
      const key = `${tier}/${st.id}/${g.info.view}`; GEO[key] = g; const s = st.snapshot, E = g.elements, has = id => E.some(e => e.id === id), all = id => E.filter(e => e.id === id);
      const tag = `${key}:`, v = g.info.view;
      check(tag + 'no text overflows', !E.some(e => e.overflow), E.filter(e => e.overflow).map(e => e.id + ' ' + e.text));
      const fit = e => e.x0 >= -.5 && e.y0 >= -.5 && e.x1 <= g.W + .5 && e.y1 <= g.H + .5;
      check(tag + 'everything inside the viewport', E.filter(e => e.id !== 'scene' && e.id !== 'hud' && e.id !== 'marker' && e.id !== 'frame').every(fit), E.filter(e => !fit(e)).map(e => e.id));
      const protectedIds = ['tab', 'command', 'readout', 'pane', 'strip'], prot = E.filter(e => protectedIds.includes(e.id));
      const markers = E.filter(e => ['tag', 'pill', 'arrow'].includes(e.id));
      check(tag + 'marker / tag / pill never cover HUD panels', markers.every(m => !prot.some(q => ov(m, q))), markers.filter(m => prot.some(q => ov(m, q))).map(m => m.id));
      if (g.info.console) check(tag + 'nothing covers the cockpit main instrument', markers.concat(E.filter(e => ['strip', 'pane'].includes(e.id))).every(m => !hitsPoly(m, g.info.console)), markers.map(m => m.id));
      check(tag + 'HUD panels do not overlap each other', prot.every((a, i) => prot.every((c, j) => i >= j || !ov(a, c))), prot.map(e => e.id));
      const M = s.contact.marker && s.contact.marker[v];
      if (M && M.screen === 'on' && has('frame')) { const S = g.S, T = {x0: (M.centre[0] - M.size[0] / 2) * S, y0: (M.centre[1] - M.size[1] / 2) * S, x1: (M.centre[0] + M.size[0] / 2) * S, y1: (M.centre[1] + M.size[1] / 2) * S};
        const cover = prot.concat(all('tag'), all('pill')).filter(q => ov(T, q)); check(tag + 'nothing covers the current target', cover.length === 0, cover.map(e => e.id)); }
      const confirmed = s.outcome === 'patrol' || s.outcome === 'lost_contact', pursuit = s.active && s.outcome === 'none';
      if (s.hold === 'pause') { check(tag + 'pause hides every HUD element', E.filter(e => !['scene', 'hud', 'star', 'beacon', 'console', 'pause-dim', 'terminal-screen', 'interior'].includes(e.id)).length === 0 && has('pause-dim'), E.map(e => e.id)); continue; }
      if (s.hold === 'terminal' || v === 'walking') { check(tag + `${v} keeps only the strip`, has('strip') === pursuit && !has('tab') && !has('command') && !has('marker') && !has('readout') && !has('pane') && !has('beacon') && !has('strip-distance') && !has('trend-glyph'), E.map(e => e.id));
        if (pursuit) { const ph = E.find(e => e.id === 'strip-phrase'); check(tag + 'strip phrase', ph && ph.text === (s.contact.observed ? '遭到追击' : '位置不明'), ph); }
        continue; }
      if (!s.contact.observed || confirmed) check(tag + 'no marker, distance or trend', !has('marker') && !has('tag') && !has('pill') && !has('trend-glyph') && !has('strip-distance'), E.map(e => e.id));
      if (!s.contact.observed) {
        check(tag + 'unobserved: no safe / success colour anywhere', !E.some(e => SAFE.includes(e.color)), E.filter(e => SAFE.includes(e.color)).map(e => e.id));
        check(tag + 'unobserved: no enemy-tracking wording', !E.some(e => e.text && /追踪|跟踪|锁定|tracking/i.test(e.text)), E.filter(e => e.text && /追踪|跟踪|锁定/.test(e.text)).map(e => e.text)); }
      if (s.contact.observed && !confirmed) {
        const labels = all('tag').length + all('pill').length, d = E.filter(e => ['tag-distance', 'pill-distance', 'strip-distance'].includes(e.id)), fb = g.info.marker && g.info.marker.fallback === 'strip';
        check(tag + 'distance once, %.0f m from the snapshot: on the marker label, or in the strip when no label fits', d.length === 1 && d[0].text === Math.round(s.contact.rangeM) + ' m' && labels <= 1 && (d[0].id === 'strip-distance') === fb && fb === (labels === 0), {d: d.map(e => e.id + ' ' + e.text), labels, fb});
        const tg = all('trend-glyph'); check(tag + 'trend glyph once', tg.length === 1, tg.length);
        const word = E.find(e => ['tag-trend', 'pill-trend', 'strip-trend'].includes(e.id)); check(tag + 'trend word matches the snapshot', word && word.text === {closing: '逼近', opening: '拉开', steady: '持平'}[s.contact.trend], word);
        if (st.id === 'closing-low') check(tag + 'bearing under the main instrument: no arrow, distance + trend in the strip (cockpit) / tag (chase)', v === 'cockpit' ? fb && !has('arrow') : !fb && labels === 1, {fb, labels, marker: g.info.marker}); }
      const dist = E.filter(e => e.text && /\d+(\.\d)? k?m$/.test(e.text) && !['readout-value', 'tag-distance', 'pill-distance', 'strip-distance'].includes(e.id));
      check(tag + 'no other distance text', dist.length === 0, dist.map(e => e.id + ' ' + e.text));
      const stripPhrase = E.find(e => e.id === 'strip-phrase');
      if (pursuit) check(tag + 'strip phrase', stripPhrase && stripPhrase.text === (s.contact.observed ? '遭到追击' : '位置不明'), stripPhrase);
      if (confirmed) {
        const line = E.find(e => e.id === 'pane-line'); check(tag + 'confirmed outcome pane', !has('strip') && line && line.text === (s.outcome === 'patrol' ? '已进入接应区' : '已脱离截击艇'), line);
        const btn = E.find(e => e.id === 'pane-button'); check(tag + 'resume action only with canResumeRoute', s.canResumeRoute ? btn && btn.cmd === 'travel' && btn.text === '导航接管   C' : !btn, btn);
      } else if (s.hold === 'save_failed') {
        const line = E.find(e => e.id === 'pane-line'), btn = E.find(e => e.id === 'pane-button');
        check(tag + 'save failure keeps the existing pane', line && line.text === '保存失败，遭遇已暂缓' && btn && btn.cmd === 'travel' && btn.text === '重试保存   C', [line, btn]);
      } else check(tag + 'no success cue or resume without a confirmed outcome', !has('pane') && !E.some(e => e.cmd === 'travel'), E.filter(e => e.id === 'pane' || e.cmd === 'travel'));
      const zone = s.exit && s.exit.kind === 'patrol';
      check(tag + 'zone cue only with a reachable zone', zone ? all('beacon').length === 3 : all('beacon').length === 0, all('beacon').length);
      const speed = E.filter(e => e.text && /m\/s/.test(e.text));
      if (v === 'cockpit') check(tag + 'cockpit HUD repeats no speed / mode', speed.length === 0 && !has('readout'), speed.map(e => e.id));
      if (v === 'chase') {
        const vals = all('readout-value').map(e => e.text); check(tag + 'chase speed / mode once, in the existing readout', speed.length === 1 && speed[0].id === 'readout-value', speed.map(e => e.id));
        check(tag + 'readout destination / distance', zone && s.outcome === 'none' ? vals[0] === '接应区' && vals[3] === metres(s.exit.distanceM) : vals[0] === FIX.voyage.destination && vals[3] === metres(FIX.voyage.destinationDistanceM), vals);
      }
    }
    // reduced motion: same final DOM (ids, texts, rects) as the default
    for (const st of FIX.states) for (const view of VIEWS) {
      const sig = await p.evaluate(([s, v, t]) => { const out = [];
        for (const rm of [false, true]) { CP.go(s, v, t, rm); document.getAnimations().forEach(a => { if (a.effect && a.effect.getTiming().iterations !== Infinity) a.finish(); });
          const g = CP.geometry(); out.push({sig: JSON.stringify(g.elements.map(e => [e.id, e.text, Math.round(e.x0), Math.round(e.y0), Math.round(e.x1), Math.round(e.y1), e.cmd])),
            running: document.getAnimations().filter(a => a.playState === 'running').length}); }
        return out; }, [st.id, view, tier]);
      check(`${tier}/${st.id}/${view}: reduced motion final state equals default`, sig[0].sig === sig[1].sig, 'differs');
      check(`${tier}/${st.id}/${view}: reduced motion runs no animation`, sig[1].running === 0, sig[1].running);
    }
    await p.close();
  }
  // ---------------------------------------------------------------- inputs: keys and clicks obey the supplied guards (fresh page per scenario)
  const scen = async (name, state, view, steps, expect) => {
    const p = await page(1080, 'r=1080'); await p.evaluate(([s, v]) => CP.go(s, v, 1080, false), [state, view]);
    for (const st of steps) { if (st.startsWith('click:')) await p.evaluate(id => CP.click(id), st.slice(6)); else await p.keyboard.press(st); }
    const out = await p.evaluate(() => ({log: CP.log.slice(), geo: CP.geometry()})); await p.close();
    ALLLOG.push(...out.log);
    const got = out.log.map(l => (l.ok ? '+' : '-') + l.cmd + (l.meaning ? ':' + l.meaning : '')).join(' ');
    check(`input ${name}: ${got}`, got === expect, {expect, got}); return out;
  };
  const ids = o => o.geo.elements.map(e => e.id);
  let o = await scen('closing cockpit C X V Esc Esc', 'closing', 'cockpit', ['c', 'x', 'v', 'Escape', 'Escape'], '+travel:nav +stop +external +pause +pause');
  check('closing: C toggles helm ownership, shown once in the chase readout', o.geo.elements.filter(e => e.id === 'readout-value')[1].text === '手动', o.geo.elements.filter(e => e.id === 'readout-value').map(e => e.text));
  await scen('closing paused C X', 'closing', 'chase', ['Escape', 'c', 'x'], '+pause -travel -stop');
  await scen('unseen C', 'unseen', 'chase', ['c'], '+travel:nav');
  o = await scen('patrol click resume, then C', 'patrol', 'cockpit', ['click:pane-button', 'c'], '+travel:resume +travel:nav');
  check('patrol: after resume no pane, strip, marker or zone lights', !['pane', 'strip', 'marker', 'beacon'].some(i => ids(o).includes(i)), ids(o));
  await scen('patrol paused C', 'patrol', 'chase', ['Escape', 'c'], '+pause -travel');
  await scen('disengaged C', 'disengaged', 'chase', ['c'], '+travel:resume');
  await scen('save failure C X V click', 'hold-save', 'cockpit', ['c', 'x', 'v', 'click:pane-button'], '+travel:retry +stop +external +travel:retry');
  await scen('terminal C X V Esc', 'hold-terminal', 'cockpit', ['c', 'x', 'v', 'Escape'], '-travel -stop -external -pause');
  o = await scen('hold-pause Esc then C', 'hold-pause', 'cockpit', ['Escape', 'c'], '+pause +travel:nav');
  check('hold-pause: Esc returns to the pursuit HUD', ids(o).includes('strip') && !ids(o).includes('pause-dim'), ids(o));
  await scen('walking C X V Esc', 'closing', 'walking', ['c', 'x', 'v', 'Escape'], '-travel -stop -external +pause');
  check('every key / click result equals the supplied guard', ALLLOG.length > 0 && ALLLOG.every(l => l.ok === (l.supplied === true)), ALLLOG.filter(l => l.ok !== (l.supplied === true)));
  check('only existing command ids are issued', ALLLOG.every(l => IDS.includes(l.cmd)), [...new Set(ALLLOG.map(l => l.cmd))]);
  check('no practice:* command id anywhere in the sample', !/practice:/.test(HTML), 'practice: found in pursuit.html');
  // no replay: the first snapshot after a load is a baseline; re-render, V, revisits and older sequences never restart one-shots
  { const p = await page(1080, 'r=1080');
    const r = await p.evaluate(() => { const n = () => document.querySelectorAll('#card .enter').length; CP.go('patrol', 'chase', 1080, false); const first = n();
      CP.rerender(); const re = n(); CP.key('v'); const view = n(); CP.go('closing', 'chase', 1080, false); const older = n(); CP.go('patrol', 'chase', 1080, false); const back = n(); return {first, re, view, older, back}; });
    check('one-shot fade plays once for a newer snapshot only', r.first > 0 && r.re === 0 && r.view === 0 && r.older === 0 && r.back === 0, r); await p.close(); }
  for (const s of ['patrol', 'unseen', 'hold-save']) { const p = await page(1080, `r=1080&v=chase&s=${s}`);
    const n = await p.evaluate(() => document.querySelectorAll('#card .enter').length); check(`reload into ${s}: nothing replays`, n === 0, n); await p.close(); }
  check('no page errors or failed requests', R.errors.length === 0, R.errors.slice(0, 5));
  fs.writeFileSync(path.join(C.work, 'data', 'geometry.json'), JSON.stringify(GEO));
  fs.writeFileSync(path.join(C.work, 'data', 'checks.json'), JSON.stringify({passed: R.fail === 0, total: R.checks.length, failed: R.fail, shots, checks: R.checks}, null, 1));
  console.log('CP_RUN', 'stills', shots.length, 'checks', R.checks.length, 'failed', R.fail, R.checks.filter(c => !c.ok).slice(0, 8).map(c => c.name + ' ' + String(JSON.stringify(c.detail)).slice(0, 160)).join(' | '));
  await b.close(); process.exit(R.fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });

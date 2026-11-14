// ART-UI-14 work-interstellar-p1 (Claude, MAIN497 backup): targeted checks of the changed branches only, one representative image per resolution.
// Usage: node is_shots.js <playwright-core dir> <edge exe> <work dir> <source dir>
const [PW, EDGE, W, SRC] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const { adaptInterstellar: adapt } = require(path.join(SRC, 'adapter.js')); const FX = JSON.parse(fs.readFileSync(path.join(SRC, 'fixture.json'), 'utf8')).states;
const res = {}; const errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
const A = k => adapt(FX[k].input); let a;
a = A('align'); check('align: CanCancelInterstellar true -> X 取消跃迁 enabled; time 约 26 秒 labelled 剩余; distance —; no C', a.actions.x && a.actions.x.caption === '取消跃迁' && a.actions.x.enabled && a.instrument.readout === '约 26 秒' && a.instrument.timeLabel === '剩余' && a.instrument.distance === '—' && a.actions.c === null, a);
a = A('crossing'); check('crossing: CanCancelInterstellar false -> X hidden even though the HUD showBrake input says true; the message 按 C 继续跃迁。 does not create C (no Message parsing) and is not repeated', a.actions.x === null && a.actions.c === null && a.hints.length === 0 && a.instrument.readout === '约 15 秒', a);
a = A('exit'); check('exit: no X, time 约 4 秒', a.actions.x === null && a.instrument.readout === '约 4 秒', a.instrument);
a = A('paused'); check('paused without resume flag: no C, no clock (—), no progress', a.actions.c === null && a.instrument.readout === '—' && a.instrument.progress === -1 && a.instrument.hold, a);
a = A('reentry'); check('re-entry: InterstellarResumeRequired true -> C 继续; X hidden; caption 跃迁暂停 · C 继续 as given; no clock', a.actions.c && a.actions.c.caption === '继续' && a.actions.x === null && a.instrument.resumeCaption === 'C  跃迁暂停 · C 继续' && a.instrument.readout === '—', a);
a = A('quantum_same'); check('same-system quantum unchanged: X 制动 from the HUD guard, distance from the snapshot, Eta 约 12 秒', a.actions.x && a.actions.x.caption === '制动' && a.instrument.distance === '1.2 km' && a.instrument.readout === '约 12 秒' && !a.interstellar, a);
a = A('missing_fields'); check('missing FSnapshot.Interstellar: nothing inferred from ModeId / message - X and C hidden, time shown from Eta, distance —, gap listed', a.actions.x === null && a.actions.c === null && a.instrument.distance === '—' && a.gaps.some(g => /Interstellar missing/.test(g)), a);
a = adapt({ snapshot: { Docked: false, Interstellar: true, ModeId: 'interstellar_align', Mode: '跃迁准备', Eta: 26, DynamicVisible: true, Auto: true }, ui: { docked: false, showBrake: true, canStop: true } });
check('cross-system with CanCancel / Resume fields missing: X and C hidden (not taken from the HUD guard), two gaps', a.actions.x === null && a.actions.c === null && a.gaps.length === 2, a);
a = A('industrial_return'); check('docked industrial return unchanged from p0: only 寂静中继站, preselected, 启航 enabled', a.panel.rows.length === 1 && a.panel.selected === 'silent_relay' && a.actions.c.enabled, a.panel);
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(path.join(W, 'interstellar-sample.html')).href; const shots = [];
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?shot=1&state=align'); await pg.waitForFunction(() => window.__render);
    const t = await pg.evaluate(() => ({ inst: document.getElementById('inst').innerText, panel: document.getElementById('panel').innerText }));
    check('page ' + h + ': align shows 取消跃迁 · X, 剩余 / 约 26 秒, no m/s, no 0 m', /取消跃迁 · X/.test(t.panel) && /剩余/.test(t.inst) && /约 26 秒/.test(t.inst) && !/m\/s/.test(t.inst) && !/\b0 m\b/.test(t.inst), t);
    const dir = path.join(W, 'frames', String(h)); fs.mkdirSync(dir, { recursive: true }); const f = path.join(dir, 'interstellar-align-cancel.png'); await pg.screenshot({ path: f }); shots.push(path.relative(W, f).split(path.sep).join('/')); await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots };
  fs.writeFileSync(path.join(W, 'interstellar-check.json'), JSON.stringify(out, null, 1)); console.log('IS_SHOTS', out.passed + '/' + out.total, shots.length, 'frames', errors.join('\n')); process.exit(errors.length ? 1 : 0);
})();

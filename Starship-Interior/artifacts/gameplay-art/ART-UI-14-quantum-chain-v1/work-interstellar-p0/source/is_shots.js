// ART-UI-14 work-interstellar-p0 (Claude, MAIN495 item 4): adapter checks under node, page checks in headless Edge, and the new images
// (4 states x 720 / 1080). Old quantum images are referenced by path / SHA in the README, not re-rendered.
// Usage: node is_shots.js <playwright-core dir> <edge exe> <work dir> <source dir>
const [PW, EDGE, W, SRC] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const { adaptInterstellar: adapt } = require(path.join(SRC, 'adapter.js')); const FX = JSON.parse(fs.readFileSync(path.join(SRC, 'fixture.json'), 'utf8')).states;
const res = {}; const errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
const A = k => adapt(FX[k].input);
let a;
a = A('no_core'); check('A no_core: docked rows from the previews; 工业港 shows 需安装跃迁核心。, 启航 disabled; local row kept', a.surface === 'docked' && a.panel.rows[0].summary === '需安装跃迁核心。' && !a.panel.rows[0].enabled && a.actions.c && !a.actions.c.enabled && a.panel.rows.length === 2, a.panel);
a = A('ready'); check('A ready: summary / detail are the installed literals with the plan duration (28 s), 启航 enabled', a.panel.rows[0].summary === '跨星系跃迁 · 约 28秒' && a.panel.rows[0].detail === '准备、跃迁及退出约 28秒，离港与停靠另计。' && a.actions.c.enabled, a.panel.rows[0]);
a = A('align'); check('A align: 跃迁准备, real remaining 约 26 秒 labelled 剩余, distance —, X offered and enabled (cancel allowed while aligning)', a.instrument.mode === '跃迁准备' && a.instrument.readout === '约 26 秒' && a.instrument.timeLabel === '剩余' && a.instrument.distance === '—' && a.actions.x && a.actions.x.enabled, a.instrument);
a = A('crossing'); check('A crossing: 跨星系跃迁, 约 15 秒, no m/s, no X, no invented distance', a.instrument.mode === '跨星系跃迁' && a.instrument.readout === '约 15 秒' && !/m\/s/.test(JSON.stringify(a)) && a.actions.x === null && a.instrument.distance === '—', [a.instrument, a.actions]);
a = A('exit'); check('A exit: 跃迁退出 约 4 秒 (MAIN494 display value), no X', a.instrument.mode === '跃迁退出' && a.instrument.readout === '约 4 秒' && a.actions.x === null, a.instrument);
a = A('paused'); check('A paused: 暂停 hold chip, clock hidden (—), no progress, no countdown, C 继续 only because the game says 按 C 继续跃迁。', a.instrument.hold && a.instrument.readout === '—' && a.instrument.progress === -1 && a.actions.c && a.actions.c.caption === '继续' && a.hints[0] === '按 C 继续跃迁。', a);
a = A('industrial_return'); check('A industrial_return: only 寂静中继站 drawn and preselected (default silent_relay), 启明港 invisible, 启航 enabled', a.panel.rows.length === 1 && a.panel.rows[0].port === 'silent_relay' && a.panel.selected === 'silent_relay' && !a.panel.rows.some(r => r.name === '启明港') && a.actions.c.enabled, a.panel);
a = adapt({ snapshot: { Docked: false, ModeId: 'interstellar_crossing', Mode: '跨星系跃迁', DynamicVisible: true, Auto: true }, ui: { docked: false } });
check('A missing Eta / missing X guard: time hidden, X hidden, both listed as gaps (never zero)', a.instrument.readout === '—' && a.actions.x === null && a.gaps.length === 2, a);
a = adapt({ snapshot: { Docked: false, ModeId: 'manual', Mode: '手动', DynamicVisible: true, Speed: 47, Auto: false }, ui: { docked: false, showBrake: true, canStop: true } });
check('A local manual flight unchanged: installed speed readout 47 m/s, label 航速', a.instrument.readout === '47 m/s' && a.instrument.timeLabel === '航速', a.instrument);
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(path.join(W, 'interstellar-sample.html')).href; const shots = [];
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?shot=1'); await pg.waitForFunction(() => window.__render);
    for (const k of Object.keys(FX)) {
      await pg.evaluate(k => window.__render(k), k); const t = await pg.evaluate(() => ({ inst: document.getElementById('inst').innerText, panel: document.getElementById('panel').innerText, x: !!document.querySelector('[data-act=x]'), rows: [...document.querySelectorAll('.row')].map(r => r.dataset.port) }));
      if (w === 1920) {
        if (['align', 'crossing', 'exit', 'paused'].includes(k)) check('B ' + k + ' page: no m/s, no 0 m on the instrument', !/m\/s/.test(t.inst) && !/\b0 m\b/.test(t.inst), t.inst);
        if (k === 'crossing' || k === 'exit') check('B ' + k + ' page: no 制动 · X button', !t.x, t.panel);
        if (k === 'align') check('B align page: 制动 · X present', t.x, t.panel);
        if (k === 'paused') check('B paused page: 暂停, — and 按 C 继续跃迁。 with 继续 · C', /暂停/.test(t.inst) && /—/.test(t.inst) && /按 C 继续跃迁。/.test(t.panel) && /继续 · C/.test(t.panel), t);
        if (k === 'industrial_return') check('B industrial_return page: rows = [silent_relay] only, no 启明港', JSON.stringify(t.rows) === '["silent_relay"]' && !/启明港/.test(t.panel), t);
        if (k === 'no_core') check('B no_core page: 需安装跃迁核心。 shown, 启航 · C disabled', /需安装跃迁核心。/.test(t.panel) && await pg.evaluate(() => document.querySelector('[data-act=c]').classList.contains('dis')), t.panel);
      }
      if (['no_core', 'crossing', 'paused', 'industrial_return'].includes(k)) {
        const dir = path.join(W, 'frames', String(h)); fs.mkdirSync(dir, { recursive: true }); const f = path.join(dir, 'interstellar-' + k.replace('_', '-') + '.png'); await pg.screenshot({ path: f }); shots.push(path.relative(W, f).split(path.sep).join('/'));
      }
    }
    await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots };
  fs.writeFileSync(path.join(W, 'interstellar-check.json'), JSON.stringify(out, null, 1)); console.log('IS_SHOTS', out.passed + '/' + out.total, shots.length, 'frames', errors.join('\n'));
  process.exit(errors.length ? 1 : 0);
})();

// ART-UI-16 module manufacturing staging-p2 (Claude): only the changed branch, the display adapter over the engineering panel snapshot.
//   A  panel-adapter.js under node on the eight native snapshots and on a few probe inputs (probes never reach a picture)
//   B  the page under headless Edge: replay of the recorded snapshots by real clicks, retry by the same button without a count, preview kept
// The 77 flow checks of staging-p0 and the 34 preview checks of staging-p1 are not repeated.
// Usage: node mf_shots.js <playwright-core dir> <edge exe> <manufacturing-sample.html> <out dir> <panel-adapter.js> <manufacturing.json>
const [PW, EDGE, HTML, OUT, ADAPTER, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adapt } = require(ADAPTER);
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const res = {}; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b), S = n => D.snapshots[n].view, hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const nums = o => (JSON.stringify(o).match(/\d+/g) || []);
(async () => {
  // ---------------- A: the adapter on the native snapshots
  const want = {
    browse: { state: '', midRows: [['自营工程配件', '4 U']], rows: [['自备配件', '4 U'], ['制造费', '150 CR']], cause: '', primary: ['module:quote', '查看价格', true], secondary: null },
    quote: { state: '', midRows: [['自营工程配件', '4 U']], rows: [['自备配件', '4 U'], ['制造费', '150 CR'], ['付款后余额', '9050 CR']], cause: '', primary: ['module:confirm', '确认制造', true], secondary: 'module:cancel' },
    'start-failed': { state: '', midRows: [['自营工程配件', '4 U']], rows: [['自备配件', '4 U'], ['制造费', '150 CR'], ['付款后余额', '9050 CR']], cause: '保存失败，本次操作未生效。', primary: ['module:confirm', '重试制造', true], secondary: 'module:cancel' },
    unloading: { state: '还需完成 2 段航程', midRows: [], rows: [], cause: '搬运车归位后可操作。', primary: ['module:install', '安装组件', false], secondary: null },
    away: { state: '还需完成 1 段航程', midRows: [], rows: [], cause: '请回启明港安装。', primary: ['module:install', '安装组件', false], secondary: null },
    ready: { state: '已完工', midRows: [], rows: [], cause: '', primary: ['module:install', '安装组件', true], secondary: null },
    'fit-failed': { state: '已完工', midRows: [], rows: [], cause: '保存失败，本次操作未生效。', primary: ['module:install', '重试安装', true], secondary: null },
    owned: { state: '已拥有', midRows: [], rows: [], cause: '', primary: ['module:profile', '查看船舶专长', true], secondary: null } };
  for (const [n, w] of Object.entries(want)) { const a = adapt(S(n)); check('A ' + n + '.json: state, rows, cause and the one action are the snapshot\'s own values', a.state === w.state && eq(a.midRows, w.midRows) && eq(a.rows, w.rows) && a.cause === w.cause && eq([a.primary.action, a.primary.caption, a.primary.enabled], w.primary) && (a.secondary ? a.secondary.action : null) === w.secondary, a);
    const V = S(n); if (V.action) check('A ' + n + ': action, caption and enabled are passed through unchanged', a.primary.action === V.action && a.primary.caption === V.caption && a.primary.enabled === V.canAct); }
  let bad = []; for (const n of Object.keys(want)) { const inp = new Set(nums(S(n))), a = adapt(S(n)); for (const x of nums([a.state, a.midRows, a.rows, a.cause, a.note])) if (!inp.has(x)) bad.push([n, x]); }
  check('A no number is made: every digit the adapter prints for the eight snapshots is a number of that snapshot', bad.length === 0, bad);
  check('A the term is the engineering page\'s sentence, not a number worked out from arrivals; it shows only before an order', adapt(S('browse')).note === '完成两段航程后，回启明港空舱安装。' && adapt(Object.assign({}, S('browse'), { arrivals: 9 })).note === adapt(S('browse')).note && adapt(S('ready')).note === '' && adapt(S('owned')).note === '');
  // probes: synthetic inputs, never drawn
  let p = Object.assign({}, S('quote')); delete p.afterCredits; check('A probe: a quote without afterCredits shows no balance row (it is not worked out from anything)', !adapt(p).rows.some(r => r[0] === '付款后余额'), adapt(p).rows);
  p = Object.assign({}, S('browse')); delete p.fee; delete p.inputUnits; delete p.parts; check('A probe: missing fee, inputUnits and parts give no rows at all', adapt(p).rows.length === 0 && adapt(p).midRows.length === 0);
  check('A probe: values are printed as given (remaining 7, fee 999, afterCredits -5)', adapt(Object.assign({}, S('away'), { remaining: 7 })).state === '还需完成 7 段航程' && adapt(Object.assign({}, S('quote'), { fee: 999, afterCredits: -5 })).rows.map(r => r[1]).join('|') === '4 U|999 CR|-5 CR');
  check('A probe: an unknown caption, action and reason pass through', eq((a => [a.primary.action, a.primary.caption, a.cause])(adapt(Object.assign({}, S('browse'), { action: 'x:y', caption: 'ABC', reason: 'XYZ', canAct: false }))), ['x:y', 'ABC', 'XYZ']));
  check('A probe: the feedback of a refused action comes before the reason', adapt(Object.assign({}, S('ready'), { feedback: 'F', reason: 'R' })).cause === 'F' && adapt(Object.assign({}, S('ready'), { feedback: '', reason: 'R' })).cause === 'R');
  check('A probe: working with reason 组件制造中。 shows no second sentence (as the engineering page); the same reason when finished is shown', adapt(Object.assign({}, S('unloading'), { reason: '组件制造中。' })).cause === '' && adapt(Object.assign({}, S('ready'), { reason: '组件制造中。', canAct: false })).cause === '组件制造中。');
  check('A probe: read-only and missing-parts reasons, as the controller words them, land beside a disabled action', (a => a.cause === '只读存档无法制造或安装。' && !a.primary.enabled)(adapt(Object.assign({}, S('browse'), { reason: '只读存档无法制造或安装。', canAct: false }))) && (a => a.cause === '需要自备 4 U 工程配件。' && !a.primary.enabled && !a.rows.some(r => r[0] === '付款后余额'))(adapt(Object.assign({}, S('browse'), { parts: 3, reason: '需要自备 4 U 工程配件。', canAct: false }))));
  const f1 = JSON.stringify(adapt(S('start-failed'))); check('A no retry count: the adapter is stateless, the failed snapshot gives the same output the first, second and tenth time', Array.from({ length: 10 }, () => JSON.stringify(adapt(S('start-failed')))).every(x => x === f1) && adapt.length === 1);
  check('A empty or null input does not throw and offers nothing', adapt(null).primary === null && adapt({}).primary === null && adapt({}).rows.length === 0);
  // ---------------- B: the page
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  for (const r of [1080, 720]) {
    const t = 'B r' + r + ' ', u = r / 1080, dir = mk(path.join(OUT, 'frames', String(r))); const pg = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 }, deviceScaleFactor: 1 });
    pg.on('pageerror', e => errors.push(String(e))); pg.on('console', m => { if (m.type() === 'error') errors.push(m.text()); }); await pg.goto(`${base}?r=${r}&card=1`); await pg.waitForFunction(() => window.__ready);
    const St = () => pg.evaluate(() => __state()), set = o => pg.evaluate(o => __set(o), o), click = async s => { const b = s.buttons.find(x => x.pri) || s.buttons[0]; await pg.mouse.click(b.rect.x + b.rect.w / 2, b.rect.y + b.rect.h / 2); return St(); };
    const tidy = s => s.buttons.every(b => b.rect.y >= s.preview.stage.y + s.preview.stage.h && b.rect.y + b.rect.h <= s.right.y + s.right.h && !hit(b.rect, s.preview.stage)) && s.buttons.filter(b => b.pri).length <= 1 && (s.cause.length === 0 || s.causeAboveButton === true) && !s.overflow && s.minFontPx >= 13.9 && !s.toast && Math.abs(s.preview.stage.w - 512 * u) < 1.5 && Math.abs(s.preview.stage.h - 384 * u) < 1.5 && !/候选|合成|样板|快照|示意/.test(s.text);
    let s = await St(); check(t + 'browse: heading 冷链组件, rows and 查看价格 from browse.json; preview area as frozen; tidy', s.cur === 'browse' && s.heading === '冷链组件' && eq(s.rows, [['自备配件', '4 U'], ['制造费', '150 CR']]) && eq(s.midRows, [['自营工程配件', '4 U']]) && eq(s.buttons.map(b => [b.t, b.en]), [['查看价格', true]]) && tidy(s), [s.rows, s.buttons]);
    s = await click(s); check(t + 'click 查看价格 -> quote.json: 付款后余额 9050 CR as given, 确认制造 and 取消报价', s.cur === 'quote' && s.rows[2][1] === '9050 CR' && eq(s.buttons.map(b => b.t), ['确认制造', '取消报价']) && tidy(s), s.rows);
    const cb = s.buttons[1]; await pg.mouse.click(cb.rect.x + 30, cb.rect.y + cb.rect.h / 2); s = await St(); check(t + '取消报价 -> browse.json, nothing submitted', s.cur === 'browse' && s.submits.length === 0);
    s = await click(s); await set({ failNext: true }); s = await St(); s = await click(s);
    check(t + 'save refused -> start-failed.json: the failure sentence sits directly above the same button, now 重试制造; no toast; 取消报价 still there', s.cur === 'start-failed' && eq(s.cause, ['保存失败，本次操作未生效。']) && eq(s.buttons.map(b => [b.t, b.en, b.pri]), [['重试制造', true, true], ['取消报价', true, false]]) && s.rows[2][1] === '9050 CR' && tidy(s), [s.cause, s.buttons]);
    await pg.screenshot({ path: path.join(dir, 'k01-start-failed-inline-retry.png') });
    for (let i = 0; i < 3; i++) { await set({ failNext: true }); s = await St(); s = await click(s); }
    check(t + 'refused three more times: still start-failed.json, the same enabled 重试制造, quote not closed; four submissions recorded, none successful', s.cur === 'start-failed' && s.buttons[0].t === '重试制造' && s.buttons[0].en && s.submits.length === 4 && s.submits.every(x => x.write === 'refused'), s.submits);
    const stage = s.preview.stage, cx = stage.x + stage.w / 2, cy = stage.y + stage.h / 2, y0 = s.preview.yaw; await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx + 100 * u, cy + 30 * u, { steps: 6 }); await pg.mouse.up(); await pg.mouse.wheel(0, -100); await pg.waitForTimeout(150); s = await St();
    check(t + 'preview kept: drag turns and the wheel zooms while the retry is pending; the snapshot on screen and the submissions do not change', s.preview.yaw !== y0 && s.preview.zoom > 1 && s.cur === 'start-failed' && s.submits.length === 4 && s.buttons[0].t === '重试制造');
    s = await click(s); check(t + 'retry accepted -> unloading.json: 还需完成 2 段航程, 搬运车归位后可操作。 above the disabled 安装组件', s.cur === 'unloading' && s.what === '还需完成 2 段航程' && eq(s.cause, ['搬运车归位后可操作。']) && eq(s.buttons.map(b => [b.t, b.en]), [['安装组件', false]]) && s.rows.length === 0 && s.midRows.length === 0 && tidy(s), [s.what, s.cause]);
    const b0 = s.buttons[0]; await pg.mouse.click(b0.rect.x + 30, b0.rect.y + b0.rect.h / 2); await pg.evaluate(() => __act('module:install')); await pg.evaluate(() => __key('Enter')); s = await St(); check(t + 'a disabled action submits nothing by click, script or Enter', s.cur === 'unloading' && s.submits.length === 5);
    await pg.evaluate(() => __step()); s = await St(); check(t + 'away.json: 还需完成 1 段航程, 请回启明港安装。, disabled', s.cur === 'away' && s.what === '还需完成 1 段航程' && eq(s.cause, ['请回启明港安装。']) && !s.buttons[0].en && tidy(s));
    await pg.evaluate(() => __step()); s = await St(); check(t + 'ready.json: 已完工, no cause, 安装组件 enabled', s.cur === 'ready' && s.what === '已完工' && s.cause.length === 0 && eq(s.buttons.map(b => [b.t, b.en, b.pri]), [['安装组件', true, true]]) && tidy(s));
    for (let i = 0; i < 2; i++) { await set({ failNext: true }); s = await St(); s = await click(s); }
    check(t + 'install refused twice -> fit-failed.json both times: sentence above the same button, 重试安装, still 已完工', s.cur === 'fit-failed' && s.what === '已完工' && eq(s.cause, ['保存失败，本次操作未生效。']) && eq(s.buttons.map(b => [b.t, b.en]), [['重试安装', true]]) && tidy(s), [s.cause, s.buttons]);
    s = await click(s); check(t + 'retry accepted -> owned.json: 已拥有 and 查看船舶专长; no cause, no rows', s.cur === 'owned' && s.what === '已拥有' && eq(s.buttons.map(b => b.t), ['查看船舶专长']) && s.cause.length === 0 && s.rows.length === 0 && tidy(s), s.buttons);
    check(t + 'submissions of the whole walk: 4 refused + 1 accepted order, 2 refused + 1 accepted install, each with the job id the snapshot gave', eq(s.submits.map(x => x.action.slice(7) + ':' + x.write), ['confirm:refused', 'confirm:refused', 'confirm:refused', 'confirm:refused', 'confirm:ok', 'install:refused', 'install:refused', 'install:ok']) && s.submits.slice(5).every(x => x.job === 1), s.submits);
    await set({ snap: 'fit-failed', modelMissing: true }); s = await St(); check(t + 'model missing: the area says so, 重试安装 still visible below it', s.preview.stageText === D.preview.missingText && s.buttons[0].t === '重试安装' && tidy(s));
    await pg.close();
  }
  await browser.close(); const tot = Object.keys(res).length, ok = Object.values(res).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'manufacturing-check.json'), JSON.stringify({ task: 'ART-UI-16 module manufacturing staging-p2 (display adapter over the engineering panel snapshot)', passed: ok, total: tot, errors, scope: 'only the changed branch: the adapter on the eight native snapshots and probe inputs (node), the replay page (headless Edge). Not repeated: 77 flow checks of staging-p0, 34 preview checks of staging-p1. Probes are synthetic inputs and appear in no picture. No Unreal, no GPU.', checks: res }, null, 1));
  console.log('MF_SHOTS p2', ok + '/' + tot, errors.length ? 'ERRORS\n' + errors.slice(0, 14).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

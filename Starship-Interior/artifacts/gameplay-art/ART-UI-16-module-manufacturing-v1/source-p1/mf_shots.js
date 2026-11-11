// ART-UI-16 module manufacturing staging-p1 (Claude, MAIN446): only the preview-area increment. The 77 flow checks of staging-p0 are not repeated;
// the flow is walked here only to reach the three button states and to prove the preview changes nothing in it.
// Usage: node mf_shots.js <playwright-core dir> <edge exe> <manufacturing-sample.html> <out dir> <manufacturing.json>
const [PW, EDGE, HTML, OUT, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const res = {}; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b), M = D.messages, hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  for (const r of [1080, 720]) {
    const t = 'r' + r + ' ', u = r / 1080, dir = mk(path.join(OUT, 'frames', String(r))); const pg = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 }, deviceScaleFactor: 1 });
    pg.on('pageerror', e => errors.push(String(e))); pg.on('console', m => { if (m.type() === 'error') errors.push(m.text()); }); await pg.goto(`${base}?r=${r}&card=1`); await pg.waitForFunction(() => window.__ready);
    const St = () => pg.evaluate(() => __state()), act = id => pg.evaluate(id => __act(id), id), tool = x => pg.evaluate(x => __tool(x), x), set = o => pg.evaluate(o => __set(o), o), wait = ms => pg.waitForTimeout(ms);
    // the buttons stay visible: inside the card and the panel, below the preview, never under it; one primary; the reason directly above
    const visible = s => s.buttons.length > 0 && s.buttons.every(b => b.rect.y >= s.preview.stage.y + s.preview.stage.h && b.rect.y + b.rect.h <= s.right.y + s.right.h && b.rect.x >= s.right.x && b.rect.x + b.rect.w <= s.right.x + s.right.w && !hit(b.rect, s.preview.stage)) && s.buttons.filter(b => b.pri).length <= 1 && (s.reason.length === 0 || s.reasonAboveButton === true) && !s.overflow && s.minFontPx >= 13.9 && !/候选|合成|样板|隔离|示意/.test(s.text);
    const stage = s => Math.abs(s.preview.stage.w - 512 * u) < 1.5 && Math.abs(s.preview.stage.h - 384 * u) < 1.5 && s.preview.stage.x >= s.right.x && s.preview.stage.x + s.preview.stage.w <= s.right.x + s.right.w;
    let s = await St(); const s0 = JSON.stringify(s.saved);
    check(t + 'browse: a 512 x 384 unit preview area inside the detail panel, the model drawn in it (more than 8% of the area inked), a short hint under it, 查看制造报价 visible below', stage(s) && s.preview.ink > 0.08 && s.preview.hint === D.preview.hint && visible(s) && s.buttons[0].t === '查看制造报价' && eq(s.rows.map(x => x[0]), ['自备配件', '制造费', '工期']), [s.preview, s.buttons]);
    // real pointer input on the preview
    const box = s.preview.stage, cx = box.x + box.w / 2, cy = box.y + box.h / 2, d0 = s.preview.draws;
    await pg.mouse.move(cx, cy); await pg.mouse.down(); for (let i = 1; i <= 30; i++) await pg.mouse.move(cx + i * 4 * u, cy); await pg.mouse.up(); await wait(120); let a = await St();
    check(t + 'left drag turns the model: yaw moved by about 48 degrees, pitch unchanged; nothing of the page state changed and nothing was written', Math.abs((((a.preview.yaw - s.preview.yaw) % 360) + 360) % 360 - 48) < 3 && a.preview.pitch === s.preview.pitch && JSON.stringify(a.saved) === s0 && a.writes === 0 && !a.ui.armed, [s.preview.yaw, a.preview.yaw]);
    check(t + 'redraw on change only and at most 20 a second: 30 moves made no more than ' + 'a handful of draws', a.preview.draws - d0 >= 1 && a.preview.draws - d0 <= 12, a.preview.draws - d0);
    await wait(250); const idle = (await St()).preview.draws; await wait(400); check(t + 'no continuous drawing: the draw count stands still while nothing moves', (await St()).preview.draws === idle);
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx, cy + 600 * u, { steps: 12 }); await pg.mouse.up(); await wait(120); a = await St(); const top = a.preview.pitch;
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx, cy - 1200 * u, { steps: 12 }); await pg.mouse.up(); await wait(120); a = await St();
    check(t + 'pitch is clamped to -70 .. 70', top === 70 && a.preview.pitch === -70, [top, a.preview.pitch]);
    await pg.mouse.move(cx, cy); for (let i = 0; i < 30; i++) await pg.mouse.wheel(0, -100); await wait(120); const zin = (await St()).preview.zoom; for (let i = 0; i < 60; i++) await pg.mouse.wheel(0, 100); await wait(120); const zout = (await St()).preview.zoom;
    check(t + 'the wheel over the preview zooms, clamped to 0.7 .. 2.5', Math.abs(zin - 2.5) < 1e-9 && Math.abs(zout - 0.7) < 1e-9, [zin, zout]);
    await pg.mouse.move(s.buttons[0].rect.x + 40, s.buttons[0].rect.y - 120 * u); for (let i = 0; i < 5; i++) await pg.mouse.wheel(0, -100); await wait(80); check(t + 'the wheel outside the preview does nothing to it (no global input)', (await St()).preview.zoom === zout);
    await pg.mouse.move(cx + 60 * u, cy); await pg.mouse.down({ button: 'right' }); await pg.mouse.move(cx + 200 * u, cy, { steps: 5 }); await pg.mouse.up({ button: 'right' }); await wait(80); const afterRight = await St();
    check(t + 'a right drag does not turn it', afterRight.preview.yaw === a.preview.yaw);
    await set({ pv: { yaw: 35, pitch: 20, zoom: 1 } });
    // the three button states the dispatch names: quote, failed write with retry, install
    await act('m:quote'); s = await St(); check(t + 'quote: 确认制造 and 取消报价 visible below the preview, four rows beside it', visible(s) && stage(s) && eq(s.buttons.map(b => b.t), ['确认制造', '取消报价']) && s.rows.length === 4 && s.rows[3][1] === '9,050 CR' && s.preview.ink > 0.08, [s.buttons, s.rows]);
    await pg.screenshot({ path: path.join(dir, 'k01-quote-with-preview.png') });
    await set({ failNext: true }); await act('m:confirm'); s = await St(); const pvBefore = [s.preview.yaw, s.preview.pitch, s.preview.zoom];
    check(t + 'refused write: the message on top, 重试制造 and 取消报价 visible below the preview, nothing saved changed', s.toast && s.toast.bad && s.toast.t === M.writeFailure && visible(s) && stage(s) && eq(s.buttons.map(b => [b.t, b.en]), [['重试制造', true], ['取消报价', true]]) && JSON.stringify(s.saved) === s0, [s.toast, s.buttons]);
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx - 150 * u, cy + 40 * u, { steps: 8 }); await pg.mouse.up(); await pg.mouse.wheel(0, -100); await wait(150); s = await St();
    check(t + 'turning and zooming while a retry is pending keeps the retry, the quote, the message and the saved state', s.ui.armed && s.ui.retry === 'start' && s.toast.t === M.writeFailure && s.buttons[0].t === '重试制造' && JSON.stringify(s.saved) === s0 && s.writes === 0 && s.preview.yaw !== pvBefore[0] && s.preview.zoom > 1, [s.ui, s.preview.yaw]);
    await pg.screenshot({ path: path.join(dir, 'k02-retry-with-preview.png') });
    await act('m:confirm'); s = await St(); check(t + 'the retry then succeeds once; the view kept its angle through the page rebuild', s.saved.credits === 9050 && s.writes === 1 && s.status.active && Math.abs(s.preview.zoom - 1.1) < 1e-9 && visible(s) && stage(s) && s.what === '冷链组件 · 制造中 · 还需完成 2 段航程', [s.what, s.preview.zoom]);
    await set({ env: { busy: false } }); await tool('arrive:relay'); s = await St(); check(t + 'away: preview and the disabled 安装冷链组件 with its reason both visible', visible(s) && stage(s) && s.reason[0] === M.status[0] && !s.buttons[0].en && s.preview.ink > 0.08, [s.reason, s.buttons]);
    await tool('arrive:haven'); s = await St(); check(t + 'install: 已完工, 安装冷链组件 enabled and visible below the preview', visible(s) && stage(s) && s.what === '冷链组件 · 已完工' && eq(s.buttons.map(b => [b.t, b.en, b.pri]), [['安装冷链组件', true, true]]), [s.what, s.buttons]);
    await set({ pv: { yaw: 215, pitch: 24, zoom: 1.25 } }); await pg.screenshot({ path: path.join(dir, 'k03-install-with-preview.png') });
    await set({ failNext: true }); await act('m:install'); s = await St(); check(t + 'refused install: 重试安装 visible below the preview, job kept', visible(s) && s.buttons[0].t === '重试安装' && s.status.active && s.toast.bad, s.buttons);
    await set({ modelMissing: true }); s = await St(); check(t + 'model missing: the area says 「模型暂不可用」, no drawing, no hint; 重试安装 still there and working', s.preview.stageText === D.preview.missingText && s.preview.canvas === null && s.preview.hint === '' && stage(s) && visible(s) && s.buttons[0].t === '重试安装', s.preview);
    await act('m:install'); s = await St(); check(t + 'install completes without a model: 已拥有 and 前往配置切换; 9,050 CR', s.owned && s.saved.credits === 9050 && s.what === '冷链组件 · 已拥有' && s.buttons[0].t === '前往配置切换' && visible(s), [s.what, s.buttons]);
    await pg.close();
  }
  await browser.close(); const tot = Object.keys(res).length, ok = Object.values(res).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'manufacturing-check.json'), JSON.stringify({ task: 'ART-UI-16 module manufacturing staging-p1 (MAIN446 preview area)', passed: ok, total: tot, errors, scope: 'only the preview area: its size and place, pointer input and clamps, redraw on change, no effect on the flow, the three button states, the missing-model case. The 77 flow checks of staging-p0 are not repeated. Headless Edge; no Unreal, no GPU; the drawing is an author software drawing, not the engine preview.', checks: res }, null, 1));
  console.log('MF_SHOTS p1', ok + '/' + tot, errors.length ? 'ERRORS\n' + errors.slice(0, 14).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

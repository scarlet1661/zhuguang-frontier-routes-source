// ART-UI-18 NPC haul source-p0 (Claude, MAIN507): checks on the eight native panel frames + three key frames per tier.
// Usage: node hp_shots.js <playwright-core dir> <edge exe> <haul-sample.html> <out dir> <hp_adapter.js> <haul-p0.json>
const [PW, EDGE, HTML, OUT, ADAPTER, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adaptHaul } = require(ADAPTER);
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const F = D.frames, N = D.names; const res = {}, errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const J = JSON.stringify, A = (n, ui) => adaptHaul(F[n], N, ui || {}), rows = m => m.items.filter(Array.isArray), lines = m => m.items.filter(r => !Array.isArray(r)).map(r => r.line), cap = m => m.buttons.map(b => b.caption);
const R = '启明港 → 远望站 → 启明港', lt = (m, id) => (m.list.find(s => s.id === id) || {}).text;      // the list is sorted by ship id, as Ids.Sort() in the source
let bad = D.order.filter(n => (J(rows(A(n)).map(r => r[1])).match(/\d+/g) || []).filter(x => x !== '2' && x !== '1').some(x => !new Set(J(F[n].panel).match(/\d+/g)).has(x)));
check('A1 every amount / count on the card is a panel field (nothing computed)', bad.length === 0, bad);
let m = A('idle');
check('A2 select (idle): 雪鸮 C-03 selected, list 红隼 K-01 当前驾驶 / 雪鸮 C-03; 停靠 启明港, 船况 推进系统完好, route line, 委托货运 8 U; no money; 查看代运报价 primary + 换船',
  J(m.list.map(s => s.text)) === J(['雪鸮 C-03', '红隼 K-01  当前驾驶']) && J(rows(m)) === J([['停靠', '启明港'], ['船况', '推进系统完好'], ['委托货运', '8 U']]) && J(lines(m)) === J([R]) && !/CR/.test(J(m.items)) && J(cap(m)) === J(['查看代运报价', '换船']) && m.buttons[0].primary && m.buttons[0].enabled, m);
m = A('quote');
check('A3 confirm dispatch: route, 派遣费 150 CR, 预计净收入 500 CR, 付款后余额 912 CR, 完成 2 段航程后返港；期间不能驾驶这艘船。, 确认派遣 + 取消',
  J(rows(m)) === J([['派遣费', '150 CR'], ['预计净收入', '500 CR'], ['付款后余额', '912 CR']]) && J(lines(m)) === J([R, '完成 2 段航程后返港；期间不能驾驶这艘船。']) && J(cap(m)) === J(['确认派遣', '取消']) && m.buttons[0].enabled && !m.cause, m);
const r = A('dispatch-refused');
check('A4 refused dispatch: the same quote card, 派遣未保存，余额和船队未变。 above 重试 (same place, no cap); panel credits still 1062, no job',
  J(r.items) === J(m.items) && r.cause === '派遣未保存，余额和船队未变。' && J(cap(r)) === J(['重试', '取消']) && r.buttons[0].enabled && F['dispatch-refused'].panel.credits === 1062 && !F['dispatch-refused'].panel.haul.active, r);
const o = A('outbound'), t = A('returning');
check('A5 in transit: list 雪鸮 C-03 代运中; 运输中 + 返港还需 2 段航程, then 返航中 + 1 段航程; route; no money, no action', lt(o, 'commissioned-1') === '雪鸮 C-03  代运中' && o.status === '运输中' && J(rows(o)) === J([['返港还需', '2 段航程']]) && t.status === '返航中' && J(rows(t)) === J([['返港还需', '1 段航程']]) && !o.buttons.length && !t.buttons.length && J(lines(o)) === J([R]) && !/CR/.test(J(o.items) + J(t.items)), [o, t]);
m = A('ready'); check('A6 back, awaiting settlement: list 待结算; 已返港，待结算, 停靠 启明港, 返港报酬 650 CR, 结算代运', lt(m, 'commissioned-1') === '雪鸮 C-03  待结算' && m.status === '已返港，待结算' && rows(m)[0][1] === '启明港' && J(rows(m)[1]) === J(['返港报酬', '650 CR']) && J(cap(m)) === J(['结算代运']) && m.buttons[0].enabled, m);
m = A('collect-refused'); check('A7 refused settlement: 本次实收 650 CR, 结算未保存，报酬仍待领取。 above 重试, 取消', J(rows(m)) === J([['本次实收', '650 CR']]) && m.cause === '结算未保存，报酬仍待领取。' && J(cap(m)) === J(['重试', '取消']), m);
m = A('settled'); check('A8 settled: only the realised amount 上趟代运实收 650 CR (latest.delta), no 预计净收入 / 500; ship idle again', J(rows(m)) === J([['停靠', '启明港'], ['船况', '推进系统完好'], ['上趟代运实收', '650 CR']]) && !/500/.test(J(m.items)) && lt(m, 'commissioned-1') === '雪鸮 C-03' && J(cap(m)) === J(['查看代运报价', '换船']), m);
m = A('outbound', { selected: 'legacy-kestrel-0001' }); check('A9 the current ship: 红隼 K-01, 当前驾驶, 停靠 from the state dock, no haul action (it can never be dispatched)', m.heading === '红隼 K-01' && m.status === '当前驾驶' && J(rows(m)) === J([['停靠', '启明港']]) && !m.buttons.length, m);
const pr = JSON.parse(J(F['idle'])); pr.panel.fleet.ships['commissioned-1'].condition.ship_drive.port_drive = { capacity: 0.5, breached: false, patched: true }; m = adaptHaul(pr, N, {});
check('A10 condition words (probe input, never a picture): a patched port drive at 50% reads 左推进机组 临修后可用推力 50% instead of 推进系统完好', J(rows(m)[1]) === J(['左推进机组', '临修后可用推力 50%']) && !J(rows(m)).includes('推进系统完好'), rows(m));
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(HTML).href; const shots = {};
  const KEY = [['quote', 'haul-01-confirm-dispatch.png'], ['dispatch-refused', 'haul-02-dispatch-retry.png'], ['settled', 'haul-03-settled.png']];
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const T = h + 'p '; const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?card=1&r=' + h); await pg.waitForFunction(() => window.__ready);
    const S = () => pg.evaluate(() => window.__state()), set = o => pg.evaluate(o => window.__set(o), o); const lay = [], mism = [];
    for (const n of D.order) { await set({ frame: n, selected: null }); const s = await S(), mm = s.model;
      if (s.overflow || s.minFontPx < (h === 720 ? 13 : 19.5)) lay.push([n, s.minFontPx]);
      if (J(s.rows) !== J(rows(mm)) || J(s.lines) !== J(lines(mm)) || J(s.buttons.map(b => b.t)) !== J(cap(mm)) || (mm.cause && !s.causeAboveButton)) mism.push(n); }
    check(T + 'B1 every frame: rows / lines / buttons exactly as the adapter, the cause right above the first button, no overflow, smallest type ok', lay.length === 0 && mism.length === 0, { lay, mism });
    await set({ frame: 'idle', selected: null }); await pg.click('#card .list .o[data-ship="legacy-kestrel-0001"]'); let s = await S();
    check(T + 'B2 clicking a ship row selects it (page state); the current ship shows 当前驾驶 and no haul action', s.ui.selected === 'legacy-kestrel-0001' && s.what === '当前驾驶' && s.buttons.length === 0, s);
    await set({ frame: 'quote', selected: null }); await pg.click('#card .act.pri'); s = await S(); check(T + 'B3 a card click only logs (no simulated write or payment)', s.cur === 'quote' && s.log.length === 1 && J(s.rows) === J(rows(A('quote'))), s.log);
    for (const [n, f] of KEY) { await set({ frame: n, selected: null }); const p = path.join(OUT, 'frames', String(h), f); fs.mkdirSync(path.dirname(p), { recursive: true }); await pg.locator('#card').screenshot({ path: p }); (shots[h] = shots[h] || []).push(path.relative(OUT, p).split(path.sep).join('/')); }
    await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots, keyFrames: KEY, gaps: Object.fromEntries(D.order.map(n => [n, A(n).gaps])) };
  fs.writeFileSync(path.join(OUT, 'haul-check.json'), JSON.stringify(out, null, 1)); console.log('HP_SHOTS', out.passed + '/' + out.total, errors.join('\n')); process.exit(errors.length ? 1 : 0);
})();

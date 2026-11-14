// ART-UI-17 supply agreement source-p1 (Claude, MAIN505): checks of the CHANGED branches only (binding to native frames, refused accept / refused
// delivery, completion) + three key frames per tier. The P0 flow checks are not repeated.
// Usage: node sa1_shots.js <playwright-core dir> <edge exe> <supply-sample.html> <out dir> <sa_adapter.js> <supply-p1.json>
const [PW, EDGE, HTML, OUT, ADAPTER, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adaptSupply } = require(ADAPTER);
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const F = D.frames, N = D.names; const res = {}, errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const A = (n, ui) => adaptSupply(F[n], N, ui || {}), rows = m => Object.fromEntries(m.rows), J = JSON.stringify;
const fieldNumbers = f => new Set((J(f.offer) + J(f.business ? f.business.latest : {})).match(/\d+/g));
const cardNumbers = m => (m.rows.map(r => r[1]).join(' ').match(/\d+/g) || []).filter(x => !['1', '2', '3'].includes(x));
// ---------------- A: adapter on the recorded frames
let bad = D.order.filter(n => cardNumbers(A(n)).some(x => !fieldNumbers(F[n]).has(x)));
check('A1 every amount / quantity on the card is a field of its frame (nothing computed, nothing summed)', bad.length === 0, bad);
let m = A('browse-batch1'); check('A2 batch 1 terms (initial-offers.json): 第 1 / 3 批, 8 U, 北辰补给站 → 砾环采掘点 from the catalog, 本批净收入上限 1685 CR, 完成三批奖励 450 CR, 接取委托 enabled', J(m.rows) === J([['供货批次', '第 1 / 3 批'], ['货量', '8 U'], ['路线', '北辰补给站 → 砾环采掘点'], ['本批净收入上限', '1685 CR'], ['完成三批奖励', '450 CR']]) && m.primary.caption === '接取委托' && m.primary.enabled && m.gaps.length === 0, m);
m = A('browse-batch1', { failedAccept: true }); check('A3 refused accept: the same frame (native: refusal leaves state unchanged) with 重试接单 and 接单未保存，委托未生效。', m.primary.caption === '重试接单' && m.cause === '接单未保存，委托未生效。' && J(m.rows) === J(A('browse-batch1').rows), m);
const arrived = ['first-arrived', 'final-arrived', 'final-refused'].map(n => A(n));
check('A4 arrived (batches 1 and 3) and refused final delivery: 已接单 + 查看交付   F1 only - no payment control on F2 (交付并卸货 / 重试交付 live on F1)', arrived.every(x => x.status === '已接单' && x.primary.action === 'order:delivery' && x.primary.caption === '查看交付   F1' && !/交付并卸货|重试交付/.test(J(x))), arrived.map(x => x.primary));
check('A5 refused final delivery shows exactly the arrived card: reward still inside the unpaid 本批净收入上限 2135 (其中履约奖励 450), no 本批实收', J(A('final-refused')) === J(A('final-arrived')) && rows(A('final-refused'))['本批净收入上限'] === '2135 CR' && rows(A('final-refused'))['其中履约奖励'] === '450 CR' && !('本批实收' in rows(A('final-refused'))));
m = A('first-settled'); check('A6 batch 1 settled: 已结算净收入 1685 CR, reward still 完成三批奖励 450 CR (rewardPaid false), 查看新订单', rows(m)['已结算净收入'] === '1685 CR' && rows(m)['完成三批奖励'] === '450 CR' && m.primary.caption === '查看新订单', m);
m = A('final-offer-state'); check('A7 batch 3 terms at 北辰补给站: 第 3 / 3 批, 本批净收入上限 2135 CR with 其中履约奖励 450 CR (invoice.completion_bonus), 接取委托 enabled', rows(m)['供货批次'] === '第 3 / 3 批' && rows(m)['本批净收入上限'] === '2135 CR' && rows(m)['其中履约奖励'] === '450 CR' && m.primary.enabled && m.dock === '北辰补给站', m);
m = A('final-settled'); check('A8 completion: 三批已完成, 本批实收 2135 CR and 其中履约奖励 450 CR from the committed receipt BR-004 (business.latest); 450 once, no 2585 total; 查看新订单', m.status === '三批已完成' && J(m.rows) === J([['本批实收', '2135 CR'], ['其中履约奖励', '450 CR']]) && (J(m).match(/450/g) || []).length === 1 && !/2585/.test(J(m)) && m.primary.caption === '查看新订单' && F['final-settled'].business.latest.id === 'BR-004', m);
m = A('completed-at-origin'); check('A9 completed agreement back at 北辰补给站: no accept although frame.canAccept is true (offer.acceptable false decides), result rows only', !m.primary && m.status === '三批已完成' && F['completed-at-origin'].canAccept === true && F['completed-at-origin'].offer.acceptable === false && rows(m)['本批实收'] === '2135 CR', m);
check('A10 no field gaps on any recorded frame', D.order.every(n => A(n).gaps.length === 0), D.order.map(n => [n, A(n).gaps]));
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(HTML).href; const shots = {};
  const KEY = [['final-offer-state', 'supply-p1-01-final-terms.png'], ['final-refused', 'supply-p1-02-final-refused.png'], ['final-settled', 'supply-p1-03-completed.png']];
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const T = h + 'p '; const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?card=1&r=' + h); await pg.waitForFunction(() => window.__ready);
    const S = () => pg.evaluate(() => window.__state()), set = o => pg.evaluate(o => window.__set(o), o); const lay = []; let mism = [];
    for (const n of D.order) { await set({ frame: n, failedAccept: false }); const s = await S(); if (s.overflow || s.minFontPx < (h === 720 ? 13.5 : 20) || s.buttons.length > 1) lay.push(n); if (J(s.rows) !== J(s.model.rows) || s.heading !== '矿带长期供货') mism.push(n); }
    check(T + 'B1 every frame: the card shows exactly the adapter rows, heading 矿带长期供货, no overflow, smallest type ok, at most one button', lay.length === 0 && mism.length === 0, { lay, mism });
    await set({ frame: 'browse-batch1', failedAccept: true }); let s = await S();
    check(T + 'B2 refused accept on the page: 重试接单 with the cause right above it', s.buttons[0].t === '重试接单' && s.cause[0] === '接单未保存，委托未生效。' && s.causeAboveButton, s);
    await pg.click('#card .act'); const s2 = await S(); check(T + 'B3 a card click only logs (no simulated write or payment): same frame, same rows', s2.cur === 'browse-batch1' && J(s2.rows) === J(s.rows) && s2.log.length === 1, s2.log);
    await set({ frame: 'final-settled', failedAccept: false }); const k0 = J((await S()).rows); for (const k of ['Enter', 'Escape', 'r', ' ']) await pg.keyboard.press(k); s = await S();
    check(T + 'B4 no keys, no timer words', J(s.rows) === k0 && s.cur === 'final-settled' && !/倒计时|剩余|自动|离线|秒|分钟|小时/.test(s.text));
    for (const [n, f] of KEY) { await set({ frame: n, failedAccept: false }); const p = path.join(OUT, 'frames', String(h), f); fs.mkdirSync(path.dirname(p), { recursive: true }); await pg.locator('#card').screenshot({ path: p }); (shots[h] = shots[h] || []).push(path.relative(OUT, p).split(path.sep).join('/')); }
    await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots, keyFrames: KEY };
  fs.writeFileSync(path.join(OUT, 'supply-p1-check.json'), JSON.stringify(out, null, 1)); console.log('SA1_SHOTS', out.passed + '/' + out.total, errors.join('\n')); process.exit(errors.length ? 1 : 0);
})();

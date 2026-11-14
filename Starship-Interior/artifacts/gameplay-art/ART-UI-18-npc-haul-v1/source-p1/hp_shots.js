// ART-UI-18 NPC haul source-p1 (Claude, MAIN508 receipt): checks of the CHANGED screens only + three key frames per tier (browse, confirm,
// refused settlement). Unchanged P0 branches (transit layout, current ship, row selection, click-only-logs) are not re-run (P0 16/16).
// Usage: node hp_shots.js <playwright-core dir> <edge exe> <haul-sample.html> <out dir> <hp_adapter.js> <haul-p1.json>
const [PW, EDGE, HTML, OUT, ADAPTER, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adaptHaul } = require(ADAPTER);
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const F = D.frames, N = D.names; const res = {}, errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const J = JSON.stringify, A = (n, ui) => adaptHaul(F[n], N, ui || {}), rows = m => m.items.filter(Array.isArray), lines = m => m.items.filter(r => !Array.isArray(r)).map(r => r.line);
const btns = m => m.buttons.map(b => [b.caption, b.enabled, b.primary]), R = '启明港 → 远望站 → 启明港', probe = (n, patch) => { const f = JSON.parse(J(F[n])); Object.assign(f.panel, patch); return adaptHaul(f, N, {}); };
let bad = D.order.filter(n => (J(rows(A(n)).map(r => r[1])).match(/\d+/g) || []).filter(x => x !== '2' && x !== '1').some(x => !new Set(J(F[n].panel).match(/\d+/g)).has(x)));
check('A1 every amount / count on the card is a native panel field; the ordinary-run 873 never appears', bad.length === 0 && !D.order.some(n => /873/.test(J(A(n).items))), bad);
let m = A('idle');
check('A2 browse: 停靠, 船况, route, 委托货运 8 U, 预计净收入 500 CR kept for choosing; 换船 is the primary; both fleet actions DISABLED because the panel has no executable field for them (not enabled by the empty shared reason), gaps listed',
  J(rows(m)) === J([['停靠', '启明港'], ['船况', '推进系统完好'], ['委托货运', '8 U'], ['预计净收入', '500 CR']]) && J(lines(m)) === J([R]) && J(btns(m)) === J([['换船', false, true], ['查看代运报价', false, false]]) && m.gaps.length === 2 && !F.idle.panel.reason, m);
m = A('quote');
check('A3 confirm dispatch: 停靠, route, 派遣费 150 / 返港报酬 650 / 预计净收入 500 / 付款后余额 912 (native fixture), the two-leg sentence; 确认派遣 enabled by panel.canConfirm, 取消',
  J(rows(m)) === J([['停靠', '启明港'], ['派遣费', '150 CR'], ['返港报酬', '650 CR'], ['预计净收入', '500 CR'], ['付款后余额', '912 CR']]) && J(lines(m)) === J([R, '完成 2 段航程后返港；期间不能驾驶这艘船。']) && J(btns(m)) === J([['确认派遣', true, true], ['取消', true, false]]), m);
const r = A('dispatch-refused'); check('A4 refused dispatch: the same confirm card, 派遣未保存，余额和船队未变。 once above 重试 (canConfirm still true)', J(r.items) === J(m.items) && r.cause === '派遣未保存，余额和船队未变。' && J(btns(r)) === J([['重试', true, true], ['取消', true, false]]), r);
m = A('ready'); check('A5 back, awaiting settlement: 停靠, route, 已返港，待结算, 返港报酬 650 CR; 结算代运 DISABLED (no executable collect field in the panel), gap listed', J(rows(m)) === J([['停靠', '启明港'], ['返港报酬', '650 CR']]) && J(lines(m)) === J([R, '已返港，待结算']) && J(btns(m)) === J([['结算代运', false, true]]) && m.gaps.length === 1, m);
m = A('collect-refused'); check('A6 refused settlement: 本次应收 650 CR (never 实收 before success), 结算未保存，报酬仍待领取。 above 重试, 取消', J(rows(m)) === J([['停靠', '启明港'], ['本次应收', '650 CR']]) && J(lines(m)) === J([R, '已返港，待结算']) && m.cause === '结算未保存，报酬仍待领取。' && J(btns(m)) === J([['重试', true, true], ['取消', true, false]]) && !/实收/.test(J(m.items)), m);
m = A('settled'); check('A7 after a committed settlement: 上趟代运实收 650 CR, then the browse rows with 预计净收入 for the next choice; 换船 primary', J(rows(m)) === J([['停靠', '启明港'], ['船况', '推进系统完好'], ['上趟代运实收', '650 CR'], ['委托货运', '8 U'], ['预计净收入', '500 CR']]) && m.buttons[0].caption === '换船' && m.buttons[0].primary, m);
const tr = ['outbound', 'returning'].map(n => A(n)); check('A8 transit hides money', tr.every(x => !/CR/.test(J(x.items)) && !x.buttons.length));
m = probe('idle', { reason: '存档已保护，当前只能查看。' }); check('A9 shared guard (probe input): shown once as the single cause line, never per action; all actions disabled', m.cause === '存档已保护，当前只能查看。' && m.buttons.every(b => !b.enabled), m);
m = probe('idle', { haulDispatchOk: true, vesselQuoteOk: false }); const m2 = probe('idle', { haulDispatchOk: true, reason: '存档已保护，当前只能查看。' });
check('A10 per-action fields (probe input): 查看代运报价 enabled only by haulDispatchOk, 换船 stays disabled by vesselQuoteOk false; a guard still disables', J(btns(m)) === J([['换船', false, true], ['查看代运报价', true, false]]) && !m2.buttons.some(b => b.enabled), [btns(m), btns(m2)]);
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(HTML).href; const shots = {};
  const KEY = [['idle', 'haul-p1-01-browse.png'], ['quote', 'haul-p1-02-confirm-dispatch.png'], ['collect-refused', 'haul-p1-03-settlement-retry.png']];
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const T = h + 'p '; const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?card=1&r=' + h); await pg.waitForFunction(() => window.__ready);
    const S = () => pg.evaluate(() => window.__state()), set = o => pg.evaluate(o => window.__set(o), o); const lay = [], mism = [];
    for (const n of D.order) { await set({ frame: n, selected: null }); const s = await S(), mm = s.model;
      if (s.overflow || s.minFontPx < (h === 720 ? 13 : 19.5)) lay.push([n, s.minFontPx]);
      if (J(s.rows) !== J(rows(mm)) || J(s.lines) !== J(lines(mm)) || J(s.buttons.map(b => [b.t, b.en])) !== J(mm.buttons.map(b => [b.caption, b.enabled])) || s.cause.length > 1 || (mm.cause && !s.causeAboveButton)) mism.push(n); }
    check(T + 'B1 every frame: rows / lines / buttons (with enabled state) exactly as the adapter, at most one cause line right above the first button, no overflow, smallest type ok', lay.length === 0 && mism.length === 0, { lay, mism });
    for (const [n, f] of KEY) { await set({ frame: n, selected: null }); const p = path.join(OUT, 'frames', String(h), f); fs.mkdirSync(path.dirname(p), { recursive: true }); await pg.locator('#card').screenshot({ path: p }); (shots[h] = shots[h] || []).push(path.relative(OUT, p).split(path.sep).join('/')); }
    await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots, keyFrames: KEY, gaps: Object.fromEntries(D.order.map(n => [n, A(n).gaps])), reused: 'P0 16/16 for unchanged branches' };
  fs.writeFileSync(path.join(OUT, 'haul-p1-check.json'), JSON.stringify(out, null, 1)); console.log('HP1_SHOTS', out.passed + '/' + out.total, errors.join('\n')); process.exit(errors.length ? 1 : 0);
})();

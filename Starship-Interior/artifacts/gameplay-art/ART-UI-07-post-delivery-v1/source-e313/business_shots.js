// ART-UI-07-POST-DELIVERY MAIN313 (Claude): checks and player images of the post-delivery sample on MAIN312's settled save.
//   keyframes/<r>/  the key states (card 1080p / 720p, normal motion, still); reduced/<r>/ the same states reached by presses in reduced
//   motion; clip/ one walk (720p); business-check.json. Each state is read the way 玩家界面文案必读 asks: the buttons it offers, the
//   numbers its decision needs - each once - and nothing that is a note (fee cards, side explanation, compare block, source names).
//   E313-01: the ten MAIN314 Shipping events (Flight314/review.json, 720p insulation / 1080p reliability) are replayed in the sample and
//   their screen words compared; only the sample's listed proposals may differ.
// Usage: node business_shots.js <playwright-core dir> <edge exe> <business-sample.html> <out dir> <Flight314 review.json>
const [PW, EDGE, HTML, OUT, REVIEW] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } : { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state()); const key = (p, k) => p.evaluate(k => __key(k), k); const set = (p, o) => p.evaluate(o => __set(o), o);
  const click = (p, sel) => p.locator('#card ' + sel).first().click();
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => D); await p.close(); return d; })();
  const R = D.receipt;
  const STATES = [
    ['k01-ledger-settled', async p => {}],
    ['k02-orders-settled', async p => { await key(p, '2'); }],
    ['k03-orders-refreshed', async p => { await key(p, '2'); await key(p, 'Enter'); }],
    ['k04-orders-bulk-short', async p => { await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); }],
    ['k05-refit-hold-from-order', async p => { await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); await click(p, '[data-act="order:refit"]'); }],
    ['k06-orders-bulk-after-hold', async p => { await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); await click(p, '[data-act="order:refit"]'); await key(p, 'Enter'); await click(p, '[data-act="order:return"]'); }],
    ['k07-refit-browse', async p => { await key(p, '3'); }],
    ['k08-refit-insulation-quote', async p => { await key(p, '3'); await key(p, 'Enter'); }],
    ['k09-refit-insulation-installed', async p => { await key(p, '3'); await key(p, 'Enter'); await key(p, 'Enter'); }],
    ['k10-refit-save-failed', async p => { await set(p, { fail: true }); await key(p, '3'); await key(p, 'Enter'); await key(p, 'Enter'); }],
    ['k11-refit-reliability-quote', async p => { await key(p, '3'); await click(p, '[data-k="reliability"]'); await key(p, 'Enter'); }],
    ['k12-ledger-after-refit', async p => { await key(p, '3'); await key(p, 'Enter'); await key(p, 'Enter'); await key(p, '5'); }],
    ['k13-orders-cold-bulk', async p => { await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="cold_bulk"]'); }],
    ['k14-refit-while-unloading', async p => { await set(p, { busy: true }); await key(p, '3'); }]];
  // per state: the buttons [label, enabled], texts that must be there, texts that must not, the notice, values that appear exactly once
  const B = (...l) => l.map(x => Array.isArray(x) ? x : [x, true]);
  const QI = ['故障升温\n0.18 → 0.12 °C/s', '下一航次故障率\n0%', '价格\n700 CR', '安装后余额\n2,233 CR'];
  const EXPECT = {
    'k01-ledger-settled': { b: B('展开历史流水'), has: ['最近结算', '委托净收\n625 CR', '已实现\n625 CR', 'BR-003 结算', '报酬\n+900 CR', '服务费\n−70 CR', '泵芯\n−120 CR', '货损（品质 81%）\n−85 CR', '期间净变动\n545 CR', '当前余额\n2,933 CR'], not: ['本期账本', '改装投入', 'BR-003 · 运输'], once: ['−120 CR', '−85 CR'] },
    'k02-orders-settled': { b: B('查看新订单'), has: ['已结算净收入\n625 CR'], not: ['净收入上限'], once: ['625 CR'] },
    'k03-orders-refreshed': { b: B('接取委托'), has: ['边境补给', '净收入上限\n1,130 CR'], not: ['已结算'] },
    'k04-orders-bulk-short': { b: B(['接取委托', false], '卖配件', '扩容'), has: ['余舱还缺\n4 U'], not: ['还缺 4 U 货位'], once: ['余舱还缺'] },
    'k05-refit-hold-from-order': { b: B('确认安装', '取消报价', '返回委托'), has: ['容量\n24 → 28 U', '价格\n900 CR', '安装后余额\n2,033 CR'], once: ['900 CR', '24 → 28 U'] },
    'k06-orders-bulk-after-hold': { b: B('接取委托'), has: ['工程物资', '净收入上限\n1,630 CR'], not: ['余舱还缺'] },
    'k07-refit-browse': { b: B('查看价格'), has: QI, once: ['0.18 → 0.12', '700 CR', '2,233 CR'] },
    'k08-refit-insulation-quote': { b: B('确认安装', '取消报价'), has: QI, once: ['0.18 → 0.12', '700 CR', '2,233 CR'] },
    'k09-refit-insulation-installed': { b: B('查看价格'), has: ['隔热增强\n1 / 2', '故障升温\n0.12 → 0.08 °C/s', '价格\n1,400 CR', '安装后余额\n833 CR'], toast: ['冷藏隔热 Mk.1 已安装。', false], once: ['1,400 CR'] },
    'k10-refit-save-failed': { b: B('重试安装', '取消报价'), has: QI, toast: [D.messages.unsaved, true], once: ['0.18 → 0.12', '700 CR', '2,233 CR'] },
    'k11-refit-reliability-quote': { b: B('确认安装', '取消报价'), has: ['常规故障率\n40% → 25%', '下一航次故障率\n0%', '价格\n800 CR', '安装后余额\n2,133 CR'], once: ['40% → 25%', '800 CR', '2,133 CR'] },
    'k12-ledger-after-refit': { b: B('展开历史流水'), has: ['本期账本', '已实现\n0 CR', '维修支出\n0 CR', '期间净变动\n−700 CR', '改装投入\n−700 CR', '当前余额\n2,233 CR'], not: ['最近结算', '泵芯', '货损（'] },
    'k13-orders-cold-bulk': { b: B('接取委托'), has: ['整批冷链', '净收入上限\n1,830 CR'] },
    'k14-refit-while-unloading': { b: B(['查看价格', false]), has: ['搬运车卸货中，卸完才能安装。'] } };
  // a player image carries no notes (玩家界面文案必读): none of the sample's old aids, no source or proposal words
  const NOTE_EL = '.band,.chip,.hint,.mark,.cmp,.cmpnote,.propbox,.prop,.note';
  const NOTE_WORDS = ['建议', '样板', '现装', 'WarmRate', 'RiskSnapshot', 'UpgradeQuote', '未实拍', '重绘', '虚线', 'MAIN31', '数值来自', '已在运费里扣', '比较改装', '对比'];
  const count = (s, x) => s.split(x).length - 1;
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('.panel *,.toast,.tabs *')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, go] of STATES) { const p = await open(r, `&reduced=${mode}`); await go(p); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      if (mode === '1') { const X = EXPECT[name]; const notes = await p.evaluate(sel => document.querySelectorAll('#card ' + sel).length, NOTE_EL);
        const btns = JSON.stringify(s.buttons.map(x => [x.t, x.en])) === JSON.stringify(X.b), has = X.has.every(t => s.card.includes(t)), not = (X.not || []).every(t => !s.card.includes(t));
        const toast = X.toast ? !!s.toast && s.toast.t === X.toast[0] && s.toast.bad === X.toast[1] : s.toast === null;
        const once = (X.once || []).every(t => count(s.card, t) === 1), clean = notes === 0 && NOTE_WORDS.every(w => !s.card.includes(w));
        check(`playerImage:${r}:${name}`, btns && has && not && toast && once && clean,
          { btns: btns || s.buttons, has: has || X.has.filter(t => !s.card.includes(t)), not, toast: toast || s.toast, once: once || (X.once || []).map(t => [t, count(s.card, t)]), clean: clean || [notes, NOTE_WORDS.filter(w => s.card.includes(w))] }); }
      await p.close(); } }
  for (const r of [1080, 720]) {
    // MAIN312's end state, as recorded; 泵芯 and 货损 are read on 账本 and nowhere on the quote
    { const p = await open(r, '&reduced=1'); let s = await S(p);
      const start = s.cash === 2933 && D.credits === 2933 && R.net === 625 && D.justPaid && s.toast === null && s.card.includes('当前在船成本\n572 CR');
      await click(p, '[data-act="ledger:history"]'); s = await S(p); const hist = s.card.includes('BR-003 · 运输\n+625 CR') && s.card.includes('收起历史流水');
      await key(p, 'Escape'); s = await S(p); const folded = !s.card.includes('BR-003 · 运输') && s.card.includes('展开历史流水');
      await key(p, '3'); await key(p, 'Enter'); s = await S(p); const quoteClean = !s.card.includes('泵芯') && !s.card.includes('货损（') && !s.card.includes('625');
      check(`settledStateFromMain312:${r}`, start && hist && folded && quoteClean, { start, hist, folded, quoteClean }); await p.close(); }
    // keep the cash: settled offer, refresh, the four orders that can be taken, the shortfall, accept leaves the balance
    { const p = await open(r, '&reduced=1'); await key(p, '2'); let s = await S(p);
      const settled = s.pri[0] === '查看新订单' && s.card.includes('已结算净收入\n625 CR');
      await key(p, 'Enter'); s = await S(p); const refreshed = s.refreshed && s.preview === 'relief' && s.toast === null && s.cash === 2933;
      let ok = true; const acc = [];
      for (const o of D.offers) { await click(p, `[data-o="${o.id}"]`); const t = await S(p); const accept = t.buttons.find(b => b.t === '接取委托'); if (accept && accept.en) acc.push(o.id);
        if (!o.selectable) ok = ok && t.card.includes(o.reason); }
      await click(p, '[data-o="cold_bulk"]'); await key(p, 'Enter'); s = await S(p);
      const taken = s.taken === 'cold_bulk' && s.cash === 2933 && s.spent === 0 && s.card.includes('已接单') && s.pri[0] === '一键装货' && s.toast === null;
      check(`keepCashNextOrder:${r}`, settled && refreshed && ok && JSON.stringify(acc) === JSON.stringify(['relief', 'medical', 'greenhouse', 'cold_bulk']) && taken, { settled, refreshed, ok, acc, taken });
      await p.close(); }
    // 扩容 from the short order: 取消报价 and 返回委托 both leave the cash; the installed hold makes the order fit; Esc goes back to the order
    { const p = await open(r, '&reduced=1'); await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); await click(p, '[data-act="order:refit"]'); let s = await S(p);
      const inHold = s.page === 'refit' && s.armed && s.returnOrder === 'bulk';
      await click(p, '[data-act="upgrade:cancel"]'); s = await S(p); const cancel = !s.armed && s.cash === 2933 && s.page === 'refit' && s.buttons.some(b => b.t === '返回委托');
      await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p); const fitted = s.cash === 2033 && s.lv.hold === 1 && s.toast && s.toast.t === '模块货架 Mk.1 已安装。';
      await click(p, '[data-act="order:return"]'); s = await S(p); const back = s.page === 'orders' && s.preview === 'bulk' && s.buttons.some(b => b.t === '接取委托' && b.en) && !s.card.includes('余舱还缺') && s.toast === null;
      await set(p, { reset: true }); await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); await click(p, '[data-act="order:refit"]'); await key(p, 'Escape'); s = await S(p);
      const escBack = s.page === 'orders' && s.preview === 'bulk' && s.cash === 2933;
      check(`refitFromOrderAndReturn:${r}`, inHold && cancel && fitted && back && escBack, { inHold, cancel, fitted, back, escBack }); await p.close(); }
    // browse: picking an item shows its own difference; the next voyage's 0% sits in the same detail, once
    { const p = await open(r, '&reduced=1'); await key(p, '3'); let s = await S(p); const ins = s.card.includes('故障升温\n0.18 → 0.12 °C/s') && !s.card.includes('常规故障率');
      await click(p, '[data-k="reliability"]'); s = await S(p); const rel = s.card.includes('常规故障率\n40% → 25%') && !s.card.includes('故障升温') && count(s.card, '下一航次故障率') === 1 && s.card.includes('2,133 CR');
      await click(p, '[data-k="hold"]'); s = await S(p); const hold = s.card.includes('容量\n24 → 28 U') && !s.card.includes('下一航次故障率');
      check(`browseShowsSelectedDifference:${r}`, ins && rel && hold && D.risk.previous === 'pump' && D.risk.next.now === 0, { ins, rel, hold }); await p.close(); }
    // quote, cancel, confirm: money only after a successful write; a failed write keeps the quote (重试安装), no money, no grade; retry installs once
    { const p = await open(r, '&reduced=1'); await key(p, '3'); await key(p, 'Enter'); let s = await S(p); const armed = s.armed && s.pri[0] === '确认安装';
      await click(p, '[data-act="upgrade:cancel"]'); s = await S(p); const cancel = !s.armed && s.cash === 2933 && s.pri[0] === '查看价格';
      await key(p, 'Enter'); await key(p, 'Escape'); s = await S(p); const escCloses = !s.armed && s.page === 'refit';
      await key(p, 'Enter'); await click(p, '[data-k="reliability"]'); s = await S(p); const switchDrops = !s.armed;
      await click(p, '[data-k="insulation"]'); await set(p, { fail: true }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p);
      const failed = s.unsaved && s.armed && s.toast && s.toast.bad && s.toast.t === '改装未保存，余额和等级未变。' && s.cash === 2933 && s.lv.insulation === 0 && s.ledger.length === D.history.length && s.pri[0] === '重试安装';
      await key(p, 'Enter'); s = await S(p); const failedAgain = s.unsaved && s.cash === 2933 && s.lv.insulation === 0;
      await set(p, { fail: false }); await key(p, 'Enter'); s = await S(p);
      const done = s.cash === 2233 && s.lv.insulation === 1 && !s.armed && !s.unsaved && s.toast.t === '冷藏隔热 Mk.1 已安装。' && s.ledger[0].caption === '隔热增强 · Mk.1' && s.ledger[0].delta === -700 &&
        s.ledger.length === D.history.length + 1 && s.card.includes('价格\n1,400 CR') && s.card.includes('故障升温\n0.12 → 0.08 °C/s');
      await key(p, '5'); s = await S(p); const led = s.card.includes('本期账本') && s.card.includes('改装投入\n−700 CR') && s.card.includes('已实现\n0 CR') && s.toast === null;
      await click(p, '[data-act="ledger:history"]'); s = await S(p); const row = s.card.includes('隔热增强 · Mk.1\n−700 CR');
      check(`quoteCancelConfirmFailRetry:${r}`, armed && cancel && escCloses && switchDrops && failed && failedAgain && done && led && row, { armed, cancel, escCloses, switchDrops, failed, failedAgain, done, led, row }); await p.close(); }
    // unloading: nothing on the bench can be pressed, and the reason sits beside the action
    { const p = await open(r, '&reduced=1&busy=1'); let all = true; for (const k of ['2', '3']) { await key(p, k); const s = await S(p); all = all && s.buttons.length > 0 && s.buttons.every(b => !b.en) && s.card.includes('搬运车卸货中'); }
      check(`unloadingDisablesBench:${r}`, all); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, go] of STATES) { await set(p, { reset: true, busy: name.includes('unloading'), fail: name.includes('failed') }); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.o,.act,.toast,.msg,.sub,.nav .it,.tabs span')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      await set(p, { busy: false, fail: false }); check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  // ---------- E313-01: the MAIN314 Shipping frames, event by event ----------
  { const review = JSON.parse(fs.readFileSync(REVIEW, 'utf8')); const HUDONLY = ['已载入 · 远望站 · 已停靠', 'J 日志'];
    const norm = s => s.replace(/ /g, ' ').replace(/−/g, '-').replace(/(\d),(\d)/g, '$1$2').replace(/\s+/g, ' ').trim();
    // the sample's proposals: the BR-003 split under 最近结算, and no notice for a change the list already shows (cleared on a page switch)
    const EXTRA = { ledger: ['BR-003 结算', '报酬', '+900 CR', '服务费', '-70 CR', '泵芯', '-120 CR', '货损（品质 81%）', '-85 CR'] };
    const MISSING = { offers: ['本站订单已刷新。'], accepted: ['委托已接取，可一键装货。'], investment: ['冷藏隔热 Mk.1 已安装。', '冗余控制 Mk.1 已安装。'] };
    const rows = {};
    for (const r of [720, 1080]) { const kit = r === 720 ? 'insulation' : 'reliability'; const pre = [['k', '3'], ['c', kit], ['k', 'Enter']];
      const flows = { ledger: [], 'settled-order': [['k', '2']], quote: pre, cancelled: [...pre, ['a', 'upgrade:cancel']],
        failed: [['s', { fail: true }], ...pre, ['k', 'Enter']], installed: [['s', { fail: true }], ...pre, ['k', 'Enter'], ['s', { fail: false }], ['k', 'Enter']],
        investment: [...pre, ['k', 'Enter'], ['k', '5']], reopened: [...pre, ['k', 'Enter'], ['k', '5']],
        offers: [...pre, ['k', 'Enter'], ['k', '2'], ['k', 'Enter'], ['o', 'medical']], accepted: [...pre, ['k', 'Enter'], ['k', '2'], ['k', 'Enter'], ['o', 'medical'], ['k', 'Enter']] };
      for (const [ev, steps] of Object.entries(flows)) { const p = await open(r, '&reduced=1');
        for (const [t, v] of steps) { if (t === 'k') await key(p, v); else if (t === 's') await set(p, v); else if (t === 'a') await click(p, `[data-act="${v}"]`);
          else if (t === 'c') await click(p, `.list [data-k="${v}"]`); else if (t === 'o') await click(p, `[data-o="${v}"]`); }
        const mine = await p.evaluate(() => { const t = [], w = document.createTreeWalker(document.getElementById('card'), NodeFilter.SHOW_TEXT); let n;
          while ((n = w.nextNode())) { const s = n.textContent.replace(/ /g, ' ').trim(); if (s) t.push(s); } return t; });
        const s = await S(p); const F = review.views[String(r)].frames[ev];
        const real = F.texts.filter(t => !HUDONLY.includes(t) && t.trim()).map(norm), joinedMine = norm(mine.join(' ')), joinedReal = real.join(' ');
        const missing = real.filter(t => !joinedMine.includes(t)), extra = mine.map(norm).filter(t => !joinedReal.includes(t));
        const okMissing = missing.every(t => (MISSING[ev] || []).includes(t)), okExtra = extra.every(t => (EXTRA[ev] || []).includes(t));
        rows[r + ':' + ev] = { kit, missing, extra, cash: [F.cash, s.cash], grade: [F.grade, s.lv[kit]] };
        check(`matchesMain314Shipping:${r}:${ev}`, okMissing && okExtra && F.cash === s.cash && F.grade === s.lv[kit], rows[r + ':' + ev]); await p.close(); } }
    fs.writeFileSync(path.join(OUT, 'main314-compare.json'), JSON.stringify({ review: REVIEW.replace(/\\/g, '/').split('/Starship-Unreal-Lab/')[1], program: review.program, rows }, null, 1)); }
  // ---------- clip (720p) ----------
  { const dir = mk(path.join(OUT, 'clip')); const p = await open(720, '&reduced=1'); const steps = []; let i = 0;
    const shot = async label => { const f = path.join(dir, `s${String(i++).padStart(2, '0')}.png`); await p.locator('#card').screenshot({ path: f }); steps.push({ file: path.basename(f), label }); };
    await shot('结算到账：账本「最近结算」'); await key(p, '2'); await shot('2 委托：已结算的医疗单'); await key(p, 'Enter'); await shot('查看新订单：余额不变');
    await click(p, '[data-o="bulk"]'); await shot('工程物资：余舱还缺 4 U'); await click(p, '[data-act="order:refit"]'); await shot('扩容：带出货舱扩容报价');
    await click(p, '[data-act="order:return"]'); await shot('返回委托：不装也行'); await key(p, '3'); await shot('3 升级：选中看差异');
    await key(p, 'Enter'); await shot('查看价格：确认安装 / 取消报价'); await set(p, { fail: true }); await key(p, 'Enter'); await shot('写盘失败：改装未保存，报价保留');
    await set(p, { fail: false }); await key(p, 'Enter'); await shot('重试安装：装好'); await key(p, '5'); await shot('5 账本：改装投入');
    fs.writeFileSync(path.join(dir, 'steps.json'), JSON.stringify(steps, null, 1)); await p.close(); }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'business-check.json'), JSON.stringify(res, null, 1));
  console.log('BUSINESS_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

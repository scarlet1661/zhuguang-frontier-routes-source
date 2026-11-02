// ART-UI-07-POST-DELIVERY (Claude, MAIN312): checks and shots of the post-delivery sample on MAIN312's settled save.
//   keyframes/<r>/  the key states (card 1080p / 720p, normal motion, still); reduced/<r>/ the same states reached by presses in reduced
//   motion; clip/ one walk (720p); business-check.json - motion stop, text layout and content checked apart (MAIN311)
// Usage: node business_shots.js <playwright-core dir> <edge exe> <business-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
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
    ['k07-refit-compare', async p => { await key(p, '3'); }],
    ['k08-refit-insulation-armed', async p => { await key(p, '3'); await key(p, 'Enter'); }],
    ['k09-refit-insulation-installed', async p => { await key(p, '3'); await key(p, 'Enter'); await key(p, 'Enter'); }],
    ['k10-refit-save-failed', async p => { await set(p, { fail: true }); await key(p, '3'); await key(p, 'Enter'); await key(p, 'Enter'); }],
    ['k11-refit-reliability-armed', async p => { await key(p, '3'); await click(p, '[data-k="reliability"]'); await key(p, 'Enter'); }],
    ['k12-ledger-after-refit', async p => { await key(p, '3'); await key(p, 'Enter'); await key(p, 'Enter'); await key(p, '5'); }],
    ['k13-orders-cold-bulk', async p => { await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="cold_bulk"]'); }],
    ['k14-refit-while-unloading', async p => { await set(p, { busy: true }); await key(p, '3'); }]];
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('.panel *,.band *,.hint *,.toast,.tabs *,.mark')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, go] of STATES) { const p = await open(r, `&reduced=${mode}`); await go(p); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      await p.close(); } }
  for (const r of [1080, 720]) {
    // MAIN312's end state, as recorded
    { const p = await open(r, '&reduced=1'); const s = await S(p); const chip = await p.evaluate(() => [...document.querySelectorAll('#card .chip')].map(c => c.innerText.replace(/\s+/g, ' ')));
      check(`settledStateFromMain312:${r}`, s.cash === 2933 && D.credits === 2933 && R.net === 625 && s.card.includes('BR-003 · 运输') && s.card.includes('+625 CR') && s.card.includes('当前在船成本\n572 CR') &&
        s.card.includes('泵芯 −120 · 货损 −85 · 品质 81%') && s.card.includes('委托净收\n0 CR') && s.card.includes('交付完成 · +625 CR'), s.card.slice(0, 200));
      check(`bandSeparatesLossPartsUpgrade:${r}`, chip.length === 4 && chip[0].startsWith('货损 · 已在运费里扣 −85 CR') && chip[1].startsWith('材料费（泵芯）· 已在运费里扣 −120 CR') &&
        chip[2].startsWith('升级价格 · 报价 · 确认后才从余额扣 −700 CR') && chip[3].includes('2,933 CR'), chip); await p.close(); }
    // keep the cash: settled offer, refresh, the four orders that can be taken, the shortfall, accept leaves the balance
    { const p = await open(r, '&reduced=1'); await key(p, '2'); let s = await S(p);
      const settled = s.pri[0] === '查看新订单' && s.card.includes('现装仍写「上限」') && s.card.includes('请先开始下一单。') && s.card.includes('远望站');
      await key(p, 'Enter'); s = await S(p); const refreshed = s.refreshed && s.preview === 'relief' && s.toast.t === '本站订单已刷新。' && s.cash === 2933;
      let ok = true; const acc = [];
      for (const o of D.offers) { await click(p, `[data-o="${o.id}"]`); const t = await S(p); const accept = t.buttons.find(b => b.t === '接取委托'); if (accept && accept.en) acc.push(o.id);
        if (!o.selectable) ok = ok && t.card.includes(o.reason); }
      await click(p, '[data-o="bulk"]'); s = await S(p); const short = s.card.includes('余舱还缺\n4 U') && s.card.includes('还缺 4 U 货位，请出售自营货物或扩容。') && s.buttons.some(b => b.t === '卖配件' && b.en) && s.buttons.some(b => b.t === '扩容' && b.en);
      await click(p, '[data-o="cold_bulk"]'); await key(p, 'Enter'); s = await S(p); const taken = s.taken === 'cold_bulk' && s.cash === 2933 && s.spent === 0;
      check(`keepCashNextOrder:${r}`, settled && refreshed && ok && JSON.stringify(acc) === JSON.stringify(['relief', 'medical', 'greenhouse', 'cold_bulk']) && short && taken, { settled, refreshed, ok, acc, short, taken });
      await p.close(); }
    // 扩容 from the short order, then 返回委托: the order can be taken after the hold refit
    { const p = await open(r, '&reduced=1'); await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); await click(p, '[data-act="order:refit"]'); let s = await S(p);
      const inHold = s.page === 'refit' && s.armed && s.card.includes('容量\n24 → 28 U') && s.card.includes('900 CR') && s.card.includes('2,033 CR') && s.buttons.some(b => b.t === '返回委托');
      await key(p, 'Enter'); s = await S(p); const fitted = s.cash === 2033 && s.lv.hold === 1 && s.toast.t === '模块货架 Mk.1 已安装。';
      await click(p, '[data-act="order:return"]'); s = await S(p); const back = s.page === 'orders' && s.preview === 'bulk' && s.buttons.some(b => b.t === '接取委托' && b.en) && !s.card.includes('余舱还缺');
      await set(p, { reset: true }); await key(p, '2'); await key(p, 'Enter'); await click(p, '[data-o="bulk"]'); await click(p, '[data-act="order:refit"]'); await key(p, 'Escape'); s = await S(p);
      const escBack = s.page === 'orders' && s.preview === 'bulk' && s.cash === 2933;
      check(`refitFromOrderAndReturn:${r}`, inHold && fitted && back && escBack, { inHold, fitted, back, escBack }); await p.close(); }
    // compare insulation and reliability: what each one acts on, from WarmRate / RiskSnapshot; the next voyage is 0% either way
    { const p = await open(r, '&reduced=1'); await key(p, '3'); let s = await S(p);
      const cmp = s.card.includes('升温 0.18 → 0.12 °C/s') && s.card.includes('4→8 °C 缓冲 22 → 33 秒') && s.card.includes('无事故之后的航次 40% → 25%') && s.card.includes('下一程的冷链故障率是 0%（装可靠性后仍 0%）') &&
        D.risk.previous === 'pump' && s.card.includes('隔热增强 · 700 CR') && s.card.includes('可靠性提升 · 800 CR');
      await click(p, '.cmp [data-k="reliability"]'); s = await S(p); const pick = s.card.includes('冷链可触发航次故障率 40% → 25%') && s.card.includes('800 CR') && s.card.includes('2,133 CR');
      check(`compareInsulationReliability:${r}`, cmp && pick, { cmp, pick }); await p.close(); }
    // look at the price, go back, confirm: money only after a successful write; a failed write leaves everything; retry installs once
    { const p = await open(r, '&reduced=1'); await key(p, '3'); await key(p, 'Enter'); let s = await S(p); const armed = s.armed && s.pri[0] === '确认安装' && s.buttons.some(b => b.t.startsWith('返回'));
      await click(p, '[data-act="upgrade:back"]'); s = await S(p); const back = !s.armed && s.cash === 2933 && s.pri[0] === '查看价格';
      await key(p, 'Enter'); await click(p, '[data-k="reliability"]'); s = await S(p); const switchDrops = !s.armed;
      await click(p, '[data-k="insulation"]'); await set(p, { fail: true }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p);
      const failed = s.toast.bad && s.toast.t === '保存失败，本次操作未生效。' && s.cash === 2933 && s.lv.insulation === 0 && s.ledger.length === D.history.length && !s.armed && s.pri[0] === '查看价格';
      await set(p, { fail: false }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p);
      const done = s.cash === 2233 && s.lv.insulation === 1 && s.toast.t === '冷藏隔热 Mk.1 已安装。' && s.ledger[0].caption === '隔热增强 · Mk.1' && s.ledger[0].delta === -700 && s.ledger.length === D.history.length + 1 &&
        s.card.includes('1,400 CR') && s.card.includes('升温 0.12 → 0.08 °C/s');
      await key(p, '5'); s = await S(p); const led = s.card.includes('期间净变动\n−700 CR') && s.card.includes('已实现\n0 CR') && s.card.includes('维修支出\n0 CR') && s.card.includes('隔热增强 · Mk.1') && s.card.includes('改装投入（建议新增）');
      check(`quoteBackConfirmFailRetry:${r}`, armed && back && switchDrops && failed && done && led, { armed, back, switchDrops, failed, done, led }); await p.close(); }
    // unloading: nothing on the bench can be pressed
    { const p = await open(r, '&reduced=1&busy=1'); let all = true; for (const k of ['2', '3']) { await key(p, k); const s = await S(p); all = all && s.buttons.length > 0 && s.buttons.every(b => !b.en); }
      check(`unloadingDisablesBench:${r}`, all); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, go] of STATES) { await set(p, { reset: true, busy: name.includes('unloading'), fail: name.includes('failed') }); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.o,.chip,.act,.toast,.mark,.hint p,.gain,.pre,.msg,.note,.nav .it,.tabs span,.cmp .c,.cmpnote')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel,.band,.hint,.chip')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      await set(p, { busy: false, fail: false }); check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  // ---------- clip (720p) ----------
  { const dir = mk(path.join(OUT, 'clip')); const p = await open(720, '&reduced=1'); const steps = []; let i = 0;
    const shot = async label => { const f = path.join(dir, `s${String(i++).padStart(2, '0')}.png`); await p.locator('#card').screenshot({ path: f }); steps.push({ file: path.basename(f), label }); };
    await shot('结算到账：账本'); await key(p, '2'); await shot('2 委托：已结算的医疗单'); await key(p, 'Enter'); await shot('查看新订单：余额不变');
    await click(p, '[data-o="bulk"]'); await shot('工程物资：余舱还缺 4 U'); await click(p, '[data-act="order:refit"]'); await shot('扩容：带出货舱扩容报价');
    await click(p, '[data-act="order:return"]'); await shot('返回委托：不装也行'); await key(p, '3'); await shot('3 升级：隔热和可靠性对比');
    await key(p, 'Enter'); await shot('查看价格：确认安装 / 返回'); await set(p, { fail: true }); await key(p, 'Enter'); await shot('确认安装：写盘失败，没扣款');
    await set(p, { fail: false }); await key(p, 'Enter'); await key(p, 'Enter'); await shot('再看价格、再确认：装好，从余额付'); await key(p, '5'); await shot('5 账本：改装记投资');
    fs.writeFileSync(path.join(dir, 'steps.json'), JSON.stringify(steps, null, 1)); await p.close(); }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'business-check.json'), JSON.stringify(res, null, 1));
  console.log('BUSINESS_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

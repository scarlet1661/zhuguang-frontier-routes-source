// ART-UI-11 MAIN350 · E350-01 recheck (Claude): drives the frozen staging-main349r1/partial-sale-sample.html at 720p and 1080p.
//   click: after the 1 U sale, a click on 卖出 opens a quote whose amount (卖出 N U and the amount row of ps-rest) equals the amount row of ps-sold;
//   enter: the same through Enter; cancel: 取消报价 on that quote → 继续持有 → 账本: one sale line in the ledger card, one confirmed sale in the log.
//   Amounts are read from the shipped frame texts (data/partial-sale-r1.json), so the check is about the images, not about the page script.
// Usage: node e350_recheck.js <playwright-core dir> <edge exe> <staging-main349r1 dir> <out json>
const [PW, EDGE, PKG, OUTF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const J = JSON.parse(fs.readFileSync(path.join(PKG, 'data', 'partial-sale-r1.json'), 'utf8'));
const base = pathToFileURL(path.join(PKG, 'partial-sale-sample.html')).href; const errors = []; const run = {}; const detail = {};
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const loaded = p => p.waitForFunction(() => { if (document.querySelector('#card .tcard')) return true; const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  const S = p => p.evaluate(() => __state());
  async function open(r) { const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r } }); p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?r=${r}&card=1`); await p.waitForFunction(() => window.__ready); await loaded(p); return p; }
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const T = (img, r, tag) => (J.images[`${img}-${r}.png`] || { texts: {} }).texts[tag];
  for (const r of [720, 1080]) {
    const sel = T('ps-sold', r, 'qty:amount'), qSell = T('ps-rest', r, 'right:卖出='), qAmt = T('ps-rest', r, 'qty:amount');
    for (const how of ['click', 'enter']) {
      const p = await open(r); let s = await key(p, 'Enter'); const atSold = s.step === 'sold';
      s = how === 'click' ? await click(p, '卖出') : await key(p, 'Enter');
      const img = s.img || ''; const ok = atSold && s.step === 'rest' && img.includes('ps-rest') && sel === '3 U' && qSell === sel && qAmt === sel;
      run[`${how}:${r}`] = ok; detail[`${how}:${r}`] = { selector: sel, quoteSell: qSell, quoteAmountRow: qAmt, step: s.step, img };
      if (!ok) errors.push(`${how}:${r} failed`);
      if (how === 'click') {
        s = await click(p, '取消报价'); const kept = s.step === 'kept'; await p.evaluate(() => __next()); await loaded(p); s = await S(p);
        const card = await p.evaluate(() => document.querySelector('#card .tcard').innerText);
        const saleLines = (card.match(/卖出 工程配件/g) || []).length; const confirms = s.log.filter(l => l.startsWith('确认卖出')).length;
        const ok2 = kept && s.step === 'ledger' && saleLines === 1 && confirms === 1 && s.log.includes('确认卖出 1 U') && !s.log.includes('确认卖出 3 U');
        run[`cancel:${r}`] = ok2; detail[`cancel:${r}`] = { kept, step: s.step, saleLinesInLedger: saleLines, confirmedSales: confirms, ledgerCard: card };
        if (!ok2) errors.push(`cancel:${r} failed`);
      }
      await p.close();
    }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, errors, run, detail };
  fs.writeFileSync(OUTF, JSON.stringify(res, null, 1)); console.log('E350_RECHECK checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

// ART-UI-11 · 键盘复测 (Claude): two keyboard cases on a sample page, 720p and 1080p, recorded event by event.
//   ① hold C for one second at 已脱离截击艇: one press (repeat=false), then auto-repeat keydowns (repeat=true) every 33 ms after a
//      500 ms delay, as a held key produces them, then release. Expected: the 去向 pane opens and stays on 交付地; only a new press
//      after the release confirms.
//   ② in the 去向 pane: Tab to 启明港, Enter, then Tab. Expected: after Enter the focus stays on 启明港; the next Tab reaches the next
//      row (石脊矿港).
// Usage: node er_keys.js <playwright-core dir> <edge exe> <sample.html> <out json> <label>
const [PW, EDGE, HTML, OUTF, LABEL] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href;
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true }); const out = { label: LABEL, page: HTML, cases: {} };
  for (const r of [720, 1080]) {
    const open = async (extra = '') => {
      const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
      await p.addInitScript(() => { window.__keys = []; addEventListener('keydown', e => window.__keys.push({ t: Math.round(performance.now()), type: 'down', key: e.key, repeat: e.repeat }), true);
        addEventListener('keyup', e => window.__keys.push({ t: Math.round(performance.now()), type: 'up', key: e.key }), true); });
      await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); return p; };
    const st = p => p.evaluate(() => ({ step: __state().step, nav: __state().nav, focus: document.activeElement && document.activeElement.dataset ? (document.activeElement.dataset.a || document.activeElement.tagName) : null }));
    // ① hold C
    { const p = await open(); const before = await st(p); const t0 = Date.now();
      await p.keyboard.down('c'); await p.waitForTimeout(500);
      while (Date.now() - t0 < 1000) { await p.keyboard.down('c'); await p.waitForTimeout(33); }
      const held = await st(p); await p.keyboard.up('c'); const released = await st(p);
      await p.keyboard.press('c'); const pressedAgain = await st(p);
      const keys = await p.evaluate(() => window.__keys); const repeats = keys.filter(k => k.type === 'down' && k.repeat).length;
      out.cases[`holdC:${r}`] = { before, whileHeld: held, afterRelease: released, afterSecondPress: pressedAgain, keydowns: keys.filter(k => k.type === 'down').length, repeats,
        expected: '按住期间与松开后停在 k2-contract（交付地）；松开再按才到 k7-contract', reproduced: !(held.step === 'k2-contract' && released.step === 'k2-contract' && pressedAgain.step === 'k7-contract') };
      await p.close(); }
    // ② Tab to 启明港, Enter, Tab
    { const p = await open('&step=k2-contract'); const seq = [];
      await p.keyboard.press('Tab'); seq.push(['Tab', await st(p)]); await p.keyboard.press('Tab'); seq.push(['Tab', await st(p)]);
      await p.keyboard.press('Enter'); await p.waitForTimeout(50); const afterEnter = await st(p); seq.push(['Enter', afterEnter]);
      await p.keyboard.press('Tab'); const afterTab = await st(p); seq.push(['Tab', afterTab]);
      out.cases[`tabEnterFocus:${r}`] = { sequence: seq, expected: 'Enter 后停在 k2-yard 且焦点在 yard；再按 Tab 焦点到 contract',
        reproduced: !(afterEnter.step === 'k2-yard' && afterEnter.focus === 'yard' && afterTab.focus === 'contract') };
      await p.close(); }
  }
  out.summary = { holdC: Object.entries(out.cases).filter(([k]) => k.startsWith('holdC')).map(([k, v]) => [k, v.reproduced]), tabEnterFocus: Object.entries(out.cases).filter(([k]) => k.startsWith('tab')).map(([k, v]) => [k, v.reproduced]) };
  fs.writeFileSync(OUTF, JSON.stringify(out, null, 1)); console.log('ER_KEYS', LABEL, JSON.stringify(out.summary)); await browser.close();
})();

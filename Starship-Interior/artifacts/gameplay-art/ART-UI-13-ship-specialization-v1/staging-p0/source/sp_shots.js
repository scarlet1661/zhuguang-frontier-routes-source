// ART-UI-13 ship specialization staging-p0 (Claude, MAIN436): checks and the six player images (three states, 1080p and 720p, card only, no notes).
// The shipped fixture has every planned field null. Some checks merge PROBE values into the working fixture through __set to prove that a filled
// field shows its row once and that money moves once; the probe numbers are layout probes, not proposals, and never appear in an image.
// Usage: node sp_shots.js <playwright-core dir> <edge exe> <specialization-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } : { width: 1600, height: 1100 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}&reduced=1${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state()); const key = (p, k) => p.evaluate(k => __key(k), k); const set = (p, o) => p.evaluate(o => __set(o), o); const act = (p, a) => p.evaluate(a => __act(a), a);
  const pick = (p, k) => p.locator(`#card [data-k="${k}"]`).click(); const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b); const labels = s => s.buttons.map(b => [b.t, b.en]);
  const NOTE = /提案|样板|草稿|待工程|未实现|拟议|null|undefined|NaN|示意/; const MONEY = /CR|余额|配件|\n价格/;            // a price row, not the button 查看价格
  const ROWS = { freight: [['可用货位', '增加'], ['冷藏容错', '无加成']], cold_chain: [['冷藏容错', '提高'], ['可用货位', '减少']] };
  const PROBE = { credits: 5000, profiles: { freight: { payloadCapacityU: 32, installPartsU: 4, installPriceCR: 1200, switchAllowed: true }, cold_chain: { payloadCapacityU: 20, failureWarmRateCPerSec: 0.1, installPartsU: 6, installPriceCR: 1800, switchAllowed: true } } };
  for (const r of [1080, 720]) {
    const t = 'r' + r + ' '; let p = await open(r), s = await S(p);
    // ---- the shipped fixture: every planned field null
    check(t + 'start: freight selected, list = three installed upgrades at 0 / 2 and two profiles with no mark', s.sel === 'freight' && eq(s.list, [['货舱扩容', '0 / 2', false], ['隔热增强', '0 / 2', false], ['可靠性提升', '0 / 2', false], ['通用货运', '', true], ['冷藏运输'.replace('藏', '链'), '', false]]), s.list);
    check(t + 'browse freight: benefit then cost, one button 查看价格, no money, no note words', eq(s.rows, ROWS.freight) && eq(labels(s), [['查看价格', true]]) && !MONEY.test(s.card) && !NOTE.test(s.card) && !s.toast && !s.overflow, s);
    await pick(p, 'cold_chain'); s = await S(p); check(t + 'browse cold chain: benefit then cost', eq(s.rows, ROWS.cold_chain) && eq(labels(s), [['查看价格', true]]) && !MONEY.test(s.card), s);
    await key(p, 'Enter'); s = await S(p); check(t + 'quote: 确认安装 / 取消报价, same two rows, no price row while the price is null', s.armed && eq(s.rows, ROWS.cold_chain) && eq(labels(s), [['确认安装', true], ['取消报价', true]]) && !MONEY.test(s.card) && !NOTE.test(s.card) && !s.overflow, s);
    await act(p, 'profile:cancel'); s = await S(p); check(t + 'cancel: quote closed, nothing saved', !s.armed && s.saved.installed === null && s.saved.applied.length === 0 && eq(labels(s), [['查看价格', true]]), s);
    await key(p, 'Enter'); await key(p, 'Escape'); s = await S(p); check(t + 'Esc closes the quote', !s.armed && s.saved.applied.length === 0, s);
    await key(p, 'Enter'); await pick(p, 'freight'); s = await S(p); check(t + 'picking another row closes the quote', !s.armed && s.sel === 'freight' && eq(labels(s), [['查看价格', true]]), s);
    await pick(p, 'cold_chain'); await key(p, 'Enter'); await p.evaluate(() => __reopen()); s = await S(p); check(t + 'interrupt (leave with an open quote, come back): not installed, quote gone', !s.armed && s.saved.installed === null && s.saved.applied.length === 0, s);
    await pick(p, 'cold_chain'); await key(p, 'Enter'); await p.evaluate(() => { __act('profile:confirm'); __act('profile:confirm'); }); for (let i = 0; i < 4; i++) await key(p, 'Enter'); s = await S(p);
    check(t + 'confirm twice in one tick, then Enter held: installed once', s.saved.installed === 'cold_chain' && eq(s.saved.applied, ['cold_chain']) && s.saved.credits === null, s.saved);
    check(t + 'result: the list row says 已安装 (once on the screen), no button, no toast, no money', eq(s.list[4], ['冷链运输', '已安装', true]) && eq(s.rows, ROWS.cold_chain) && s.buttons.length === 0 && s.card.split('已安装').length === 2 && !s.toast && !MONEY.test(s.card) && !NOTE.test(s.card) && !s.overflow, s);
    await pick(p, 'freight'); s = await S(p); check(t + 'the other profile after an install, switch rule null: rows only, no action, no invented reason', eq(s.rows, ROWS.freight) && s.buttons.length === 0 && !/不能换装/.test(s.card), s);
    await p.evaluate(() => __reopen()); s = await S(p); check(t + 'reopen after install: still installed once', s.saved.installed === 'cold_chain' && s.saved.applied.length === 1, s.saved);
    // ---- write failures
    await set(p, { reset: true }); await set(p, { failOnce: true }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p);
    check(t + 'failed write: alert beside the page, quote kept with 重试安装 / 取消报价, nothing saved', s.unsaved && s.armed && s.toast && s.toast.bad && s.toast.t === '改装未保存，余额和配置未变。' && eq(labels(s), [['重试安装', true], ['取消报价', true]]) && s.saved.installed === null && s.saved.applied.length === 0 && !s.overflow, s);
    await key(p, 'Enter'); s = await S(p); check(t + 'retry after one failure: installed once, alert gone', s.saved.installed === 'freight' && eq(s.saved.applied, ['freight']) && !s.toast && !s.unsaved, s);
    await set(p, { reset: true }); await set(p, { failAlways: true }); await key(p, 'Enter'); for (let i = 0; i < 3; i++) await key(p, 'Enter'); s = await S(p); check(t + 'write keeps failing: still not installed after three tries', s.unsaved && s.saved.installed === null && s.saved.applied.length === 0, s);
    await act(p, 'profile:cancel'); s = await S(p); check(t + 'cancel after a failed write: alert gone, nothing saved', !s.toast && !s.armed && s.saved.applied.length === 0, s);
    await key(p, 'Enter'); await key(p, 'Enter'); await p.evaluate(() => __reopen()); s = await S(p); check(t + 'reopen after a failed write: not installed', s.saved.installed === null && !s.armed && !s.toast, s);
    // ---- the three installed upgrades as they are today
    await set(p, { reset: true }); const EXIST = { hold: [['容量', '24 → 28 U'], ['价格', '900 CR']], insulation: [['故障升温', '0.18 → 0.12 °C/s'], ['价格', '700 CR']], reliability: [['常规故障率', '40% → 25%'], ['价格', '800 CR']] };
    for (const k of Object.keys(EXIST)) { await pick(p, k); s = await S(p); check(t + 'installed upgrade ' + k + ': rows as Refit299, balance row hidden while credits are null', eq(s.rows, EXIST[k]) && eq(labels(s), [['查看价格', true]]) && !/安装后余额/.test(s.card), s.rows); }
    await key(p, 'Enter'); s = await S(p); check(t + 'installed upgrade: 查看价格 is outside this sample and changes nothing', !s.armed && s.saved.applied.length === 0, s);
    // ---- probe values (not proposals): filled fields show their rows once; money moves once
    await set(p, { reset: true }); await set(p, { fixture: PROBE }); await pick(p, 'cold_chain'); s = await S(p);
    check(t + 'probe: filled cold-chain fields give 故障升温 / 可用货位 / 配件 / 价格 / 安装后余额, each once', eq(s.rows, [['故障升温', '0.18 → 0.10 °C/s'], ['可用货位', '24 → 20 U'], ['配件', '6 U'], ['价格', '1,800 CR'], ['安装后余额', '3,200 CR']]) && !s.overflow, s.rows);
    await set(p, { failOnce: true, sel: 'cold_chain' }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p); check(t + 'probe: failed write leaves the balance', s.unsaved && s.saved.credits === 5000, s.saved);
    await key(p, 'Enter'); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p); check(t + 'probe: retry charges once', s.saved.credits === 3200 && eq(s.saved.applied, ['cold_chain']) && eq(s.rows, [['故障升温', '0.10 °C/s'], ['可用货位', '20 U']]), s);
    await pick(p, 'freight'); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p); check(t + 'probe: with switching allowed the other profile installs once more and charges once', s.saved.installed === 'freight' && s.saved.credits === 2000 && eq(s.saved.applied, ['cold_chain', 'freight']), s.saved);
    await set(p, { fixture: { credits: 500, profiles: { freight: { installPriceCR: 1200 } } }, sel: 'freight' }); s = await S(p); check(t + 'probe: short of credits: installed reason beside a disabled 查看价格', /改装余额不足。/.test(s.card) && eq(labels(s), [['查看价格', false]]), s);
    await set(p, { fixture: { installedProfile: 'cold_chain', profiles: { freight: { switchAllowed: false } } }, sel: 'freight' }); s = await S(p); check(t + 'probe: switching refused: one reason, no button', /已安装冷链运输，不能换装。/.test(s.card) && s.buttons.length === 0, s);
    await p.close();
    // ---- the three player images: shipped fixture only
    const dir = mk(path.join(OUT, 'frames', String(r)));
    const FR = [['k01-select-freight', async p => {}], ['k02-quote-cold-chain', async p => { await pick(p, 'cold_chain'); await key(p, 'Enter'); }], ['k03-installed-cold-chain', async p => { await pick(p, 'cold_chain'); await key(p, 'Enter'); await key(p, 'Enter'); }]];
    for (const [n, go] of FR) { p = await open(r); await go(p); s = await S(p); check(t + 'frame ' + n + ': card only, shipped fixture, no note words, no money', !NOTE.test(s.card) && !MONEY.test(s.card) && !s.overflow, s.card); await p.screenshot({ path: path.join(dir, n + '.png') }); await p.close(); }
  }
  const p = await open(1080, '', false); const side = await p.evaluate(() => ({ lay: document.querySelector('#lay svg') !== null, notes: document.getElementById('notes').innerText.length })); check('page with chrome: layout diagram and notes are outside the card', side.lay && side.notes > 100, side); await p.close();
  await browser.close(); const n = Object.keys(run).length, ok = Object.values(run).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'specialization-check.json'), JSON.stringify({ task: 'ART-UI-13 ship specialization staging-p0 (MAIN436)', passed: ok, total: n, errors, probeValues: { note: 'layout probes merged through __set in the checks only; not proposals, not in any image', values: PROBE }, checks: run }, null, 1));
  console.log('SP_SHOTS', ok + '/' + n, errors.length ? 'ERRORS\n' + errors.slice(0, 12).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

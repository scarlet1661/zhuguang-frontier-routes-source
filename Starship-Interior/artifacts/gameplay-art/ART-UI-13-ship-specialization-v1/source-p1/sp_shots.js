// ART-UI-13 ship specialization staging-p1 (Claude, MAIN437): targeted checks of the MAIN437 rules and the six player images (three states, 1080p and
// 720p, card only, no notes). The 61 checks of staging-p0 are not repeated; conditions are driven by input (the situation buttons / __set), not drawn.
// Usage: node sp_shots.js <playwright-core dir> <edge exe> <specialization-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } : { width: 1700, height: 1300 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}&reduced=1`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state()); const key = (p, k) => p.evaluate(k => __key(k), k); const set = (p, o) => p.evaluate(o => __set(o), o);
  const pick = (p, k) => p.locator(`#card [data-k="${k}"]`).click(); const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 800) : '')); };
  const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b); const labels = s => s.buttons.map(b => [b.t, b.en]); const NOTE = /提案|样板|草稿|待工程|未实现|拟议|合成|null|undefined|NaN|示意|增加|减少|提高|无加成/;
  const COLD0 = [['可用货位', '20 U'], ['故障升温', '0.09 °C/s'], ['设备占位', '4 U'], ['自备配件', '4 U'], ['装配费', '300 CR']]; const once = (s, t) => s.card.split(t).length === 2;
  const clean = s => !NOTE.test(s.card) && !s.overflow;
  for (const r of [1080, 720]) {
    const t = 'r' + r + ' '; let p = await open(r), s = await S(p);
    // ---- the default: every old save is 通用货运, nothing bought
    check(t + 'start: 通用货运 is 当前 (the default, not a purchase); 冷链运输 selected and unmarked', eq(s.list.slice(3), [['通用货运', '当前', false], ['冷链运输', '', true]]) && s.saved.profile === 'freight' && !s.saved.ownedCold && s.saved.ledger.length === 0, s.list);
    check(t + 'first purchase, ready: values, 自备配件 4 U, 装配费 300 CR, 查看价格; no reason line, no balance yet', eq(s.rows, COLD0) && eq(labels(s), [['查看价格', true]]) && s.msg.length === 0 && clean(s), s);
    await pick(p, 'freight'); s = await S(p); check(t + '通用货运 while current: its two values, no price, no button, no "增加"', eq(s.rows, [['可用货位', '24 U'], ['故障升温', '0.18 °C/s']]) && s.buttons.length === 0 && !/CR/.test(s.card) && clean(s), s);
    // ---- every refusal gives one reason and a disabled button; nothing can be confirmed
    const REF = [['other port', { dock: 'relay' }, '请到启明港改装。'], ['order in progress', { stage: 'loaded' }, '请先完成当前委托。'], ['no parts', { parts: 0, other: 0 }, '需要自备 4 U 工程配件。'], ['2 U of parts', { parts: 2, other: 0 }, '需要自备 4 U 工程配件。'],
      ['parts and other cargo', { parts: 4, other: 6 }, '请先清空其余货物。'], ['8 U of parts', { parts: 8, other: 0 }, '请先清空其余货物。'], ['200 CR', { credits: 200 }, '余额不足，需要 300 CR。']];
    for (const [n, sc, why] of REF) {
      await set(p, { reset: true }); await set(p, { scenario: sc }); s = await S(p); const before = JSON.stringify(s.saved);
      await key(p, 'Enter'); await p.evaluate(() => { __act('profile:quote'); __act('profile:confirm'); }); const a = await S(p);
      check(t + 'refused (' + n + '): one reason "' + why + '", 查看价格 disabled, nothing quoted or saved', eq(s.msg, [why]) && eq(labels(s), [['查看价格', false]]) && !a.armed && JSON.stringify(a.saved) === before && once(s, why) && clean(s), s);
    }
    await set(p, { reset: true }); await set(p, { scenario: { dock: 'relay', stage: 'loaded', parts: 0, credits: 0 } }); s = await S(p); check(t + 'several obstacles at once: still one reason (the first in the rule order)', eq(s.msg, ['请到启明港改装。']), s.msg);
    // ---- 作业中 / 只读存档: viewing stays, submitting does not
    for (const [n, sc] of [['搬运车作业中', { busy: true }], ['只读存档', { readOnly: true }]]) {
      await set(p, { reset: true }); await set(p, { scenario: sc }); s = await S(p); await key(p, 'Enter'); await p.evaluate(() => { __act('profile:quote'); __act('profile:confirm'); }); const a = await S(p);
      check(t + n + ': rows stay readable, 查看价格 disabled, nothing submitted', eq(s.rows, COLD0) && eq(labels(s), [['查看价格', false]]) && !a.armed && a.saved.ledger.length === 0, s);
      await set(p, { reset: true }); await key(p, 'Enter'); await set(p, { raw: sc }); s = await S(p); await key(p, 'Enter'); await p.evaluate(() => __act('profile:confirm')); const b = await S(p);
      check(t + n + ' begins while a quote is open: 确认装配 disabled, 取消报价 still works, nothing written', eq(labels(s), [['确认装配', false], ['取消报价', true]]) && b.saved.ledger.length === 0 && b.saved.credits === 1000, s);
    }
    // ---- first purchase: quote, cancel, failure, retry, single write
    await set(p, { reset: true }); await key(p, 'Enter'); s = await S(p);
    check(t + 'quote: 完成后余额 700 CR appears, 确认装配 / 取消报价; fee and parts each once', s.armed && eq(s.rows, COLD0.concat([['完成后余额', '700 CR']])) && eq(labels(s), [['确认装配', true], ['取消报价', true]]) && once(s, '300 CR') && once(s, '700 CR') && clean(s), s);
    await p.evaluate(() => __act('profile:cancel')); s = await S(p); check(t + 'cancel: no change to balance, parts or configuration', !s.armed && s.saved.credits === 1000 && s.saved.parts === 4 && s.saved.profile === 'freight' && s.saved.ledger.length === 0, s.saved);
    await key(p, 'Enter'); await p.evaluate(() => __reopen()); s = await S(p); check(t + 'leave with an open quote and come back: nothing bought', !s.armed && s.saved.ledger.length === 0 && s.saved.credits === 1000, s.saved);
    await set(p, { failOnce: true }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p);
    check(t + 'failed write: alert 改装未保存，余额、配件和配置未变。, 重试安装 / 取消报价, nothing changed', s.unsaved && s.toast && s.toast.bad && s.toast.t === '改装未保存，余额、配件和配置未变。' && eq(labels(s), [['重试安装', true], ['取消报价', true]]) && s.saved.credits === 1000 && s.saved.parts === 4 && s.saved.ledger.length === 0 && clean(s), s);
    await p.evaluate(() => { __act('profile:confirm'); __act('profile:confirm'); }); for (let i = 0; i < 4; i++) await key(p, 'Enter'); s = await S(p);
    check(t + 'retry (pressed twice in one tick, then Enter held): bought once: −300 CR, −4 U, one ledger row, module owned', s.saved.profile === 'cold_chain' && s.saved.ownedCold && s.saved.credits === 700 && s.saved.parts === 0 && s.saved.ledger.length === 1 && s.saved.ledger[0].purchase === true && !s.toast, s.saved);
    check(t + 'result: 冷链运输 is 当前 (said once), its values, no button, no notice', eq(s.list.slice(3), [['通用货运', '', false], ['冷链运输', '当前', true]]) && eq(s.rows, [['可用货位', '20 U'], ['故障升温', '0.09 °C/s'], ['设备占位', '4 U']]) && s.buttons.length === 0 && once(s, '当前') && clean(s), s);
    await pick(p, 'hold'); s = await S(p); check(t + 'installed upgrades keep working on the new capacity: 容量 20 → 24 U', eq(s.rows[0], ['容量', '20 → 24 U']), s.rows);
    await pick(p, 'insulation'); s = await S(p); check(t + 'insulation row uses the halved rate: 0.09 → 0.06 °C/s', eq(s.rows[0], ['故障升温', '0.09 → 0.06 °C/s']), s.rows);
    await p.evaluate(() => __reopen()); s = await S(p); check(t + 'reopen after the purchase: still cold chain, bought once', s.saved.profile === 'cold_chain' && s.saved.ledger.length === 1 && s.saved.credits === 700, s.saved);
    // ---- owned: free switching both ways with an empty hold
    await pick(p, 'freight'); s = await S(p); check(t + 'switch back: 切换费用 0 CR, button 切换配置, no parts or fee rows', eq(s.rows, [['可用货位', '24 U'], ['故障升温', '0.18 °C/s'], ['切换费用', '0 CR']]) && eq(labels(s), [['切换配置', true]]) && clean(s), s);
    await key(p, 'Enter'); s = await S(p); check(t + 'switch quote: 完成后余额 unchanged at 700 CR, 确认切换 / 取消报价', eq(s.rows[3], ['完成后余额', '700 CR']) && eq(labels(s), [['确认切换', true], ['取消报价', true]]), s);
    await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p); check(t + 'switched to 通用货运 for free: balance 700, no parts used, module still owned', s.saved.profile === 'freight' && s.saved.ownedCold && s.saved.credits === 700 && s.saved.ledger.length === 2 && s.saved.ledger[1].purchase === false && s.saved.ledger[1].fee === 0, s.saved);
    await pick(p, 'cold_chain'); s = await S(p); check(t + 'owned module: going back to cold chain is 切换配置 at 0 CR, not a second purchase', eq(s.rows, [['可用货位', '20 U'], ['故障升温', '0.09 °C/s'], ['设备占位', '4 U'], ['切换费用', '0 CR']]) && eq(labels(s), [['切换配置', true]]) && !/300 CR|自备配件/.test(s.card), s);
    await set(p, { scenario: { parts: 4, other: 0 }, sel: 'cold_chain' }); s = await S(p); check(t + 'owned module with cargo aboard: 请先清空其余货物。, disabled', eq(s.msg, ['请先清空其余货物。']) && eq(labels(s), [['切换配置', false]]), s);
    await set(p, { scenario: { parts: 0, other: 0, credits: 0 }, sel: 'cold_chain' }); await key(p, 'Enter'); await key(p, 'Enter'); s = await S(p); check(t + 'owned module, empty hold, 0 CR: the free switch still goes through once', s.saved.profile === 'cold_chain' && s.saved.credits === 0 && s.saved.ledger.length === 3, s.saved);
    // ---- a stale quote is dropped
    await set(p, { reset: true }); await key(p, 'Enter'); await set(p, { raw: { parts: 4, other: 3 } }); await key(p, 'Enter'); s = await S(p);
    check(t + 'cargo changed under an open quote: the reason appears, 确认装配 is disabled, Enter writes nothing', eq(s.msg, ['请先清空其余货物。']) && eq(labels(s), [['确认装配', false], ['取消报价', true]]) && s.saved.ledger.length === 0 && s.saved.credits === 1000, s);
    await p.evaluate(() => __act('profile:confirm')); s = await S(p);
    check(t + 'stale quote sent anyway (command without the button): nothing is written and the quote is dropped', !s.armed && s.saved.ledger.length === 0 && s.saved.credits === 1000 && s.saved.parts === 4, s);
    await set(p, { reset: true }); await key(p, 'Enter'); await set(p, { scenario: { dock: 'relay' } }); s = await S(p); check(t + 'situation button pressed with a quote open: the quote closes', !s.armed && eq(s.msg, ['请到启明港改装。']), s);
    // ---- write keeps failing
    await set(p, { reset: true }); await set(p, { failAlways: true }); await key(p, 'Enter'); for (let i = 0; i < 3; i++) await key(p, 'Enter'); await p.evaluate(() => __reopen()); s = await S(p); check(t + 'write keeps failing, then reopen: nothing bought', s.saved.ledger.length === 0 && s.saved.credits === 1000 && s.saved.parts === 4 && !s.toast, s.saved);
    // ---- levels: the numbers of the contract
    for (const [h, i, f, c] of [[0, 0, ['24 U', '0.18 °C/s'], ['20 U', '0.09 °C/s']], [1, 1, ['28 U', '0.12 °C/s'], ['24 U', '0.06 °C/s']], [2, 2, ['32 U', '0.08 °C/s'], ['28 U', '0.04 °C/s']]]) {
      await set(p, { reset: true }); await set(p, { scenario: { hold: h, insulation: i }, sel: 'freight' }); const a = await S(p); await pick(p, 'cold_chain'); const b = await S(p);
      check(t + 'levels ' + h + ' / ' + i + ': 通用 ' + f.join(', ') + '; 冷链 ' + c.join(', '), eq(a.rows.slice(0, 2).map(x => x[1]), f) && eq(b.rows.slice(0, 2).map(x => x[1]), c), [a.rows, b.rows]);
    }
    await p.close();
    // ---- the three player images
    const dir = mk(path.join(OUT, 'frames', String(r)));
    const FR = [['k01-cold-chain-quote', async p => { await key(p, 'Enter'); }], ['k02-cold-chain-missing-parts', async p => { await set(p, { scenario: { parts: 2, other: 0 } }); }],
      ['k03-switch-back-to-freight', async p => { await key(p, 'Enter'); await key(p, 'Enter'); await pick(p, 'freight'); await key(p, 'Enter'); }]];
    for (const [n, go] of FR) { p = await open(r); await go(p); s = await S(p); check(t + 'frame ' + n + ': card only, no note words, nothing overflows', clean(s), s.card); await p.screenshot({ path: path.join(dir, n + '.png') }); await p.close(); }
  }
  const p = await open(1080, false); const side = await p.evaluate(() => ({ lay: document.querySelector('#lay svg') !== null, notes: document.getElementById('notes').innerText, sc: document.querySelectorAll('[data-sc]').length }));
  check('page with chrome: layout diagram, the synthetic-balance note and the situation buttons are outside the card', side.lay && /合成/.test(side.notes) && side.sc >= 20, side); await p.close();
  await browser.close(); const n = Object.keys(run).length, ok = Object.values(run).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'specialization-check.json'), JSON.stringify({ task: 'ART-UI-13 ship specialization staging-p1 (MAIN437)', passed: ok, total: n, errors, scope: 'targeted checks of the MAIN437 rules; the 61 checks of staging-p0 are not repeated', checks: run }, null, 1));
  console.log('SP_SHOTS', ok + '/' + n, errors.length ? 'ERRORS\n' + errors.slice(0, 12).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

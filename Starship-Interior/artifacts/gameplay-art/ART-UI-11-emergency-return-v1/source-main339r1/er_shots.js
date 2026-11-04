// ART-UI-11 · 带伤紧急返港 (Claude): drives emergency-sample.html at 720p and 1080p with real input and screenshots every card.
//   shots/<r>/<state>.png  the card alone (compared with the player frames by er_check.py); er-shots.json.
//   ① C after the escape opens 去向 with the delivery destination selected (C twice = the installed resume); the player picks the
//      nearest safe port 远望站, which has no shipyard; C -> navigation to 远望站, delivery destination unchanged.
//   ② X hands back manual, C hands navigation back: still 远望站, no second 去向 question.
//   ③ time -> docked at 远望站: contract and cargo still there; 启航 C -> navigation to the contract destination.
//   Mouse on every drawn control; Tab + Enter reach the hot areas; C / X do nothing where the state has no such action.
//   MAIN339: E339-01 (a missing price blocks click, Enter and retry; 0 is a price), the test-value shipyard line (failure, retry,
//   once), and 远望站临停 -> F2 在途委托 -> 续运 -> 石脊 one settlement -> reload without a second settlement, by keys and by mouse.
// Usage: node er_shots.js <playwright-core dir> <edge exe> <emergency-sample.html> <out dir> <sample-states.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const D = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const loaded = p => p.waitForFunction(() => { if (document.querySelector('#card .tcard')) return true; const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { mk(path.join(OUT, String(r)));
    for (const id of Object.keys(D.states)) { const st = D.states[id]; const p = await open(r, `&step=${id}`); const s = await S(p);
      if (st.text) {                                            // MAIN339: the simulated 石脊 card has no player image
        const t = await p.evaluate(() => !!document.querySelector('#card .tcard') && !document.querySelector('#card img'));
        check(`state:${r}:${id}`, t && s.img === null && s.hots.length === 0, { img: s.img, hots: s.hots });
        await p.locator('#card').screenshot({ path: path.join(OUT, String(r), id + '.png') }); shots[`${r}/${id}`] = { img: null, file: `${r}/${id}.png` }; await p.close(); continue; }
      const want = st.ref ? st.ref[String(r)] : D.paths[st.frame][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const ref = st.ref ? D.refHot[String(r)] : D.hot[String(r)][st.frame];
      const placed = rects.every(([a, x0, y0, x1, y1]) => { const b = ref[a]; return b && Math.abs(b[0] - x0) < 1 && Math.abs(b[1] - y0) < 1 && Math.abs(b[2] - x1) < 1 && Math.abs(b[3] - y1) < 1; });
      const nodes = await p.evaluate(() => document.querySelectorAll('#card *').length);
      check(`state:${r}:${id}`, s.img === want && s.card.trim() === '' && JSON.stringify(s.hots) === JSON.stringify(st.hot) && placed && nodes === 1 + st.hot.length, { img: s.img, want, hots: s.hots, placed, nodes });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: s.img, file: path.relative(OUT, file).replace(/\\/g, '/') }; await p.close(); }
    // ① ② ③ by keys
    { const p = await open(r); const seen = []; let s = await S(p); seen.push(s.step);
      const startNav = s.nav === '石脊矿港';
      s = await key(p, 'x'); const xIgnored = s.step === 'k1-await';
      s = await key(p, 'c'); seen.push(s.step); const asked = s.step === 'k2-contract' && s.nav === '石脊矿港' && s.hots.join() === 'near,yard,contract,confirm';
      await p.keyboard.press('Tab'); s = await S(p); const tabNear = s.focus === 'near'; s = await key(p, 'Enter'); seen.push(s.step); const picked = s.step === 'k2-near';
      s = await key(p, 'c'); seen.push(s.step); const one = tabNear && picked && s.step === 'k3-near' && s.nav === '远望站' && s.contract === '石脊矿港';
      s = await key(p, 'c'); const cIgnored = s.step === 'k3-near';
      s = await key(p, 'x'); seen.push(s.step); const manual = s.step === 'k4-manual' && s.nav === '远望站';
      s = await key(p, 'c'); seen.push(s.step); const two = s.step === 'k5-resumed' && s.nav === '远望站' && s.img.includes('k3-near') && !seen.slice(4).some(x => x.startsWith('k2'));
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step); const docked = s.step === 'k6-docked' && s.nav === '石脊矿港' && s.hots.join() === 'depart,f2';
      s = await key(p, 'c'); seen.push(s.step); const three = s.step === 'k7-contract' && s.nav === '石脊矿港';
      check(`chainByKeys:${r}`, startNav && xIgnored && asked && one && cIgnored && manual && two && docked && three, { startNav, xIgnored, asked, one, cIgnored, manual, two, docked, three, seen }); await p.close(); }
    // C twice keeps the installed meaning of C after an escape: the original route to the delivery destination, never a diversion
    { const p = await open(r); await key(p, 'c'); const s = await key(p, 'c');
      check(`doubleCKeepsRoute:${r}`, s.step === 'k7-contract' && s.nav === '石脊矿港', { step: s.step, nav: s.nav }); await p.close(); }
    // the same by mouse on the drawn controls, with the near row clicked explicitly
    { const p = await open(r); let s = await click(p, 'travel'); const a1 = s.step === 'k2-contract';
      s = await click(p, 'yard'); const a2 = s.step === 'k2-yard'; s = await click(p, 'near'); const a3 = s.step === 'k2-near';
      s = await click(p, 'confirm'); const a4 = s.step === 'k3-near' && s.nav === '远望站';
      s = await click(p, 'brake'); const a5 = s.step === 'k4-manual'; s = await click(p, 'takeover'); const a6 = s.step === 'k5-resumed' && s.nav === '远望站';
      await p.evaluate(() => __act('next')); await loaded(p); s = await click(p, 'depart'); const a7 = s.step === 'k7-contract' && s.nav === '石脊矿港';
      check(`chainByMouse:${r}`, a1 && a2 && a3 && a4 && a5 && a6 && a7, { a1, a2, a3, a4, a5, a6, a7 }); await p.close(); }
    // the other two choices; p0r1: the shipyard branch is also interrupted by hand and taken back, keeping 启明港
    { const p = await open(r, '&step=k2-near'); let s = await click(p, 'yard'); s = await key(p, 'c'); const yard = s.step === 'k3-yard' && s.nav === '启明港';
      s = await click(p, 'brake'); const yManual = s.step === 'k4-yard' && s.nav === '启明港' && s.img.includes('k4-manual-yard');
      s = await key(p, 'c'); const yBack = s.step === 'k5-yard' && s.nav === '启明港' && s.img.includes('k3-yard');
      s = await key(p, 'x'); s = await click(p, 'takeover'); const yAgain = s.step === 'k5-yard' && s.nav === '启明港';
      await p.close(); const p2 = await open(r, '&step=k2-near'); s = await click(p2, 'contract'); s = await click(p2, 'confirm'); const cont = s.step === 'k7-contract' && s.nav === '石脊矿港';
      check(`otherChoices:${r}`, yard && yManual && yBack && yAgain && cont, { yard, yManual, yBack, yAgain, cont }); await p2.close(); }
    // every frame path the page uses exists beside it (p0r2 ships no frames: p0r1's own from ../staging-p0r1/player/, the rest from ../staging-p0/player/)
    { const all = Object.values(D.paths).flatMap(v => Object.values(v));
      check(`framePaths:${r}`, all.length === Object.keys(D.paths).length * 2 && all.every(x => fs.existsSync(path.join(path.dirname(HTML), x))), { missing: all.filter(x => !fs.existsSync(path.join(path.dirname(HTML), x))) }); }
    // Tab reaches the rows and the primary in order; Enter on a row selects it
    { const p = await open(r, '&step=k2-near'); const order = [];
      for (let i = 0; i < 4; i++) { await p.keyboard.press('Tab'); order.push((await S(p)).focus); }
      await p.keyboard.press('Shift+Tab'); await p.keyboard.press('Shift+Tab'); await p.keyboard.press('Enter'); await loaded(p); const s = await S(p);
      check(`tabOrder:${r}`, order.join() === 'near,yard,contract,confirm' && s.step === 'k2-yard', { order, step: s.step }); await p.close(); }
    // ---- MAIN339 · 启明港船坞 (E339-01): a missing price blocks the confirm for click, Enter and retry; switching and cancel stay
    const Y = s => s.yard; const T = p => p.evaluate(() => document.getElementById('bTest').click()); const P0 = p => p.evaluate(() => document.getElementById('bPending').click());
    const untouched = (s, writes = 0) => Y(s).writes === writes && Y(s).kits === 1 && Y(s).kitsUsed === 0 && Y(s).charges === 0 && Y(s).ledger === 0 && Y(s).balance === 830 && Y(s).hull.startsWith('右推进受损 67%');
    { const p = await open(r, '&step=k3-yard'); await p.evaluate(() => __act('next')); await loaded(p); let s = await S(p);
      const arrive = s.step === 'y-own' && s.img.includes('yh-own') && s.hots.join() === 'yconfirm,yswitch,ycancel' && !Y(s).complete;
      s = await click(p, 'yconfirm'); const c1 = s.step === 'y-own' && untouched(s) && Y(s).blocked === 1;
      s = await key(p, 'Enter'); const e1 = s.step === 'y-own' && untouched(s);
      await p.evaluate(() => { __act('yretry'); __act('yconfirm'); }); s = await S(p); const r1 = s.step === 'y-own' && untouched(s);
      s = await click(p, 'yswitch'); const port = s.step === 'y-port' && s.img.includes('yh-port');
      s = await click(p, 'yconfirm'); s = await key(p, 'Enter'); const c2 = s.step === 'y-port' && untouched(s);
      s = await click(p, 'ycancel'); const cancel = s.step === 'y-cancel' && untouched(s); s = await click(p, 'yquote'); const back = s.step === 'y-port';
      check(`e339MissingPriceBlocks:${r}`, arrive && c1 && e1 && r1 && port && c2 && cancel && back, { arrive, c1, e1, r1, port, c2, cancel, back, yard: Y(s) }); await p.close(); }
    // a failed write whose quote then loses a price cannot be retried
    { const p = await open(r, '&step=y-own'); await T(p); await loaded(p); let s = await click(p, 'yconfirm'); const failed = s.step === 't-fail-own' && Y(s).writes === 1 && Y(s).charges === 0;
      await P0(p); await loaded(p); s = await S(p); const back = s.step === 'y-own';
      await p.evaluate(() => { __act('yretry'); __act('yconfirm'); }); s = await key(p, 'Enter');
      check(`e339NoRetryWithoutPrice:${r}`, failed && back && s.step === 'y-own' && untouched(s, 1), { failed, back, step: s.step, yard: Y(s) }); await p.close(); }
    // 0 is a price, null is a missing price
    { const p = await open(r, '&step=y-own'); const z = await p.evaluate(() => __quote({ own: { part: 0, labour: 0 }, port: { part: 0, labour: 0 } }));
      const n = await p.evaluate(() => __quote({ own: { part: 0, labour: null }, port: { part: null, labour: 0 } }));
      await p.evaluate(() => { __setFail(false); __quote({ own: { part: 0, labour: 0 }, port: { part: 0, labour: 0 } }); __act('yconfirm'); }); const s = await S(p);
      check(`zeroIsAPriceNullIsNot:${r}`, z === true && n === false && s.step === 't-done-own' && Y(s).writes === 1 && Y(s).charges === 1 && Y(s).balance === 830, { z, n, step: s.step, yard: Y(s) }); await p.close(); }
    // test quote, 自备件: one injected failure (nothing changes), Enter retries in place, success applies once; more presses add nothing
    { const p = await open(r, '&step=y-own'); await T(p); await loaded(p); let s = await S(p); const test = s.step === 't-own' && s.img.includes('yt-own') && Y(s).complete;
      s = await click(p, 'yconfirm'); const failed = s.step === 't-fail-own' && Y(s).failed === 1 && Y(s).kits === 1 && Y(s).charges === 0 && Y(s).ledger === 0 && Y(s).balance === 830 && s.hots.join() === 'yretry,yswitch,ycancel';
      s = await key(p, 'Enter'); const done = s.step === 't-done-own' && Y(s).writes === 2 && Y(s).kits === 0 && Y(s).kitsUsed === 1 && Y(s).charges === 1 && Y(s).ledger === 1 && Y(s).balance === 710 && s.hots.length === 0;
      await key(p, 'Enter'); await p.evaluate(() => { __act('yretry'); __act('yconfirm'); }); s = await S(p);
      const once = s.step === 't-done-own' && Y(s).writes === 2 && Y(s).kitsUsed === 1 && Y(s).charges === 1 && Y(s).ledger === 1 && Y(s).balance === 710 && Y(s).applied === 1;
      check(`testOwnFailRetryOnce:${r}`, test && failed && done && once, { test, failed, done, once, yard: Y(s) }); await p.close(); }
    // test quote, 港供件 in the same save: switch, failure, retry; the locker is never touched
    { const p = await open(r, '&step=y-own'); await T(p); await loaded(p); let s = await click(p, 'yswitch'); const port = s.step === 't-port' && s.img.includes('yt-port');
      s = await click(p, 'yconfirm'); const failed = s.step === 't-fail-port' && Y(s).charges === 0;
      s = await click(p, 'yretry'); const done = s.step === 't-done-port' && Y(s).kits === 1 && Y(s).kitsUsed === 0 && Y(s).charges === 1 && Y(s).ledger === 1 && Y(s).balance === 450;
      check(`testPortFailRetryOnce:${r}`, port && failed && done, { port, failed, done, yard: Y(s) }); await p.close(); }
    // without the test failure the first confirm succeeds; a held Enter on 重试彻修 commits once
    { const p = await open(r, '&step=y-own'); await T(p); await loaded(p); await p.evaluate(() => __setFail(false)); const s = await click(p, 'yconfirm');
      check(`testNoFailure:${r}`, s.step === 't-done-own' && Y(s).writes === 1 && Y(s).failed === 0 && Y(s).charges === 1 && Y(s).ledger === 1, { step: s.step, yard: Y(s) }); await p.close(); }
    { const p = await open(r, '&step=y-own'); await T(p); await loaded(p); await click(p, 'yconfirm'); await p.keyboard.down('Enter'); for (let i = 0; i < 12; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); }
      await p.keyboard.up('Enter'); await loaded(p); const s = await S(p);
      check(`testHeldEnterOnce:${r}`, s.step === 't-done-own' && Y(s).writes === 2 && Y(s).charges === 1 && Y(s).ledger === 1, { step: s.step, yard: Y(s) }); await p.close(); }
    // the whole 启明港 line by keys: C, Tab Tab Enter (启明港), C, X, C, time, Enter (blocked), test values, Enter (fails), Enter (retry) -> once
    { const p = await open(r); const seen = []; let s;
      await key(p, 'c'); await p.keyboard.press('Tab'); await p.keyboard.press('Tab'); s = await key(p, 'Enter'); seen.push(s.step, s.focus);
      s = await key(p, 'c'); seen.push(s.step); s = await key(p, 'x'); seen.push(s.step); s = await key(p, 'c'); seen.push(s.step);
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step); s = await key(p, 'Enter'); seen.push(s.step);
      await T(p); await loaded(p); s = await S(p); seen.push(s.step); s = await key(p, 'Enter'); seen.push(s.step); s = await key(p, 'Enter'); seen.push(s.step);
      check(`yardLineByKeys:${r}`, seen.join() === 'k2-yard,yard,k3-yard,k4-yard,k5-yard,y-own,y-own,t-own,t-fail-own,t-done-own' && Y(s).charges === 1 && Y(s).ledger === 1 && Y(s).kitsUsed === 1, { seen, yard: Y(s) }); await p.close(); }
    // ---- MAIN339 · 远望站临停 -> 石脊: by keys from the escape: near port, X / C, docked, F2 shows the cargo aboard, Enter departs, one settlement, reload
    { const p = await open(r); const seen = []; let s;
      await key(p, 'c'); await p.keyboard.press('Tab'); s = await key(p, 'Enter'); s = await key(p, 'c'); s = await key(p, 'x'); s = await key(p, 'c');
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step); const docked = s.step === 'k6-docked' && s.voy.hold === 8 && s.voy.settles === 0;
      s = await key(p, 'F2'); seen.push(s.step); const f2 = s.step === 'rw-transit' && s.img.includes('rw-transit') && s.hots.join() === 'resume,f1' && s.nav === '石脊矿港' && s.voy.hold === 8 && s.voy.credits === 0;
      s = await key(p, 'F1'); seen.push(s.step); s = await key(p, 'F2'); seen.push(s.step);
      s = await key(p, 'Enter'); seen.push(s.step); const away = s.step === 'k7-contract' && s.nav === '石脊矿港' && s.voy.hold === 8 && s.voy.settles === 0;
      s = await key(p, 'Enter'); const enterIdle = s.step === 'k7-contract';
      // r1 · 石脊矿港: berthed (text card, nothing settled yet) -> 交付并卸货 settles once -> unloading -> done -> two reloads show the ledger, still once
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step);
      const berthed = s.step === 's-berthed' && s.img === null && s.voy.settles === 0 && s.voy.credits === 0 && s.voy.hold === 8;
      await p.evaluate(() => document.getElementById('bReload').click()); s = await S(p); const earlyReload = s.step === 's-berthed' && s.voy.settles === 0;
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step);
      const settled = s.step === 'rs-unload-start' && s.img.includes('rs-unload-start') && s.voy.credits === 1617 && s.voy.hold === 8 && s.voy.settles === 1 && s.voy.paid.join() === 'BR-001';
      s = await key(p, 'Enter'); const busyIdle = s.step === 'rs-unload-start' && s.voy.settles === 1;
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step);
      const unloaded = s.step === 'rs-unload-done' && s.voy.hold === 0 && s.voy.unloaded === 8 && s.voy.settles === 1 && s.hots.join() === 'neworders';
      s = await key(p, 'Enter'); const newOrders = s.step === 'rs-unload-done' && s.voy.settles === 1 && s.voy.credits === 1617;
      await p.evaluate(() => document.getElementById('bReload').click()); await loaded(p); s = await S(p); seen.push(s.step);
      await p.evaluate(() => document.getElementById('bReload').click()); await loaded(p); await p.evaluate(() => __act('next')); s = await S(p);
      const reload = s.step === 'rs-reload-ledger' && s.img.includes('rs-reload-ledger') && s.voy.reloads === 3 && s.voy.settles === 1 && s.voy.credits === 1617 && s.voy.paid.length === 1;
      check(`relayTransitByKeys:${r}`, docked && f2 && seen.join() === 'k6-docked,rw-transit,k6-docked,rw-transit,k7-contract,s-berthed,rs-unload-start,rs-unload-done,rs-reload-ledger' &&
        away && enterIdle && berthed && earlyReload && settled && busyIdle && unloaded && newOrders && reload,
        { docked, f2, away, enterIdle, berthed, earlyReload, settled, busyIdle, unloaded, newOrders, reload, seen, voy: s.voy }); await p.close(); }
    // r1: the 查看新订单 primary on the done frame by mouse; nothing is settled twice
    { const p = await open(r, '&step=rs-unload-done'); const s = await click(p, 'neworders');
      check(`unloadDoneByMouse:${r}`, s.step === 'rs-unload-done' && s.voy.settles === 0 && s.log[0].includes('查看新订单'), { step: s.step, voy: s.voy }); await p.close(); }
    // the same by mouse on the drawn controls (靠港 F2 tab, 续运 button, 航行 F1 tab); a held F2 / Enter acts once
    { const p = await open(r, '&step=k6-docked'); let s = await click(p, 'f2'); const a1 = s.step === 'rw-transit'; s = await click(p, 'f1'); const a2 = s.step === 'k6-docked';
      s = await click(p, 'f2'); s = await click(p, 'resume'); const a3 = s.step === 'k7-contract' && s.nav === '石脊矿港';
      await p.close(); const p2 = await open(r, '&step=k6-docked'); await p2.keyboard.down('F2'); for (let i = 0; i < 8; i++) { await p2.keyboard.down('F2'); await p2.waitForTimeout(20); }
      await p2.keyboard.up('F2'); await loaded(p2); s = await S(p2); const held = s.step === 'rw-transit';
      check(`relayTransitByMouse:${r}`, a1 && a2 && a3 && held, { a1, a2, a3, held, step: s.step }); await p2.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'er-shots.json'), JSON.stringify(res, null, 1));
  console.log('ER_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

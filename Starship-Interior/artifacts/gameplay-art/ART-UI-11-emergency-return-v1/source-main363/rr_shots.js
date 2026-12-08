// ART-UI-11 MAIN363 · 受损返港补件到交付 (Claude): drives session.html at 720p / 1080p.
//   every state: its frame (the build's map) at the tier size, hot areas where the build put them, inside, apart; cards show their actions;
//   the side panel shows the state's money row and where its picture comes from (工程原图 + 档 / 派生 / 示意);
//   main line (one save): 缺件 -> Enter 返回航行台 -> 选启明港 -> held C confirms once -> 启明港 -> 查看报价 -> 确认彻修 only explains ->
//     自备件 -> 取消 -> F3 缺件 -> 查看港口补给 -> 写盘失败一次: 购买 not saved (1010, 柜内 0) -> held Enter retries once (919, 柜内 1) ->
//     退出重进 keeps 919 / 1 -> 离座检修 -> 1 抢修右推进 -> 1 接通应急旁路 -> 柜内 0 (one install) -> 退出重进 nothing again -> F2 续运 ->
//     石脊 -> held Enter delivers once (+1617) -> 账本 2536 -> 历史流水 -> 退出重进 = same ledger, nothing paid again;
//   failed purchase then 退出重进 = not bought; double click buys once; 派人档: 派轮机员 -> 撤回派工 -> 派 -> held Enter authorizes once ->
//     Enter does nothing while the engineer works -> 离座接手 -> held 1 接手抢修 once -> 1 接通应急旁路 -> 柜内 0 -> 续运 (839) and it ends there;
//   no takeover: time -> 柜内 0; Esc leaves the console; C on 交付地 = 带伤直达 card; digit 6 = 补给; Tab reaches hot areas and card actions.
// Usage: node rr_shots.js <playwright-core dir> <edge exe> <work or package dir> <out dir>
const [PW, EDGE, DIR, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const D = JSON.parse(fs.readFileSync(path.join(DIR, 'data', 'session-states.json'), 'utf8')); const errors = [];
const overlap = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const loaded = p => p.waitForFunction(() => { if (document.querySelector('#card .tcard')) return true; const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r + (card ? 0 : 400) }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('requestfailed', q => errors.push('request failed: ' + q.url()));
    await p.goto(`${pathToFileURL(path.join(DIR, 'session.html')).href}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
  const pt = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const click = async (p, a) => { const [x, y] = await pt(p, a); await p.mouse.click(x, y); await loaded(p); return S(p); };
  const dbl = async (p, a) => { const [x, y] = await pt(p, a); await p.mouse.dblclick(x, y); await p.waitForTimeout(60); await loaded(p); return S(p); };
  const cact = async (p, label) => { await p.locator('#card .cact', { hasText: label }).first().click(); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const hold = async (p, k = 'Enter') => { await p.keyboard.down(k); for (let i = 0; i < 8; i++) { await p.keyboard.down(k); await p.waitForTimeout(20); } await p.keyboard.up(k); await loaded(p); return S(p); };
  const nxt = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const reo = async p => { await p.evaluate(() => __reopen()); await loaded(p); return S(p); };
  const jump = async (p, label) => { await p.evaluate(l => __jump(l), label); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const m = (s, k) => D.money[s.at][k];
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const nk = Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length;
      const placed = st.kind === 'text' ? JSON.stringify(s.acts) === JSON.stringify((st.cardActions || []).map(a => a[0])) :
        (rects.length === nk && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const sized = st.kind === 'text' || (nat && nat[0] === W && nat[1] === r);
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nk, nat, overlap: !apart });
      if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });
      await p.close(); }
    { const p = await open(r, '', false); const bad = [];
      for (const [id, st] of Object.entries(D.states)) { await p.evaluate(i => { history.replaceState(null, '', '?r=' + (window.innerWidth > 1300 ? 1080 : 720) + '&step=' + i); }, id);
        await p.reload(); await p.waitForFunction(() => window.__ready); await loaded(p); const s = await S(p); const mo = D.money[st.at];
        const rows = D.moneyRows.map(([k, l]) => [l, mo[k]]); const src = typeof st.src === 'object' ? st.src[String(r)] : st.src;
        if (JSON.stringify(s.money.slice(0, rows.length)) !== JSON.stringify(rows) || s.src !== src) bad.push([id, s.money, s.src]); }
      check(`side:${r}`, !bad.length, bad.slice(0, 3)); await p.close(); }
    // main line, one save
    { const p = await open(r); let s = await S(p); const f = {};
      s = await key(p, 'Enter'); f.helm = s.step === 'p-choice';
      s = await click(p, 'dest:haven'); f.haven = s.step === 'p-haven'; s = await hold(p, 'c'); f.confirmOnce = s.step === 'p-resumed' && n(s, '确认航向 C') === 1;
      s = await nxt(p); f.inspect = s.step === 'p-inspect' && m(s, 'credits') === '1010 CR';
      s = await key(p, 'Enter'); f.quote = s.step === 'p-quote';
      s = await click(p, 'act:yard'); f.yardExplains = s.step === 'p-quote' && s.toastShown === '港供件与工时待定' && m(s, 'credits') === '1010 CR';
      s = await click(p, 'act:own'); s = await click(p, 'act:yard'); f.ownExplains = s.step === 'p-own' && s.toastShown === '工时待定';
      s = await click(p, 'act:cancel'); f.cancel = s.step === 'p-inspect';
      s = await key(p, 'F3'); f.nokit = s.step === 'p-nokit'; s = await key(p, 'Enter'); f.supply = s.step === 'p-supply';
      await p.evaluate(() => __failOnce()); s = await key(p, 'Enter'); f.notSaved = s.step === 'p-retry' && m(s, 'credits') === '1010 CR' && m(s, 'kits') === '柜内 0' && !s.fl.bought;
      s = await hold(p); f.retryOnce = s.step === 'p-equipped' && s.fl.bought && n(s, '购买 1 件') === 1 && m(s, 'credits') === '919 CR' && m(s, 'kits') === '柜内 1';
      s = await reo(p); f.reopenBought = s.step === 'p-equipped' && m(s, 'credits') === '919 CR' && n(s, '购买 1 件') === 1;
      s = await key(p, 'Enter'); f.self = s.step === 't-self'; s = await key(p, '1'); f.isolate = s.step === 't-self2'; s = await hold(p, '1');
      f.installOnce = s.step === 'p-patched' && s.fl.installed && n(s, '1 接通应急旁路') === 1 && m(s, 'kits') === '柜内 0' && m(s, 'credits') === '919 CR';
      s = await reo(p); f.reopenPatched = s.step === 'p-patched' && m(s, 'kits') === '柜内 0' && n(s, '1 接通应急旁路') === 1;
      s = await key(p, 'F2'); f.stopover = s.step === 'p-stopover'; s = await key(p, 'Enter'); f.depart = s.step === 't-depart';
      s = await nxt(p); f.arrive = s.step === 't-arrive' && m(s, 'credits') === '919 CR';
      s = await hold(p); f.deliverOnce = s.step === 't-unload' && s.fl.paid && n(s, '交付并卸货') === 1 && m(s, 'credits') === '2536 CR';
      s = await cact(p, '账本 5'); f.ledger = s.step === 'l-settled' && m(s, 'credits') === '2536 CR';
      s = await click(p, 'hist'); f.hist = s.step === 'l-history'; s = await click(p, 'hist'); f.histBack = s.step === 'l-settled';
      s = await reo(p); f.reopenSettled = s.step === 'l-settled' && n(s, '交付并卸货') === 1 && n(s, '购买 1 件') === 1 && m(s, 'credits') === '2536 CR';
      f.ops = s.ops; check(`main:${r}`, Object.values(f).every(v => v === true || typeof v === 'number'), f); await p.close(); }
    // failed purchase, then 退出重进: nothing bought
    { const p = await open(r, '&step=p-supply'); await p.evaluate(() => __failOnce()); let s = await key(p, 'Enter');
      s = await reo(p); check(`failReopen:${r}`, s.step === 'p-supply' && !s.fl.bought && m(s, 'credits') === '1010 CR' && n(s, '购买 1 件') === 0, s);
      s = await key(p, 'Enter'); check(`failReopenBuy:${r}`, s.step === 'p-equipped' && n(s, '购买 1 件') === 1, s); await p.close(); }
    { const p = await open(r, '&step=p-supply'); const s = await dbl(p, 'act:buy'); check(`buyDouble:${r}`, s.step === 'p-equipped' && n(s, '购买 1 件') === 1, s); await p.close(); }
    // 派人档: dispatch, cancel, authorize once, engineer works, take over at the console, reconnect, install once, depart; the branch ends there
    { const p = await open(r); let s = await jump(p, '派轮机员 · 接手'); const f = {};
      f.start = s.step === 'c-equipped' && m(s, 'run') === '派人档' && m(s, 'credits') === '919 CR';
      s = await key(p, 'Enter'); f.arrived = s.step === 'c-arrived'; s = await click(p, 'act:cancel'); f.cancel = s.step === 'c-equipped' && m(s, 'kits') === '柜内 1';
      s = await key(p, 'Enter'); s = await hold(p); f.authorizeOnce = s.step === 'c-bypass' && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留';
      s = await key(p, 'Enter'); f.noPrimaryWhileWorking = s.step === 'c-bypass';
      s = await click(p, 'act:takeover'); f.console = s.step === 'c-console' && m(s, 'drive') === '0% · 正在接通旁路';
      s = await hold(p, '1'); f.takeoverOnce = s.step === 'c-taken' && n(s, '1 接手抢修') === 1 && m(s, 'kits') === '柜内 1 · 已预留' && m(s, 'drive') === '0% · 已隔离';
      s = await key(p, '1'); f.installOnce = s.step === 'c-patched' && n(s, '1 接通应急旁路') === 1 && m(s, 'kits') === '柜内 0' && m(s, 'credits') === '919 CR';
      s = await reo(p); f.reopenPatched = s.step === 'c-patched' && m(s, 'kits') === '柜内 0';
      s = await key(p, 'F2'); f.stopover = s.step === 'c-stopover'; s = await key(p, 'Enter');
      f.depart = s.step === 't-crew-depart' && m(s, 'credits') === '839 CR' && s.acts.length === 0 && !(await p.evaluate(() => !!document.getElementById('bNext').disabled === false));
      check(`crew:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    { const p = await open(r, '&step=c-bypass'); let s = await nxt(p); check(`crewNoTakeover:${r}`, s.step === 'c-patched' && m(s, 'kits') === '柜内 0', s); await p.close(); }
    { const p = await open(r, '&step=c-console'); let s = await click(p, 'dev:1'); const a = s.step === 'c-taken'; s = await click(p, 'dev:1');
      check(`consoleClicks:${r}`, a && s.step === 'c-patched', s); await p.close(); }
    { const p = await open(r, '&step=c-console'); const s = await key(p, 'Escape'); check(`consoleEsc:${r}`, s.step === 'c-bypass', s); await p.close(); }
    { const p = await open(r, '&step=p-choice'); let s = await key(p, 'c'); const a = s.step === 't-direct'; s = await cact(p, '返回去向框');
      check(`direct:${r}`, a && s.step === 'p-choice', s); await p.close(); }
    { const p = await open(r, '&step=p-inspect'); const s = await key(p, '6'); check(`digit6:${r}`, s.step === 'p-supply', s); await p.close(); }
    { const p = await open(r, '&step=p-damaged'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open(r, '&step=t-arrive'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.textContent);
      check(`keyboard:${r}`, a === 'act:helm' && t === '交付并卸货', { a, t }); await p.close(); await q.close(); }
    { const p = await open(r, '&step=c-console', false); const s1 = await S(p); await p.evaluate(() => __jump('临修续运')); await loaded(p); const s2 = await S(p);
      const q = await open(r, '&step=t-self', false); const s3 = await S(q);
      check(`labels:${r}`, s1.src === (r === 720 ? '派生（1080 原图缩放）' : '工程原图（派人档）') && s2.src === '工程原图（自修档）' && s3.src === '示意（无此时刻画面）', [s1.src, s2.src, s3.src]);
      await p.close(); await q.close(); }
  }
  await browser.close();
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && !errors.length, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'rr-shots.json'), JSON.stringify(res, null, 1)); console.log('RR_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.slice(0, 10).join('\n'));
})();

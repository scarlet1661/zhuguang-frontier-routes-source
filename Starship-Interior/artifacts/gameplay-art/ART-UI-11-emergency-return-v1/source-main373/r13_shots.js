// ART-UI-11 MAIN373 · 招聘到续运结算连续验收会话（Session372 / 373 原图收口） (Claude): drives session.html at 720p / 1080p.
//   MAIN373: the historical 派人档 delivery chain at 石脊 on its Session373 originals (落坪 → 到港 → 交付写盘失败 → 重试交付 once → 卸货 steps → 账本 /
//     结算单 / 历史流水 → real settled first screen); 839 → 2456 only.
// ART-UI-11 MAIN372 · 招聘到续运结算连续验收会话（Session372 接手与玩家完工补拍合并） (Claude): drives session.html at 720p / 1080p.
//   MAIN372: 接手后诊断台 is the Session372 original at both tiers; 玩家本人完工写盘失败 (its own original) -> 1 重试保存 once -> completed console ->
//     real first screen -> E -> F3 -> F2 switches to 派人档; the engineer's and the player's failures never share a frame.
// ART-UI-11 MAIN371 · 招聘到续运结算连续验收会话（Session371 完工补拍合并） (Claude): drives session.html at 720p / 1080p.
//   MAIN371: 轮机员完工写盘失败 / 重试 / 完工首屏 and 接手完成 / 首屏 are Session371 originals; 1080 接手后诊断台 is the original, 720 keeps the
//     364-derived frame with the 派人档 row (per-tier money row); c-taken-wfail stays 示意; completion leads to the 验收档 F3 page, F2 to 派人档.
//   MAIN369: the crew page and the 派工 / 撤回 / 授权 stages are Crew368 originals with hot areas on their real buttons; one continuous run per
//     tier 雇佣 (fails, first screen, E, retry) -> 职责 / 泵芯 -> F3 派工 (fails, first screen, retry) -> 前往诊断台 -> 撤回 (fails, retry) -> 再派 ->
//     到岗 -> 授权 (fails, first screen, retry) -> 正在隔离 -> 作业中 -> 接手 or 完工 -> 续运 -> 交付 -> 账本, with the 档 row switching
//     验收档 <-> 派人档 at the same numbers; 示意 failure boxes sit where the game shows them (top strip / top toast); the native matrix
//     (MAIN368) runs again on the new stages (10 commands incl. 撤回 while 前往, x 2 layers); repeated input never acts twice.
//   MAIN368 / 367 / 366 / 364 flows kept (main line, 派人档 return / supply / delivery / ledger, N365-01, worker-completion retries).
// Usage: node r11_shots.js <playwright-core dir> <edge exe> <work or package dir> <out dir>
const [PW, EDGE, DIR, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const D = JSON.parse(fs.readFileSync(path.join(DIR, 'data', 'session-states.json'), 'utf8')); const errors = [];
const overlap = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
const XRUN = '验收档（Crew368 独立合成）';
const STABLE = { crew: { k: '保存失败 · 航行已暂停', c: '保存失败 · 这一步未生效' }, drive: { k: '保存失败 · 航行已暂停', c: '保存失败，本次操作未生效。' } };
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
  const fail = p => p.evaluate(() => __failOnce());
  const failK = p => p.evaluate(() => __failCheckpoint());
  const failW = p => p.evaluate(() => __failWorker());
  const notice = p => p.evaluate(() => { const b = document.querySelector('#card .cnotice'); return b ? b.textContent : null; });
  const jump = async (p, label) => { await p.evaluate(l => __jump(l), label); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const m = (s, k) => D.money[s.at][k];
  const shot = (s, id) => s.img && s.img.includes(`/Crew368/shipping/${s.tier}/${id}.png`);
  const shot1 = (s, id) => s.img && s.img.includes(`/Session370/shipping/${s.tier}/${id}.png`);
  const shot2 = (s, id) => s.img && s.img.includes(`/Session372/terminal/shipping/${s.tier}/${id}.png`);
  const shot3 = (s, id) => s.img && s.img.includes(`/Session373/shipping/${s.tier}/${id}.png`);
  const atr = (st, r) => typeof st.at === 'object' ? st.at[String(r)] : st.at;
  const row = (s, label) => (s.money.find(x => x[0] === label) || [])[1];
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
      const where = st.kind === 'text' || (atr(st, r).startsWith('x') ? new RegExp(`^(\\.\\./){5}Starship-Unreal-Lab/Automation/Evidence/(Crew368/shipping|Session370/shipping|Session372/terminal/shipping)/${r}/`).test(want) :
        want.includes('/Session373/') ? atr(st, r).startsWith('c') && new RegExp(`^(\\.\\./){5}Starship-Unreal-Lab/Automation/Evidence/Session373/shipping/${r}/`).test(want) :
        id.startsWith('c-') ? /^\.\.\/staging-main36[46]\/player\/c-/.test(want) : want.startsWith('../staging-main363/player/'));
      // MAIN369: a 示意 failure box sits where the game puts it (top strip for a checkpoint, top toast for a commit)
      const nb = await p.evaluate(() => { const b = document.querySelector('#card .cnotice'); return b ? [b.dataset.k, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight, b.textContent] : null; });
      const boxed = !st.notice ? nb === null : (nb && nb[0] === st.noticeKind && JSON.stringify(nb.slice(1, 5)) === JSON.stringify(D.noticeBox[String(r)][st.noticeKind]) && nb[5] === st.notice);
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized && where && boxed, { step: s.step, img: s.img, want, rects: rects.length, nk, nat, overlap: !apart, nb });
      if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });
      await p.close(); }
    { const p = await open(r, '', false); const bad = [];
      for (const [id, st] of Object.entries(D.states)) { await p.evaluate(i => { history.replaceState(null, '', '?r=' + (window.innerWidth > 1300 ? 1080 : 720) + '&step=' + i); }, id);
        await p.reload(); await p.waitForFunction(() => window.__ready); await loaded(p); const s = await S(p); const mo = D.money[atr(st, r)];
        const rows = D.moneyRows.map(([k, l]) => [l, mo[k]]); const src = typeof st.src === 'object' ? st.src[String(r)] : st.src;
        if (JSON.stringify(s.money.slice(0, rows.length)) !== JSON.stringify(rows) || s.src !== src) bad.push([id, s.money, s.src]); }
      check(`side:${r}`, !bad.length, bad.slice(0, 3)); await p.close(); }
    // main line, one save
    { const p = await open(r); let s = await S(p); const f = {};
      s = await key(p, 'Enter'); f.helm = s.step === 'p-choice';
      s = await click(p, 'dest:haven'); s = await hold(p, 'c'); f.confirmOnce = s.step === 'p-resumed' && n(s, '确认航向 C') === 1;
      s = await nxt(p); s = await key(p, 'Enter'); s = await click(p, 'act:yard'); f.yardExplains = s.step === 'p-quote' && s.toastShown === '港供件与工时待定';
      s = await click(p, 'act:cancel'); s = await key(p, 'F3'); s = await key(p, 'Enter'); f.supply = s.step === 'p-supply';
      await fail(p); s = await key(p, 'Enter'); f.notSaved = s.step === 'p-retry' && m(s, 'credits') === '1010 CR' && !s.fl.bought;
      s = await hold(p); f.retryOnce = s.step === 'p-equipped' && n(s, '购买 1 件') === 1 && m(s, 'credits') === '919 CR';
      s = await key(p, 'Enter'); s = await key(p, '1'); s = await hold(p, '1'); f.installOnce = s.step === 'p-patched' && n(s, '1 接通应急旁路') === 1 && m(s, 'kits') === '柜内 0';
      s = await key(p, 'F2'); s = await key(p, 'Enter'); s = await nxt(p); f.arrive = s.step === 't-arrive';
      await fail(p); s = await key(p, 'Enter'); f.deliverNotSaved = s.step === 't-fail' && !s.fl.paid && m(s, 'credits') === '919 CR' && s.acts[0] === '重试交付';
      s = await hold(p); f.retryDeliverOnce = s.step === 't-unload' && s.fl.paid && n(s, '重试交付') === 1 && n(s, '交付并卸货') === 0 && m(s, 'credits') === '2536 CR';
      s = await cact(p, '账本 5'); f.ledger = s.step === 'l-settled' && m(s, 'credits') === '2536 CR' && m(s, 'run') !== '派人档';
      s = await click(p, 'hist'); s = await click(p, 'hist'); s = await reo(p); f.reopenSettled = s.step === 'l-settled' && n(s, '重试交付') === 1;
      check(`main:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    { const p = await open(r, '&step=t-arrive'); await fail(p); let s = await key(p, 'Enter'); s = await reo(p);
      const a = s.step === 't-arrive' && !s.fl.paid; s = await hold(p);
      check(`mainFailReopen:${r}`, a && s.step === 't-unload' && n(s, '交付并卸货') === 1, s); await p.close(); }
    { const p = await open(r, '&step=p-supply'); await fail(p); let s = await key(p, 'Enter'); s = await reo(p);
      check(`supplyFailReopen:${r}`, s.step === 'p-supply' && !s.fl.bought && m(s, 'credits') === '1010 CR', s); await p.close(); }
    { const p = await open(r, '&step=p-supply'); const s = await dbl(p, 'act:buy'); check(`buyDouble:${r}`, s.step === 'p-equipped' && n(s, '购买 1 件') === 1, s); await p.close(); }
    // MAIN369: the continuous acceptance run, one page per tier, side panel on (the 档 row is read from it)
    { const p = await open(r, '', false); let s = await jump(p, '派人档 · 返港补给'); const f = {};
      f.start = s.step === 'c-damaged' && row(s, '档') === '派人档' && row(s, '余额') === '1010 CR';
      s = await key(p, 'Enter'); s = await click(p, 'dest:haven'); s = await hold(p, 'c'); s = await nxt(p); f.inspect = s.step === 'c-inspect';
      s = await key(p, '6'); s = await hold(p); f.bought = s.step === 't-c-bought' && row(s, '余额') === '919 CR' && n(s, '购买 1 件') === 1;
      s = await key(p, '4'); f.crewSwitch = s.step === 't-c-crew' && row(s, '档') === XRUN && row(s, '余额') === '919 CR' && shot(s, 'crew-empty');
      await failK(p); s = await key(p, 'Enter'); f.hireFails = s.step === 't-c-crew-fk' && !s.fl.hired && shot(s, 'crew-hire-checkpoint-failed');
      s = await reo(p); f.firstScreen = s.step === 'r-hire-first' && !s.fl.hired && shot(s, 'crew-hire-failed-reopen-first') && s.src.startsWith('工程原图（验收档 Crew368 · 新进程首屏');
      s = await key(p, 'e'); f.enterBack = s.step === 't-c-crew' && !s.fl.hired;
      s = await hold(p); f.hireOnce = s.step === 't-c-crew-s0' && s.fl.hired && n(s, '雇佣轮机员') === 1 && shot(s, 'crew-hired-standby');
      s = await click(p, 'act:assist'); s = await hold(p); f.duty = s.step === 't-c-crew-a1' && shot(s, 'crew-pump-authorized') && row(s, '余额') === '919 CR';
      s = await key(p, 'F3'); f.f3Switch = s.step === 'c-equipped' && row(s, '档') === '派人档' && row(s, '余额') === '919 CR';
      await fail(p); s = await hold(p); f.sendFails = s.step === 'c-equipped-fc' && !s.fl.requested && shot(s, 'crew-send-commit-failed') && row(s, '档') === XRUN;
      s = await reo(p); f.sendFirst = s.step === 'r-send-first' && !s.fl.requested; s = await key(p, 'e'); f.sendBack = s.step === 'c-equipped' && !s.fl.requested;
      s = await hold(p); f.sendOnce = s.step === 'c-going' && s.fl.requested && n(s, '派轮机员修右推进') === 1 && shot(s, 'crew-dispatched');
      await failK(p); s = await click(p, 'act:cancel'); f.cancelFails = s.step === 'c-going-cancel-fk' && s.fl.requested && shot(s, 'crew-cancel-checkpoint-failed');
      s = await click(p, 'act:cancel'); f.cancelOnce = s.step === 'c-cancelled' && !s.fl.requested && n(s, '撤回派工') === 1 && shot(s, 'crew-cancelled') && m(s, 'kits') === '柜内 1';
      s = await key(p, 'Enter'); s = await nxt(p); f.arrived = s.step === 'c-arrived' && s.fl.requested && row(s, '档') === '派人档' && n(s, '派轮机员修右推进') === 2;
      await fail(p); s = await hold(p); f.authFails = s.step === 'c-arrived-auth-fc' && !s.fl.authorized && m(s, 'kits') === '柜内 1' && shot(s, 'crew-authorize-commit-failed');
      s = await reo(p); f.authFirst = s.step === 'r-auth-first' && s.fl.requested && !s.fl.authorized; s = await key(p, 'e'); f.authBack = s.step === 'c-arrived';
      s = await hold(p); f.authOnce = s.step === 'c-isolate' && s.fl.authorized && n(s, '授权使用抢修包') === 1 && row(s, '抢修包') === '柜内 1 · 已预留' && shot(s, 'crew-authorization-retried');
      s = await nxt(p); f.working = s.step === 'c-bypass' && row(s, '档') === '派人档' && row(s, '抢修包') === '柜内 1 · 已预留';
      if (r === 1080) { s = await click(p, 'act:takeover'); s = await hold(p, '1');
        f.taken = s.step === 'c-taken' && shot2(s, 'takeover-console-12') && row(s, '档') === XRUN && n(s, '1 接手抢修') === 1;
        s = await key(p, '1'); f.tdone = s.step === 'c-tdone' && shot1(s, 'takeover-completed-console') && row(s, '抢修包') === '柜内 0';
        s = await key(p, 'Escape'); f.patched = s.step === 'c-done-x' && shot1(s, 'worker-completion-retried') && row(s, '抢修包') === '柜内 0' && row(s, '余额') === '919 CR'; }
      else { s = await nxt(p); f.patched = s.step === 'c-patched' && row(s, '抢修包') === '柜内 0' && row(s, '余额') === '919 CR' && row(s, '档') === '派人档'; }
      s = await key(p, 'F2'); s = await key(p, 'Enter'); f.depart = s.step === 't-crew-depart' && row(s, '余额') === '839 CR';
      s = await nxt(p); s = await hold(p); f.delivered = s.step === 't-crew-unload' && n(s, '交付并卸货') === 1 && row(s, '余额') === '2456 CR';
      s = await key(p, '5'); s = await reo(p); f.settledFirst = s.step === 'r-settled-first' && shot3(s, 'mine-settled-reopen-first');
      s = await key(p, 'e'); f.ledger = s.step === 'c-ledger' && row(s, '余额') === '2456 CR' && n(s, '交付并卸货') === 1 && n(s, '授权使用抢修包') === 1;
      check(`acceptance:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // 派人档 from 受损 on its own run: return, yard preview, supply refused then once, hire, to 柜内 1 件
    { const p = await open(r); let s = await jump(p, '派人档 · 返港补给'); const f = {};
      f.start = s.step === 'c-damaged' && m(s, 'run') === '派人档' && m(s, 'credits') === '1010 CR';
      s = await key(p, 'Enter'); f.choice = s.step === 'c-choice'; s = await click(p, 'dest:haven'); s = await hold(p, 'c');
      f.confirmOnce = s.step === 'c-resumed' && n(s, '确认航向 C') === 1; s = await nxt(p); f.inspect = s.step === 'c-inspect';
      s = await key(p, 'Enter'); s = await click(p, 'act:yard'); f.yardExplains = s.step === 'c-quote' && s.toastShown === '港供件与工时待定' && m(s, 'credits') === '1010 CR';
      s = await click(p, 'act:own'); s = await click(p, 'act:yard'); f.ownExplains = s.step === 'c-own' && s.toastShown === '工时待定'; s = await click(p, 'act:cancel');
      s = await key(p, '6'); f.supply = s.step === 't-c-supply' && s.acts[0] === '购买 1 件';
      await fail(p); s = await key(p, 'Enter'); f.notSaved = s.step === 't-c-supply-fail' && !s.fl.cbought && m(s, 'credits') === '1010 CR' && m(s, 'kits') === '柜内 0';
      s = await reo(p); f.reopenNotBought = s.step === 't-c-supply' && !s.fl.cbought;
      s = await hold(p); f.buyOnce = s.step === 't-c-bought' && s.fl.cbought && n(s, '购买 1 件') === 1 && m(s, 'credits') === '919 CR' && m(s, 'kits') === '柜内 1';
      s = await hold(p, '4'); f.crew = s.step === 't-c-crew' && n(s, '船员 4') === 1;
      await fail(p); s = await key(p, 'Enter'); f.hireNotSaved = s.step === 't-c-crew-fc' && !s.fl.hired && s.hots.includes('act:hire');
      s = await hold(p); f.hireOnce = s.step === 't-c-crew-s0' && s.fl.hired && n(s, '雇佣轮机员') === 1 && m(s, 'credits') === '919 CR';
      s = await key(p, 'F3'); f.f3 = s.step === 'c-equipped' && m(s, 'credits') === '919 CR';
      check(`crewReturn:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // 船员 4: 职责 / 泵芯 (cold chain) toggles on the real buttons, 解约 and re-hire, all 0 CR
    { const p = await open(r, '&step=t-c-crew-s0'); let s = await S(p); const f = {};
      f.s0 = JSON.stringify(s.hots.slice().sort()) === JSON.stringify(['act:assist', 'act:dismiss', 'act:parts', 'tab:F3']);
      s = await click(p, 'act:assist'); f.a0 = s.step === 't-c-crew-a0' && s.hots.includes('act:standby') && !s.hots.includes('act:assist') && shot(s, 'crew-assist');
      s = await click(p, 'act:parts'); f.a1 = s.step === 't-c-crew-a1' && s.hots.includes('act:noparts');
      s = await click(p, 'act:standby'); f.s1 = s.step === 't-c-crew-s1' && shot(s, 'crew-player-duty'); s = await click(p, 'act:noparts'); f.back = s.step === 't-c-crew-s0';
      s = await click(p, 'act:dismiss'); f.dismiss = s.step === 't-c-crew' && s.hots.includes('act:hire') && !s.fl.hired; s = await hold(p); f.rehire = s.step === 't-c-crew-s0';
      f.money = ['t-c-crew-a0', 't-c-crew-a1', 't-c-crew-s1'].every(k => D.money[D.states[k].at].credits === '919 CR') && m(s, 'credits') === '919 CR';
      f.noDriveHere = !s.hots.some(a => a.includes('dispatch') || a.includes('authorize'));
      check(`crewPage:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    { const p = await open(r, '&step=t-c-crew'); let s = await dbl(p, 'act:hire'); const a = s.step === 't-c-crew-s0' && n(s, '雇佣轮机员') === 1;
      const q = await open(r, '&step=t-c-crew'); await fail(q); let t = await key(q, 'Enter'); t = await reo(q); const b = t.step === 'r-hire-first' && !t.fl.hired; t = await key(q, 'e');
      check(`hireDoubleAndReopen:${r}`, a && b && t.step === 't-c-crew' && !t.fl.hired, [s.step, t.step]); await p.close(); await q.close(); }
    // N367-01 kept: one continuous run - hire, dismiss, hire not saved, reopen (first screen, E), retry, dismiss not saved, reopen
    for (const [arm, lay] of [[fail, 'c'], [failK, 'k']]) {
      const p = await open(r, '&step=t-c-crew'); let s = await key(p, 'Enter'); const f = {};
      f.hired = s.step === 't-c-crew-s0' && s.fl.hired === true;
      s = await click(p, 'act:dismiss'); f.dismissClears = s.step === 't-c-crew' && !s.fl.hired;
      await arm(p); s = await key(p, 'Enter'); f.hireFails = s.step === `t-c-crew-f${lay}` && !s.fl.hired && shot(s, `crew-hire-${lay === 'k' ? 'checkpoint' : 'commit'}-failed`) && (await notice(p)) === null;
      s = await reo(p); s = await key(p, 'e'); f.reopenUnhired = s.step === 't-c-crew' && !s.fl.hired;
      s = await hold(p); f.retryOnce = s.step === 't-c-crew-s0' && s.fl.hired === true && n(s, '雇佣轮机员') === 2;
      await arm(p); s = await click(p, 'act:dismiss'); f.dismissFails = s.step === `t-c-crew-s0-f${lay}` && s.fl.hired === true && (await notice(p)) === STABLE.crew[lay] && shot(s, 'crew-hired-standby');
      s = await reo(p); f.reopenHired = s.step === 't-c-crew-s0' && s.fl.hired === true;
      await arm(p); s = await click(p, 'act:parts'); f.partsFails = s.step === `t-c-crew-s0-f${lay}` && (await notice(p)) === STABLE.crew[lay];
      s = await click(p, 'act:parts'); f.partsRetry = s.step === 't-c-crew-s1' && shot(s, 'crew-player-duty');
      f.money = m(s, 'credits') === '919 CR';
      check(`n36701:${r}:${lay}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // drive commands at both layers: 派工 (no request) / 撤回 at 前往 and at 到岗 (request kept) / 授权 (no job, kit not reserved); F2 / F3 / 退出重进 never succeed
    for (const [arm, lay] of [[fail, 'c'], [failK, 'k']]) {
      const L = lay === 'k' ? 'checkpoint' : 'commit';
      const p = await open(r, '&step=t-c-crew-s0'); let s = await key(p, 'F3'); const f = {};
      f.f3 = s.step === 'c-equipped' && !s.fl.requested;
      await arm(p); s = await hold(p); f.dispatchFails = s.step === `c-equipped-f${lay}` && !s.fl.requested && shot(s, `crew-send-${L}-failed`) && m(s, 'kits') === '柜内 1';
      s = await key(p, 'F2'); f.f2 = s.step === 't-c-crew-s0'; s = await key(p, 'F3'); f.backNoRequest = s.step === 'c-equipped' && !s.fl.requested;
      await arm(p); s = await key(p, 'Enter'); s = await reo(p); f.reopenFirst = s.step === 'r-send-first'; s = await key(p, 'e'); f.reopenNoRequest = s.step === 'c-equipped' && !s.fl.requested;
      s = await hold(p); f.dispatchOnce = s.step === 'c-going' && s.fl.requested === true && n(s, '派轮机员修右推进') === 1;
      await arm(p); s = await click(p, 'act:cancel'); f.goingCancelFails = s.step === `c-going-cancel-f${lay}` && s.fl.requested === true && shot(s, `crew-cancel-${L}-failed`);
      s = await reo(p); f.reopenGoing = s.step === 'c-going' && s.fl.requested === true; s = await nxt(p); f.arrived = s.step === 'c-arrived';
      await arm(p); s = await click(p, 'act:cancel'); f.cancelFails = s.step === `c-arrived-cancel-f${lay}` && s.fl.requested === true && (await notice(p)) === STABLE.drive[lay];
      s = await reo(p); f.reopenRequested = s.step === 'c-arrived' && s.fl.requested === true;
      await arm(p); s = await hold(p); f.authFails = s.step === `c-arrived-auth-f${lay}` && !s.fl.authorized && m(s, 'kits') === '柜内 1' && shot(s, `crew-authorize-${L}-failed`);
      s = await reo(p); s = await key(p, 'e'); f.reopenNoJob = s.step === 'c-arrived' && !s.fl.authorized;
      s = await hold(p); f.authOnce = s.step === 'c-isolate' && s.fl.authorized === true && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留' && !s.fl.requested;
      f.money = m(s, 'credits') === '919 CR';
      check(`driveFail:${r}:${lay}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // MAIN368 native parallel, MAIN369 stages: fails (layer copy where the game shows it, flags kept, nothing logged) -> 退出重进 = before (the
    // captured first screen, then E, for 雇佣 / 派工 / 授权) -> the same button once -> 退出重进 = after; money 919 throughout
    { const M = [['hire', 't-c-crew', 'act:hire', 't-c-crew', 't-c-crew-s0', s => !s.fl.hired, s => s.fl.hired === true, '雇佣轮机员', 'r-hire-first', 'hire'],
        ['dismiss', 't-c-crew-s0', 'act:dismiss', 't-c-crew-s0', 't-c-crew', s => s.fl.hired === true, s => !s.fl.hired, '解约'],
        ['assist', 't-c-crew-s0', 'act:assist', 't-c-crew-s0', 't-c-crew-a0', () => true, () => true, '轮机员负责'], ['standby', 't-c-crew-a0', 'act:standby', 't-c-crew-a0', 't-c-crew-s0', () => true, () => true, '我来维修'],
        ['parts', 't-c-crew-s0', 'act:parts', 't-c-crew-s0', 't-c-crew-s1', () => true, () => true, '授权泵芯'], ['no_parts', 't-c-crew-s1', 'act:noparts', 't-c-crew-s1', 't-c-crew-s0', () => true, () => true, '撤销授权'],
        ['drive_send_starboard', 'c-equipped', 'act:dispatch', 'c-equipped', 'c-going', s => !s.fl.requested && m(s, 'kits') === '柜内 1', s => s.fl.requested === true, '派轮机员修右推进', 'r-send-first', 'send'],
        ['drive_cancel@going', 'c-going', 'act:cancel', 'c-going-cancel', 'c-cancelled', s => s.fl.requested === true, s => !s.fl.requested, '撤回派工', null, 'cancel'],
        ['drive_cancel@arrived', 'c-arrived', 'act:cancel', 'c-arrived-cancel', 'c-cancelled', s => s.fl.requested === true, s => !s.fl.requested, '撤回派工'],
        ['drive_authorize', 'c-arrived', 'act:authorize', 'c-arrived-auth', 'c-isolate', s => !s.fl.authorized && m(s, 'kits') === '柜内 1',
          s => s.fl.authorized === true && m(s, 'kits') === '柜内 1 · 已预留', '授权使用抢修包', 'r-auth-first', 'authorize']];
      for (const [cmd, start, btn, failBase, done, before, after, line, first, orig] of M) for (const [arm, lay] of [[fail, 'c'], [failK, 'k']]) {
        const grp = cmd.startsWith('drive') ? 'drive' : 'crew'; const p = await open(r, `&step=${start}`); const f = {}; await arm(p); let s = await click(p, btn);
        const shown = orig ? shot(s, `crew-${orig}-${lay === 'k' ? 'checkpoint' : 'commit'}-failed`) && (await notice(p)) === null : (await notice(p)) === STABLE[grp][lay];
        f.fails = s.step === `${failBase}-f${lay}` && before(s) && shown && n(s, line) === 0 && m(s, 'credits') === '919 CR';
        s = await reo(p); if (first) { f.firstScreen = s.step === first && before(s); s = await key(p, 'e'); }
        f.failedReopen = s.step === start && before(s) && n(s, line) === 0;
        s = await click(p, btn); f.once = s.step === done && after(s) && n(s, line) === 1;
        s = await reo(p); f.successReopen = s.step === (D.states[done].reopen || done) && after(s) && n(s, line) === 1 && m(s, 'credits') === '919 CR';
        check(`native:${r}:${cmd}:${lay}`, Object.values(f).every(v => v === true), f); await p.close(); } }
    // repeated input: double click 解约 / 撤回派工 / 授权使用抢修包 = once; held Enter 授权泵芯 = once; held Enter while a failure is armed = one failure, no success
    { const f = {}; let p = await open(r, '&step=t-c-crew-s0'); let s = await dbl(p, 'act:dismiss');
      f.dismissDouble = s.step === 't-c-crew' && !s.fl.hired && n(s, '解约') === 1; await p.close();
      p = await open(r, '&step=c-arrived'); s = await dbl(p, 'act:cancel'); f.cancelDouble = s.step === 'c-cancelled' && !s.fl.requested && n(s, '撤回派工') === 1; await p.close();
      p = await open(r, '&step=c-going'); s = await dbl(p, 'act:cancel'); f.goingCancelDouble = s.step === 'c-cancelled' && n(s, '撤回派工') === 1; await p.close();
      p = await open(r, '&step=c-arrived'); s = await dbl(p, 'act:authorize'); f.authDouble = s.step === 'c-isolate' && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留'; await p.close();
      p = await open(r, '&step=t-c-crew-s0'); s = await hold(p); f.partsHeld = s.step === 't-c-crew-s1' && n(s, '授权泵芯') === 1;
      await fail(p); s = await hold(p); f.noPartsHeldFailOnce = s.step === 't-c-crew-s1-fc' && n(s, '撤销授权') === 0;
      s = await hold(p); f.noPartsHeldRetryOnce = s.step === 't-c-crew-s0' && n(s, '撤销授权') === 1; await p.close();
      p = await open(r, '&step=c-equipped'); await failK(p); s = await hold(p); f.dispatchHeldFailOnce = s.step === 'c-equipped-fk' && !s.fl.requested && n(s, '派轮机员修右推进') === 0;
      s = await hold(p); f.dispatchHeldRetryOnce = s.step === 'c-going' && n(s, '派轮机员修右推进') === 1; await p.close();
      p = await open(r, '&step=r-hire-first'); s = await hold(p, 'e'); f.enterHeldOnce = s.step === 't-c-crew' && n(s, '进入船内 · E') === 1; await p.close();
      check(`repeatInput:${r}`, Object.values(f).every(v => v === true), f); }
    // MAIN368: worker-completion failures only - engineer (F3 重试保存) and player after 接手 (console 1 重试保存); the kit stays reserved, retry once;
    // the worker switch never turns a command into a failure
    { const p = await open(r, '&step=c-bypass'); await failW(p); let s = await nxt(p); const f = {};
      f.engineerFails = s.step === 'c-bypass-wfail' && m(s, 'kits') === '柜内 1 · 已预留' && JSON.stringify(s.hots) === JSON.stringify(['act:crewretry']) && shot1(s, 'worker-completion-failed');
      s = await hold(p); f.engineerRetryOnce = s.step === 'c-done-x' && n(s, '重试保存') === 1 && m(s, 'kits') === '柜内 0' && shot1(s, 'worker-completion-retried');
      const q = await open(r, '&step=c-taken'); await failW(q); let t = await key(q, '1');
      f.playerFails = t.step === 'c-taken-wfail' && m(t, 'kits') === '柜内 1 · 已预留' && JSON.stringify(t.hots) === JSON.stringify(['act:retry']) && shot2(t, 'player-completion-failed');
      t = await hold(q, '1'); f.playerRetryOnce = t.step === 'c-tretried' && n(t, '1 重试保存') === 1 && m(t, 'kits') === '柜内 0';
      const u = await open(r, '&step=c-equipped'); await failW(u); const v = await key(u, 'Enter'); f.commandUnaffected = v.step === 'c-going';
      const w = await open(r, '&step=c-isolate'); await failW(w); const x = await nxt(w); f.isolateIsNotCompletion = x.step === 'c-bypass';
      check(`workerFail:${r}`, Object.values(f).every(x_ => x_ === true), f); await p.close(); await q.close(); await u.close(); await w.close(); }
    { const p = await open(r, '&step=c-arrived'); await fail(p); let s = await click(p, 'act:cancel'); s = await click(p, 'act:cancel');
      const a = s.step === 'c-cancelled' && !s.fl.requested && n(s, '撤回派工') === 1;
      const q = await open(r, '&step=c-equipped-fc'); let t = await dbl(q, 'act:dispatch');
      check(`driveRetryInput:${r}`, a && t.step === 'c-going' && n(t, '派轮机员修右推进') === 1, [s.step, t.step]); await p.close(); await q.close(); }
    { const p = await open(r, '&step=t-c-supply'); const s = await p.evaluate(() => { const b = [...document.querySelectorAll('#card .cact')][0]; return b.textContent; });
      const q = await open(r, '&step=c-choice'); let t = await key(q, 'c'); const a = t.step === 't-c-direct'; t = await cact(q, '返回去向框');
      check(`crewDirect:${r}`, s === '购买 1 件' && a && t.step === 'c-choice', [s, t.step]); await p.close(); await q.close(); }
    // 派人档: to 账本 / 历史, delivery failure kept, paid once
    { const p = await open(r); let s = await jump(p, '派人档 · 到岗接手'); const f = {};
      f.start = s.step === 'c-equipped' && m(s, 'run') === '派人档' && m(s, 'credits') === '919 CR';
      s = await key(p, 'Enter'); f.going = s.step === 'c-going'; s = await click(p, 'act:cancel'); f.cancel = s.step === 'c-cancelled' && m(s, 'kits') === '柜内 1';
      s = await key(p, 'Enter'); s = await nxt(p); s = await hold(p); f.authorizeOnce = s.step === 'c-isolate' && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留';
      s = await key(p, 'Enter'); f.noPrimaryWhileIsolating = s.step === 'c-isolate'; s = await nxt(p);
      s = await key(p, 'Enter'); f.noPrimaryWhileWorking = s.step === 'c-bypass';
      s = await click(p, 'act:takeover'); f.console = s.step === 'c-console';
      s = await hold(p, '1'); f.takeoverOnce = s.step === 'c-taken' && n(s, '1 接手抢修') === 1 && m(s, 'drive') === '0% · 已隔离';
      s = await key(p, '1'); f.installOnce = s.step === 'c-tdone' && n(s, '1 接通应急旁路') === 1 && m(s, 'kits') === '柜内 0' && m(s, 'credits') === '919 CR';
      s = await key(p, 'Escape'); f.leaveConsole = s.step === 'c-done-x';
      s = await key(p, 'F2'); s = await key(p, 'Enter'); f.depart = s.step === 't-crew-depart' && m(s, 'credits') === '839 CR';
      s = await nxt(p); f.landed = s.step === 't-crew-landed' && m(s, 'credits') === '839 CR'; s = await key(p, 'e'); f.arrive = s.step === 't-crew-arrive' && m(s, 'credits') === '839 CR';
      await fail(p); s = await key(p, 'Enter'); f.notSaved = s.step === 't-crew-fail' && !s.fl.cpaid && m(s, 'credits') === '839 CR';
      s = await reo(p); f.reopenLanded = s.step === 't-crew-arrive' && !s.fl.cpaid;
      s = await hold(p); f.deliverOnce = s.step === 't-crew-unload' && s.fl.cpaid && n(s, '交付并卸货') === 1 && m(s, 'credits') === '2456 CR';
      s = await key(p, '5'); f.ledger = s.step === 'c-ledger' && m(s, 'credits') === '2456 CR' && m(s, 'order').includes('1446');
      s = await click(p, 'hist'); f.hist = s.step === 'c-history'; s = await click(p, 'hist'); f.histBack = s.step === 'c-ledger';
      s = await reo(p); f.reopenSettled = s.step === 'r-settled-first' && n(s, '交付并卸货') === 1 && m(s, 'credits') === '2456 CR'; s = await key(p, 'e'); f.backToLedger = s.step === 'c-ledger';
      check(`crew:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    { const p = await open(r, '&step=t-crew-fail'); let s = await key(p, 'Enter'); check(`crewRetry:${r}`, s.step === 't-crew-unload' && n(s, '重试交付') === 1, s); await p.close(); }
    // N365-01: digit 5 on the unload cards = the 账本 5 button, held once, nothing paid again
    for (const [from, to, cr] of [['t-unload', 'l-settled', '2536 CR'], ['t-crew-unload', 'c-ledger', '2456 CR']]) {
      const p = await open(r, `&step=${from}`); const s = await hold(p, '5');
      check(`digit5:${r}:${from}`, s.step === to && n(s, '账本 5') === 1 && m(s, 'credits') === cr && n(s, '交付并卸货') === 0, s); await p.close(); }
    // 退出重进: 示意 where no reload first screen was captured; the 结算档 ledger and the three Crew368 first screens are captures
    { const p = await open(r, '&step=c-patched', false); let s = await reo(p); const a = s.step === 'c-patched' && s.src === '示意（重进首屏未拍，显示同一时刻画面）';
      s = await key(p, 'F2'); const b = s.step === 'c-stopover' && s.src.startsWith('工程原图（派人档');
      const q = await open(r, '&step=l-history', false); let t = await reo(q); const c = t.step === 'l-settled' && t.src === '工程原图（结算档）';
      const u = await open(r, '&step=c-history', false); let v = await reo(u); const d = v.step === 'r-settled-first' && v.src === '工程原图（派人档历史链 · 新进程首屏，外视角；拍于结算后）';
      const w = await open(r, '&step=c-arrived-auth-fk', false); let x = await reo(w); const e = x.step === 'r-auth-first' && x.src === '工程原图（验收档 Crew368 · 新进程首屏，外视角；拍于授权写盘拒写后）';
      x = await key(w, 'e'); const g = x.step === 'c-arrived' && x.src.startsWith('工程原图（派人档');
      check(`reopenLabel:${r}`, a && b && c && d && e && g, [a, b, c, d, e, g, s.src, t.src, v.src, x.src]); await p.close(); await q.close(); await u.close(); await w.close(); }
    { const p = await open(r, '&step=c-bypass'); let s = await nxt(p); check(`crewNoTakeover:${r}`, s.step === 'c-patched' && m(s, 'kits') === '柜内 0', s); await p.close(); }
    { const p = await open(r, '&step=c-console'); let s = await click(p, 'dev:1'); const a = s.step === 'c-taken'; s = await click(p, 'dev:1');
      check(`consoleClicks:${r}`, a && s.step === 'c-tdone', s); await p.close(); }
    // MAIN371: the Session371 originals in place - worker branch and takeover branch to their completed states, captured first screens, E back,
    // F2 to 派人档 at the same numbers; 1080 接手后诊断台 = 验收档 original, 720 = 364-derived frame on the 派人档 row; c-taken-wfail stays 示意
    { const f = {}; let p = await open(r, '&step=c-bypass', false); await failW(p); let s = await nxt(p);
      f.wfail = s.step === 'c-bypass-wfail' && shot1(s, 'worker-completion-failed') && row(s, '档') === XRUN && row(s, '抢修包') === '柜内 1 · 已预留' && row(s, '右推进') === '0% · 正在接通旁路';
      s = await key(p, 'Enter'); f.retryOnce = s.step === 'c-done-x' && n(s, '重试保存') === 1 && row(s, '右推进') === '83% · 临修' && s.src.startsWith('工程原图（验收档');
      s = await reo(p); f.wFirst = s.step === 'r-wdone-first' && shot1(s, 'worker-completed-reopen-first') && s.src === '工程原图（验收档 · 新进程首屏，外视角；拍于轮机员完工后）';
      s = await key(p, 'e'); f.wBack = s.step === 'c-done-x';
      s = await key(p, 'F2'); f.switch = s.step === 'c-stopover' && row(s, '档') === '派人档' && row(s, '余额') === '919 CR' && row(s, '抢修包') === '柜内 0'; await p.close();
      p = await open(r, '&step=c-console', false); s = await key(p, '1');
      f.taken = s.step === 'c-taken' && shot2(s, 'takeover-console-12') && row(s, '档') === XRUN && s.src === '工程原图（验收档 · 接手后诊断台）';
      s = await key(p, '1'); f.tdone = s.step === 'c-tdone' && shot1(s, 'takeover-completed-console') && row(s, '档') === XRUN;
      s = await reo(p); f.tFirst = s.step === 'r-tdone-first' && shot1(s, 'takeover-completed-reopen-first'); s = await key(p, 'e'); f.tBack = s.step === 'c-done-x' && n(s, '1 接通应急旁路') === 1;
      await p.close(); p = await open(r, '&step=c-tdone'); s = await key(p, 'e'); f.eNotLeave = s.step === 'c-tdone'; s = await key(p, 'Enter'); f.noPrimary = s.step === 'c-tdone'; await p.close();
      // MAIN372: 玩家本人完工写盘失败 (its own original, not the engineer's) -> held 1 重试保存 once -> completed console -> its real first screen -> E -> F3
      p = await open(r, '&step=c-console', false); s = await key(p, '1'); await failW(p); s = await key(p, '1');
      f.playerFail = s.step === 'c-taken-wfail' && shot2(s, 'player-completion-failed') && row(s, '档') === XRUN && row(s, '抢修包') === '柜内 1 · 已预留' && row(s, '右推进') === '0% · 正在接通旁路'
        && JSON.stringify(s.hots) === JSON.stringify(['act:retry']) && !s.img.includes('worker-completion-failed');
      s = await hold(p, '1'); f.playerRetryOnce = s.step === 'c-tretried' && shot2(s, 'player-completion-retried') && n(s, '1 重试保存') === 1 && row(s, '抢修包') === '柜内 0' && row(s, '右推进') === '83% · 临修';
      s = await reo(p); f.pFirst = s.step === 'r-tretried-first' && shot2(s, 'player-completed-reopen-first') && s.src === '工程原图（验收档 · 新进程首屏，外视角；拍于玩家本人完工后）';
      s = await key(p, 'e'); f.pBack = s.step === 'c-done-x' && n(s, '1 重试保存') === 1; s = await key(p, 'F2'); f.pSwitch = s.step === 'c-stopover' && row(s, '档') === '派人档'; await p.close();
      p = await open(r, '&step=c-tretried'); s = await key(p, 'Escape'); f.tretriedEsc = s.step === 'c-done-x'; await p.close();
      check(`n372:${r}`, Object.values(f).every(v => v === true), f); }
    // MAIN373: the historical chain at 石脊 on its own Session373 originals - 落坪 → E → 到港 → 交付写盘失败 → 重试交付 once → 卸货中 → 离架 → 入库归位 → 卸完 →
    // 账本 5 → 结算单 ↔ 历史 → 退出重进 = real settled first screen → E → 账本; amounts 839 → 2456 only, never the 919 / 2536 saves
    { const p = await open(r, '&step=t-crew-depart', false); let s = await nxt(p); const f = {}; const seen = new Set();
      const note = q => { seen.add(row(q, '余额')); return q; };
      f.landed = note(s).step === 't-crew-landed' && shot3(s, 'mine-landed') && row(s, '档') === '派人档' && row(s, '余额') === '839 CR';
      s = note(await key(p, 'e')); f.arrived = s.step === 't-crew-arrive' && shot3(s, 'mine-arrived');
      await fail(p); s = note(await key(p, 'Enter')); f.failed = s.step === 't-crew-fail' && shot3(s, 'mine-delivery-failed') && !s.fl.cpaid && row(s, '余额') === '839 CR';
      s = note(await hold(p)); f.retryOnce = s.step === 't-crew-unload' && shot3(s, 'mine-unloading') && n(s, '重试交付') === 1 && n(s, '交付并卸货') === 0 && row(s, '余额') === '2456 CR';
      s = note(await nxt(p)); f.transit = s.step === 't-crew-transit' && shot3(s, 'mine-cargo-in-transit'); s = note(await nxt(p)); f.returning = s.step === 't-crew-returning' && shot3(s, 'mine-cargo-returning');
      s = note(await nxt(p)); f.ready = s.step === 't-crew-ready' && shot3(s, 'mine-unloaded-ready'); s = note(await key(p, '5')); f.ledger = s.step === 'c-ledger' && n(s, '账本 5') === 1;
      s = note(await click(p, 'act:receipt')); f.receipt = s.step === 'c-receipt' && shot3(s, 'mine-BR001-receipt'); s = note(await click(p, 'hist')); f.both = s.step === 'c-receipt-history' && shot3(s, 'mine-settlement-history');
      s = note(await click(p, 'act:receipt')); f.histOnly = s.step === 'c-history'; s = note(await click(p, 'act:receipt')); f.bothAgain = s.step === 'c-receipt-history';
      s = note(await reo(p)); f.first = s.step === 'r-settled-first' && shot3(s, 'mine-settled-reopen-first') && s.src === '工程原图（派人档历史链 · 新进程首屏，外视角；拍于结算后）';
      s = note(await key(p, 'e')); f.back = s.step === 'c-ledger' && n(s, '重试交付') === 1 && n(s, '交付并卸货') === 0;
      f.amounts = [...seen].sort().join() === ['2456 CR', '839 CR'].join(); await p.close();
      const q = await open(r, '&step=t-crew-landed'); let t = await hold(q); f.landedDeliverOnce = t.step === 't-crew-unload' && n(t, '交付并卸货') === 1; await q.close();
      check(`n373:${r}`, Object.values(f).every(v => v === true), f); }
    { const p = await open(r, '&step=c-console'); const s = await key(p, 'Escape'); check(`consoleEsc:${r}`, s.step === 'c-bypass', s); await p.close(); }
    { const p = await open(r, '&step=p-choice'); let s = await key(p, 'c'); const a = s.step === 't-direct'; s = await cact(p, '返回去向框');
      check(`direct:${r}`, a && s.step === 'p-choice', s); await p.close(); }
    { const p = await open(r, '&step=p-inspect'); const s = await key(p, '6'); check(`digit6:${r}`, s.step === 'p-supply', s); await p.close(); }
    { const p = await open(r, '&step=p-damaged'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open(r, '&step=t-crew-arrive'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.getAttribute('aria-label'));
      const u = await open(r, '&step=r-send-first'); const v = await key(u, 'c'); const w = await key(u, 'Enter');
      check(`keyboard:${r}`, a === 'act:helm' && t === '交付并卸货' && v.step === 'r-send-first' && w.step === 'r-send-first', { a, t, v: v.step, w: w.step }); await p.close(); await q.close(); await u.close(); }
    { const p = await open(r, '&step=c-patched', false); const s1 = await S(p); await p.evaluate(() => __jump('派人档 · 到岗接手')); await loaded(p);
      await p.evaluate(() => { history.replaceState(null, '', location.search.replace('c-patched', 'c-console')); }); await p.reload(); await p.waitForFunction(() => window.__ready); await loaded(p); const s2 = await S(p);
      const q = await open(r, '&step=l-settled', false); const s3 = await S(q);
      check(`labels:${r}`, s1.src === (r === 720 ? '工程原图（派人档 · 720 轮机员做完）' : '工程原图（派人档 · 1080 玩家接手）') &&
        s2.src === (r === 720 ? '派生（1080 接手原图缩放）' : '工程原图（派人档 · 1080 玩家接手）') && s3.src === '工程原图（结算档）', [s1.src, s2.src, s3.src]);
      await p.close(); await q.close(); }
  }
  await browser.close();
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && !errors.length, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'r13-shots.json'), JSON.stringify(res, null, 1)); console.log('R13_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.slice(0, 10).join('\n'));
})();

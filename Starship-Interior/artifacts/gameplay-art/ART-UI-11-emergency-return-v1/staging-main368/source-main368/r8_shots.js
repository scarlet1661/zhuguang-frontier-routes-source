// ART-UI-11 MAIN368 · 受损返港补件到交付（派工拒写恢复 · 原生对照） (Claude): drives session.html at 720p / 1080p.
//   MAIN368: the native CPU matrix in parallel (Crew368 reopen.json): all 9 commands x checkpoint / commit - failed then 退出重进 = before,
//     the same button once, 退出重进 = after; repeated input (double click, held Enter, held Enter while a failure is armed) never acts twice.
//   MAIN367: N367-01 as one continuous run per tier - 雇佣 -> 解约 (hired cleared) -> 雇佣 not saved (still unhired) -> 退出重进 (unhired) ->
//     retry (hired, once) -> 解约 not saved (still hired) -> 退出重进 (hired); every crew and drive command fails at its checkpoint and at its commit
//     with the contract copy and changes nothing: 派工 no request, 撤回 request kept, 授权 no job and the kit not reserved; F2 / F3 and 退出重进
//     after a failure do not succeed; the same button (mouse, Enter, held, double click) then succeeds once.
//   MAIN366: the 派人档 is one whole transport on its own run - 受损 -> 去向框 (选启明港, held C once) -> 续航 -> 船坞 (确认彻修 only explains) ->
//     补给 6 (card) -> 写盘失败一次: not saved (1010, 柜内 0) -> held Enter buys once (919) -> 船员 4 (digit = button) -> 雇佣轮机员 -> 柜内 1 件 (MAIN364);
//     its pictures are MAIN364 originals or their derivations only (main line from ../staging-main363, 派人档 from ../staging-main364 or local).
// MAIN364:
//   every state: its frame (main line from ../staging-main363/player, 派人档 local) at the tier size, hot areas where the build put them, inside,
//   apart; cards show their actions; the side panel shows the state's money row and where its picture comes from;
//   main line (one save, 2536): as MAIN363, plus 石脊 交付 with 写盘失败一次: not saved (919, nothing paid) -> 重试交付 once -> 账本;
//   派人档: 派轮机员 -> 撤回 -> 派 -> held Enter authorizes once -> Enter does nothing while the engineer works -> 离座接手 -> held 1 接手抢修 once ->
//     1 接通应急旁路 -> 柜内 0 -> 续运 (839) -> 石脊 -> 写盘失败一次: not saved -> 退出重进 = still landed, nothing paid -> held Enter delivers once ->
//     账本 2456 -> 历史流水 -> 退出重进 = same ledger; not taking over: time -> 柜内 0; labels say 720 = 轮机员做完, 1080 = 玩家接手;
//   no 派人档 state shows a 自修档 balance and back; Esc leaves the console; C on 交付地 = 带伤直达; digit 6 = 补给; Tab;
//   N365-01: held digit 5 on both unload cards = 账本 5, once; after 退出重进 the label says 示意 except on the reload-captured 结算档 ledger.
// Usage: node r4_shots.js <playwright-core dir> <edge exe> <work or package dir> <out dir>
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
  const fail = p => p.evaluate(() => __failOnce());
  const failK = p => p.evaluate(() => __failCheckpoint());
  const failW = p => p.evaluate(() => __failWorker());
  const notice = p => p.evaluate(() => { const b = document.querySelector('#card .cnotice'); return b ? b.textContent : null; });
  const withCard = async (p, s) => { s.cards = await p.evaluate(() => { const t = document.querySelector('#card .tcard'); return t ? t.textContent : ''; }); return s; };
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
      const where = st.kind === 'text' || (id.startsWith('c-') ? /^\.\.\/staging-main36[46]\/player\/c-/.test(want) : want.startsWith('../staging-main363/player/'));
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized && where, { step: s.step, img: s.img, want, rects: rects.length, nk, nat, overlap: !apart });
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
      await fail(p); s = await key(p, 'Enter'); f.hireNotSaved = s.step === 't-c-crew-fc' && !s.fl.hired && s.acts[0] === '雇佣轮机员';
      s = await hold(p); f.hireOnce = s.step === 't-c-crew-s0' && s.fl.hired && n(s, '雇佣轮机员') === 1 && m(s, 'credits') === '919 CR';
      s = await key(p, 'F3'); f.f3 = s.step === 'c-equipped' && m(s, 'credits') === '919 CR';
      check(`crewReturn:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // 船员 4: 职责 / 泵芯 (cold chain) toggles, 解约 and re-hire, all 0 CR; hire double click once; unsaved hire then 退出重进 = 空缺
    { const p = await open(r, '&step=t-c-crew-s0'); let s = await S(p); const f = {};
      f.s0 = JSON.stringify(s.acts) === JSON.stringify(['授权泵芯', '轮机员负责', '解约', '作业 F3']);
      s = await cact(p, '轮机员负责'); f.a0 = s.step === 't-c-crew-a0' && s.acts.includes('我来维修') && !s.acts.includes('轮机员负责');
      s = await cact(p, '授权泵芯'); f.a1 = s.step === 't-c-crew-a1' && s.acts[0] === '撤销授权';
      s = await cact(p, '我来维修'); f.s1 = s.step === 't-c-crew-s1'; s = await cact(p, '撤销授权'); f.back = s.step === 't-c-crew-s0';
      s = await cact(p, '解约'); f.dismiss = s.step === 't-c-crew' && s.acts[0] === '雇佣轮机员'; s = await hold(p); f.rehire = s.step === 't-c-crew-s0';
      f.money = ['t-c-crew-a0', 't-c-crew-a1', 't-c-crew-s1'].every(k => D.money[D.states[k].at].credits === '919 CR') && m(s, 'credits') === '919 CR';
      f.noDriveHere = !s.acts.some(a => a.includes('抢修包') || a.includes('派轮机员'));
      check(`crewPage:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    { const p = await open(r, '&step=t-c-crew'); await p.locator('#card .cact', { hasText: '雇佣轮机员' }).first().dblclick(); await p.waitForTimeout(60); await loaded(p); let s = await S(p);
      const a = s.step === 't-c-crew-s0' && n(s, '雇佣轮机员') === 1;
      const q = await open(r, '&step=t-c-crew'); await fail(q); let t = await key(q, 'Enter'); t = await reo(q);
      check(`hireDoubleAndReopen:${r}`, a && t.step === 't-c-crew' && !t.fl.hired, [s.step, t.step]); await p.close(); await q.close(); }
    // N367-01: one continuous run - hire, dismiss, hire not saved, reopen, retry, dismiss not saved, reopen
    for (const [arm, lay, copy] of [[fail, 'c', '保存失败，本次操作未生效。'], [failK, 'k', '保存失败，船员指令未生效。']]) {
      const p = await open(r, '&step=t-c-crew'); let s = await key(p, 'Enter'); const f = {};
      f.hired = s.step === 't-c-crew-s0' && s.fl.hired === true;
      s = await cact(p, '解约'); f.dismissClears = s.step === 't-c-crew' && !s.fl.hired;
      await arm(p); s = await withCard(p, await key(p, 'Enter')); f.hireFails = s.step === `t-c-crew-f${lay}` && !s.fl.hired && s.cards.includes(copy);
      s = await reo(p); f.reopenUnhired = s.step === 't-c-crew' && !s.fl.hired;
      s = await hold(p); f.retryOnce = s.step === 't-c-crew-s0' && s.fl.hired === true && n(s, '雇佣轮机员') === 2;
      await arm(p); s = await withCard(p, await cact(p, '解约')); f.dismissFails = s.step === `t-c-crew-s0-f${lay}` && s.fl.hired === true && s.cards.includes(copy) && s.cards.includes('轮机员 · 冷链维修　在岗');
      s = await reo(p); f.reopenHired = s.step === 't-c-crew-s0' && s.fl.hired === true;
      await arm(p); s = await withCard(p, await cact(p, '授权泵芯')); f.partsFails = s.step === `t-c-crew-s0-f${lay}` && s.cards.includes('材料　未授权');
      s = await withCard(p, await cact(p, '授权泵芯')); f.partsRetry = s.step === 't-c-crew-s1' && s.cards.includes('单次额度　120 CR');
      f.money = m(s, 'credits') === '919 CR';
      check(`n36701:${r}:${lay}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // drive commands: 派工 / 撤回 / 授权 fail at the checkpoint and at the commit; nothing changes; F2 / F3 / 退出重进 do not succeed; retry once
    for (const [arm, lay, copy] of [[fail, 'c', '保存失败，本次操作未生效。'], [failK, 'k', '保存失败，航行已暂停。']]) {
      const p = await open(r, '&step=t-c-crew-s0'); let s = await key(p, 'F3'); const f = {};
      f.f3 = s.step === 'c-equipped' && !s.fl.requested;
      await arm(p); s = await hold(p); f.dispatchFails = s.step === `c-equipped-f${lay}` && !s.fl.requested && (await notice(p)) === copy && m(s, 'kits') === '柜内 1';
      s = await key(p, 'F2'); f.f2 = s.step === 't-c-crew-s0'; s = await key(p, 'F3'); f.backNoRequest = s.step === 'c-equipped' && !s.fl.requested;
      await arm(p); s = await key(p, 'Enter'); s = await reo(p); f.reopenNoRequest = s.step === 'c-equipped' && !s.fl.requested;
      s = await hold(p); f.dispatchOnce = s.step === 'c-arrived' && s.fl.requested === true && n(s, '派轮机员修右推进') === 1;
      await arm(p); s = await click(p, 'act:cancel'); f.cancelFails = s.step === `c-arrived-cancel-f${lay}` && s.fl.requested === true && (await notice(p)) === copy;
      s = await reo(p); f.reopenRequested = s.step === 'c-arrived' && s.fl.requested === true;
      await arm(p); s = await hold(p); f.authFails = s.step === `c-arrived-auth-f${lay}` && !s.fl.authorized && m(s, 'kits') === '柜内 1' && (await notice(p)) === copy;
      s = await reo(p); f.reopenNoJob = s.step === 'c-arrived' && !s.fl.authorized;
      s = await hold(p); f.authOnce = s.step === 'c-bypass' && s.fl.authorized === true && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留' && !s.fl.requested;
      f.money = m(s, 'credits') === '919 CR';
      check(`driveFail:${r}:${lay}`, Object.values(f).every(v => v === true), f); await p.close(); }
    // MAIN368 native parallel (Crew368 reopen.json): every command x layer on one page - fails (copy of its layer, flags kept, nothing logged) ->
    // 退出重进 = the state before the command -> the same button succeeds once -> 退出重进 = the new state; money 919 throughout
    { const M = [['hire', 't-c-crew', '雇佣轮机员', 't-c-crew', 't-c-crew-s0', s => !s.fl.hired, s => s.fl.hired === true],
        ['dismiss', 't-c-crew-s0', '解约', 't-c-crew-s0', 't-c-crew', s => s.fl.hired === true, s => !s.fl.hired],
        ['assist', 't-c-crew-s0', '轮机员负责', 't-c-crew-s0', 't-c-crew-a0'], ['standby', 't-c-crew-a0', '我来维修', 't-c-crew-a0', 't-c-crew-s0'],
        ['parts', 't-c-crew-s0', '授权泵芯', 't-c-crew-s0', 't-c-crew-s1'], ['no_parts', 't-c-crew-s1', '撤销授权', 't-c-crew-s1', 't-c-crew-s0'],
        ['drive_send_starboard', 'c-equipped', 'act:dispatch', 'c-equipped', 'c-arrived', s => !s.fl.requested && m(s, 'kits') === '柜内 1', s => s.fl.requested === true, '派轮机员修右推进'],
        ['drive_cancel', 'c-arrived', 'act:cancel', 'c-arrived-cancel', 'c-equipped', s => s.fl.requested === true, s => !s.fl.requested, '撤回派工'],
        ['drive_authorize', 'c-arrived', 'act:authorize', 'c-arrived-auth', 'c-bypass', s => !s.fl.authorized && m(s, 'kits') === '柜内 1',
          s => s.fl.authorized === true && m(s, 'kits') === '柜内 1 · 已预留', '授权使用抢修包']];
      const COPYK = { crew: { c: '保存失败，本次操作未生效。', k: '保存失败，船员指令未生效。' }, drive: { c: '保存失败，本次操作未生效。', k: '保存失败，航行已暂停。' } };
      for (const [cmd, start, btn, failBase, done, before = () => true, after = () => true, line = btn] of M) for (const [arm, lay] of [[fail, 'c'], [failK, 'k']]) {
        const drive = cmd.startsWith('drive'); const press = q => btn.startsWith('act:') ? click(q, btn) : cact(q, btn);
        const p = await open(r, `&step=${start}`); const f = {}; await arm(p); let s = await withCard(p, await press(p));
        const copy = COPYK[drive ? 'drive' : 'crew'][lay]; const shown = drive ? (await notice(p)) === copy : s.cards.includes(copy);
        f.fails = s.step === `${failBase}-f${lay}` && before(s) && shown && n(s, line) === 0 && m(s, 'credits') === '919 CR';
        s = await reo(p); f.failedReopen = s.step === start && before(s) && n(s, line) === 0;
        s = await press(p); f.once = s.step === done && after(s) && n(s, line) === 1;
        s = await reo(p); f.successReopen = s.step === done && after(s) && n(s, line) === 1 && m(s, 'credits') === '919 CR';
        check(`native:${r}:${cmd}:${lay}`, Object.values(f).every(v => v === true), f); await p.close(); } }
    // repeated input: double click 解约 / 撤回派工 / 授权使用抢修包 = once; held Enter 授权泵芯 = once; held Enter while a failure is armed = one failure, no success
    { const f = {}; let p = await open(r, '&step=t-c-crew-s0');
      await p.locator('#card .cact', { hasText: '解约' }).first().dblclick(); await p.waitForTimeout(60); await loaded(p); let s = await S(p);
      f.dismissDouble = s.step === 't-c-crew' && !s.fl.hired && n(s, '解约') === 1; await p.close();
      p = await open(r, '&step=c-arrived'); s = await dbl(p, 'act:cancel'); f.cancelDouble = s.step === 'c-equipped' && !s.fl.requested && n(s, '撤回派工') === 1; await p.close();
      p = await open(r, '&step=c-arrived'); s = await dbl(p, 'act:authorize'); f.authDouble = s.step === 'c-bypass' && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留'; await p.close();
      p = await open(r, '&step=t-c-crew-s0'); s = await hold(p); f.partsHeld = s.step === 't-c-crew-s1' && n(s, '授权泵芯') === 1;
      await fail(p); s = await hold(p); f.noPartsHeldFailOnce = s.step === 't-c-crew-s1-fc' && n(s, '撤销授权') === 0;
      s = await hold(p); f.noPartsHeldRetryOnce = s.step === 't-c-crew-s0' && n(s, '撤销授权') === 1; await p.close();
      p = await open(r, '&step=c-equipped'); await failK(p); s = await hold(p); f.dispatchHeldFailOnce = s.step === 'c-equipped-fk' && !s.fl.requested && n(s, '派轮机员修右推进') === 0;
      s = await hold(p); f.dispatchHeldRetryOnce = s.step === 'c-arrived' && n(s, '派轮机员修右推进') === 1; await p.close();
      check(`repeatInput:${r}`, Object.values(f).every(v => v === true), f); }
    // MAIN368: worker-completion failures only - engineer (F3 重试保存) and player after 接手 (console 1 重试保存); the kit stays reserved, retry once;
    // the worker switch never turns a command into a failure
    { const p = await open(r, '&step=c-bypass'); await failW(p); let s = await nxt(p); const f = {};
      f.engineerFails = s.step === 'c-bypass-wfail' && m(s, 'kits') === '柜内 1 · 已预留' && JSON.stringify(s.acts) === JSON.stringify(['重试保存']);
      s = await hold(p); f.engineerRetryOnce = s.step === 'c-patched' && n(s, '重试保存') === 1 && m(s, 'kits') === '柜内 0';
      const q = await open(r, '&step=c-taken'); await failW(q); let t = await key(q, '1');
      f.playerFails = t.step === 'c-taken-wfail' && m(t, 'kits') === '柜内 1 · 已预留' && t.acts[0] === '1 重试保存';
      t = await hold(q, '1'); f.playerRetryOnce = t.step === 'c-patched' && n(t, '1 重试保存') === 1 && m(t, 'kits') === '柜内 0';
      const u = await open(r, '&step=c-equipped'); await failW(u); const v = await key(u, 'Enter'); f.commandUnaffected = v.step === 'c-arrived';
      check(`workerFail:${r}`, Object.values(f).every(x => x === true), f); await p.close(); await q.close(); await u.close(); }
    { const p = await open(r, '&step=c-arrived'); await fail(p); let s = await click(p, 'act:cancel'); s = await click(p, 'act:cancel');
      const a = s.step === 'c-equipped' && !s.fl.requested && n(s, '撤回派工') === 1;
      const q = await open(r, '&step=c-equipped-fc'); let t = await dbl(q, 'act:dispatch');
      check(`driveRetryInput:${r}`, a && t.step === 'c-arrived' && n(t, '派轮机员修右推进') === 1, [s.step, t.step]); await p.close(); await q.close(); }
    { const p = await open(r, '&step=t-c-supply'); const s = await p.evaluate(() => { const b = [...document.querySelectorAll('#card .cact')][0]; return b.textContent; });
      const q = await open(r, '&step=c-choice'); let t = await key(q, 'c'); const a = t.step === 't-c-direct'; t = await cact(q, '返回去向框');
      check(`crewDirect:${r}`, s === '购买 1 件' && a && t.step === 'c-choice', [s, t.step]); await p.close(); await q.close(); }
    // 派人档: to 账本 / 历史, delivery failure kept, paid once
    { const p = await open(r); let s = await jump(p, '派人档 · 到岗接手'); const f = {};
      f.start = s.step === 'c-equipped' && m(s, 'run') === '派人档' && m(s, 'credits') === '919 CR';
      s = await key(p, 'Enter'); s = await click(p, 'act:cancel'); f.cancel = s.step === 'c-equipped' && m(s, 'kits') === '柜内 1';
      s = await key(p, 'Enter'); s = await hold(p); f.authorizeOnce = s.step === 'c-bypass' && n(s, '授权使用抢修包') === 1 && m(s, 'kits') === '柜内 1 · 已预留';
      s = await key(p, 'Enter'); f.noPrimaryWhileWorking = s.step === 'c-bypass';
      s = await click(p, 'act:takeover'); f.console = s.step === 'c-console';
      s = await hold(p, '1'); f.takeoverOnce = s.step === 'c-taken' && n(s, '1 接手抢修') === 1 && m(s, 'drive') === '0% · 已隔离';
      s = await key(p, '1'); f.installOnce = s.step === 'c-patched' && n(s, '1 接通应急旁路') === 1 && m(s, 'kits') === '柜内 0' && m(s, 'credits') === '919 CR';
      s = await key(p, 'F2'); s = await key(p, 'Enter'); f.depart = s.step === 't-crew-depart' && m(s, 'credits') === '839 CR';
      s = await nxt(p); f.arrive = s.step === 't-crew-arrive' && m(s, 'credits') === '839 CR';
      await fail(p); s = await key(p, 'Enter'); f.notSaved = s.step === 't-crew-fail' && !s.fl.cpaid && m(s, 'credits') === '839 CR';
      s = await reo(p); f.reopenLanded = s.step === 't-crew-arrive' && !s.fl.cpaid;
      s = await hold(p); f.deliverOnce = s.step === 't-crew-unload' && s.fl.cpaid && n(s, '交付并卸货') === 1 && m(s, 'credits') === '2456 CR';
      s = await cact(p, '账本 5'); f.ledger = s.step === 'c-ledger' && m(s, 'credits') === '2456 CR' && m(s, 'order').includes('1446');
      s = await click(p, 'hist'); f.hist = s.step === 'c-history'; s = await click(p, 'hist'); f.histBack = s.step === 'c-ledger';
      s = await reo(p); f.reopenSettled = s.step === 'c-ledger' && n(s, '交付并卸货') === 1 && m(s, 'credits') === '2456 CR';
      check(`crew:${r}`, Object.values(f).every(v => v === true), f); await p.close(); }
    { const p = await open(r, '&step=t-crew-fail'); let s = await key(p, 'Enter'); check(`crewRetry:${r}`, s.step === 't-crew-unload' && n(s, '重试交付') === 1, s); await p.close(); }
    // N365-01: digit 5 on the unload cards = the 账本 5 button, held once, nothing paid again
    for (const [from, to, cr] of [['t-unload', 'l-settled', '2536 CR'], ['t-crew-unload', 'c-ledger', '2456 CR']]) {
      const p = await open(r, `&step=${from}`); const s = await hold(p, '5');
      check(`digit5:${r}:${from}`, s.step === to && n(s, '账本 5') === 1 && m(s, 'credits') === cr && n(s, '交付并卸货') === 0, s); await p.close(); }
    // 退出重进: the picture is 示意 (no reload first screen captured) except the 结算档 ledger, which is a reload capture
    { const p = await open(r, '&step=c-patched', false); let s = await reo(p); const a = s.step === 'c-patched' && s.src === '示意（重进首屏未拍，显示同一时刻画面）';
      s = await key(p, 'F2'); const b = s.step === 'c-stopover' && s.src.startsWith('工程原图（派人档');
      const q = await open(r, '&step=l-history', false); let t = await reo(q); const c = t.step === 'l-settled' && t.src === '工程原图（结算档）';
      const u = await open(r, '&step=c-history', false); let v = await reo(u); const d = v.step === 'c-ledger' && v.src === '示意（重进首屏未拍，显示同一时刻画面）';
      check(`reopenLabel:${r}`, a && b && c && d, [a, b, c, d, s.src, t.src, v.src]); await p.close(); await q.close(); await u.close(); }
    { const p = await open(r, '&step=c-bypass'); let s = await nxt(p); check(`crewNoTakeover:${r}`, s.step === 'c-patched' && m(s, 'kits') === '柜内 0', s); await p.close(); }
    { const p = await open(r, '&step=c-console'); let s = await click(p, 'dev:1'); const a = s.step === 'c-taken'; s = await click(p, 'dev:1');
      check(`consoleClicks:${r}`, a && s.step === 'c-patched', s); await p.close(); }
    { const p = await open(r, '&step=c-console'); const s = await key(p, 'Escape'); check(`consoleEsc:${r}`, s.step === 'c-bypass', s); await p.close(); }
    { const p = await open(r, '&step=p-choice'); let s = await key(p, 'c'); const a = s.step === 't-direct'; s = await cact(p, '返回去向框');
      check(`direct:${r}`, a && s.step === 'p-choice', s); await p.close(); }
    { const p = await open(r, '&step=p-inspect'); const s = await key(p, '6'); check(`digit6:${r}`, s.step === 'p-supply', s); await p.close(); }
    { const p = await open(r, '&step=p-damaged'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open(r, '&step=t-crew-arrive'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.textContent);
      check(`keyboard:${r}`, a === 'act:helm' && t === '交付并卸货', { a, t }); await p.close(); await q.close(); }
    { const p = await open(r, '&step=c-patched', false); const s1 = await S(p); await p.evaluate(() => __jump('派人档 · 到岗接手')); await loaded(p);
      await p.evaluate(() => { history.replaceState(null, '', location.search.replace('c-patched', 'c-console')); }); await p.reload(); await p.waitForFunction(() => window.__ready); await loaded(p); const s2 = await S(p);
      const q = await open(r, '&step=l-settled', false); const s3 = await S(q);
      check(`labels:${r}`, s1.src === (r === 720 ? '工程原图（派人档 · 720 轮机员做完）' : '工程原图（派人档 · 1080 玩家接手）') &&
        s2.src === (r === 720 ? '派生（1080 接手原图缩放）' : '工程原图（派人档 · 1080 玩家接手）') && s3.src === '工程原图（结算档）', [s1.src, s2.src, s3.src]);
      await p.close(); await q.close(); }
  }
  await browser.close();
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && !errors.length, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'r8-shots.json'), JSON.stringify(res, null, 1)); console.log('R8_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.slice(0, 10).join('\n'));
})();

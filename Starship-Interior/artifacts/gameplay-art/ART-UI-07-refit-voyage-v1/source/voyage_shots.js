// ART-UI-07-REFIT-VOYAGE (Claude): checks and player images of the first medical run after the refit and of the independent fault sample.
//   keyframes/<r>/  the key states (card 1080p / 720p, normal motion, still); reduced/<r>/ the same states reached by presses in reduced
//   motion; clip/ one walk (720p); voyage-check.json. Each state is read the way 玩家界面文案必读 asks: the buttons it offers, the words
//   and numbers its moment needs, nothing that is a note; a normal flight shows the window and no prompt. The helm player images are
//   compared pixel by pixel with rv_helm.py's images in compose_voyage.py.
// Usage: node voyage_shots.js <playwright-core dir> <edge exe> <voyage-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } : { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready);
    await p.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(ok => { i.onload = i.onerror = ok; })))); return p;
  }
  const S = p => p.evaluate(() => { const s = __state(); s.card = s.card.replace(/ /g, ' '); return s; });
  const key = (p, k) => p.evaluate(k => __key(k), k); const act = (p, a) => p.evaluate(a => __act(a), a); const set = (p, o) => p.evaluate(o => __set(o), o);
  const click = (p, sel) => p.locator('#card ' + sel).first().click();
  const imgs = p => p.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(ok => { i.onload = i.onerror = ok; }))));
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => D); await p.close(); return d; })();
  const N = D.normal;
  const STATES = [
    ['n01-orders-accepted', async p => {}],
    ['n02-work-loading', async p => { await click(p, '[data-act="act:load"]'); }],
    ['n03-work-ready', async p => { await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); }],
    ['n04-helm-departed', async p => { await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); await key(p, 'C'); }],
    ['n05-work-in-flight', async p => { await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); await key(p, 'C'); await key(p, 'F3'); }],
    ['n06-helm-arrived', async p => { await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); await key(p, 'C'); await act(p, 'arrive'); }],
    ['n07-work-unloading', async p => { await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); await key(p, 'C'); await act(p, 'arrive'); await key(p, 'Enter'); }],
    ['n08-ledger-settled', async p => { await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); await key(p, 'C'); await act(p, 'arrive'); await key(p, 'Enter'); await act(p, 'unloaded'); }],
    ['f01-helm-fault', async p => { await set(p, { route: 'fault' }); }],
    ['f02-work-fault', async p => { await set(p, { route: 'fault' }); await key(p, 'F3'); }],
    ['f03-helm-over8', async p => { await set(p, { route: 'fault' }); await act(p, 'hot'); }],
    ['f04-work-over8', async p => { await set(p, { route: 'fault' }); await act(p, 'hot'); await key(p, 'F3'); }]];
  const B = (...l) => l.map(x => Array.isArray(x) ? x : [x, true]);
  const HOT = ['tab:helm', 'tab:work'];
  const EXPECT = {
    'n01-orders-accepted': { b: B('一键装货'), has: ['远望站\n交易', '医疗专送', '去向\n启明港', '货量\n4 U', '储运\n冷藏', '报酬\n900 CR', '服务费\n−70 CR', '净收入上限\n830 CR', '已接单'], not: ['已结算'] },
    'n02-work-loading': { b: B(['启航   C', false]), has: ['货舱', '在船   8 / 24 U', '本次装货', '还要装 4 U', '货位 1\n转运中', '货位 4\n8 / 8 U', '货位 3\n未安装', '货位 5\n未安装'] },
    'n03-work-ready': { b: B('启航   C'), has: ['在船   12 / 24 U', '装卸', '已归位', '货位 1\n4 / 8 U', '货位 2\n0 / 8 U'] },
    'n04-helm-departed': { img: 'departed', hots: HOT },
    'n05-work-in-flight': { b: [], has: ['设备', '冷却泵组 C-02\n正常', '推进\n正常', '冷藏货柜\n4.0 °C'], not: ['离座检修', '⚠', '故障'] },
    'n06-helm-arrived': { img: 'arrived', hots: [...HOT, 'tab:dock', 'helm:deliver'] },
    'n07-work-unloading': { b: B(['查看新订单', false], ['启航   C', false]), has: ['本次卸货', '空车取货', '还要卸 4 U  ·  1 个货位', '●   货位 1     4 U', '在船   12 / 24 U'], toast: '结算 +830 CR · 卸货中' },
    'n08-ledger-settled': { b: B('展开历史流水'), has: ['启明港\n交易', '最近结算', '委托净收\n830 CR', '已实现\n830 CR', 'BR-004 结算', '报酬\n+900 CR', '服务费\n−70 CR', '期间净变动\n50 CR', '改装投入\n−700 CR', '当前余额\n2,983 CR', '当前在船成本\n572 CR'], not: ['泵芯', '货损（'] },
    'f01-helm-fault': { img: 'fault', hots: HOT },
    'f02-work-fault': { b: B('离座检修'), has: ['冷却泵组 C-02\n故障', '推进\n正常', '冷藏货柜\n4.0 °C'] },
    'f03-helm-over8': { img: 'over8', hots: HOT },
    'f04-work-over8': { b: B('离座检修'), has: ['冷却泵组 C-02\n故障', '冷藏货柜\n8.0 °C'] } };
  const NOTE_WORDS = ['建议', '样板', '现装', '未实拍', '重绘', '虚线', 'MAIN31', '数值来自', 'Business313', 'Departure310', 'Flight314', '回放', '实拍', '独立'];
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('.panel *,.toast,.tabs *,.bay,.hp,.shot,.hot')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, go] of STATES) { const p = await open(r, `&reduced=${mode}`); await go(p); await imgs(p); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      if (mode === '1') { const X = EXPECT[name];
        const img = X.img ? s.img === `img/helm-${X.img}-${r}.png` && s.card.trim() === '' && JSON.stringify(s.hots) === JSON.stringify(X.hots) : s.img === null;
        const btns = X.img ? s.buttons.length === 0 : JSON.stringify(s.buttons.map(x => [x.t, x.en])) === JSON.stringify(X.b);
        const has = (X.has || []).every(t => s.card.includes(t)), not = (X.not || []).every(t => !s.card.includes(t));
        const toast = X.toast ? s.toast === X.toast : s.toast === null, clean = NOTE_WORDS.every(w => !s.card.includes(w));
        check(`playerImage:${r}:${name}`, img && btns && has && not && toast && clean,
          { img: img || [s.img, s.hots, s.card.slice(0, 80)], btns: btns || s.buttons, has: has || (X.has || []).filter(t => !s.card.includes(t)), not, toast: toast || s.toast, clean: clean || NOTE_WORDS.filter(w => s.card.includes(w)) }); }
      await p.close(); } }
  for (const r of [1080, 720]) {
    // the normal run, pressed through: 一键装货 -> 搬运完成 -> C -> F3 / F1 -> 到港 -> 交付并卸货 (hot spot) -> 搬运完成 -> 账本 / 委托
    { const p = await open(r, '&reduced=1'); let s = await S(p); const start = s.step === 'accepted' && s.bench === 'dock' && s.pri[0] === '一键装货';
      await click(p, '[data-act="act:load"]'); s = await S(p); const loading = s.step === 'loading' && s.bench === 'work';
      await key(p, 'C'); s = await S(p); const cBlocked = s.step === 'loading';
      await act(p, 'loaded'); await key(p, 'C'); s = await S(p); const departed = s.step === 'departed' && s.bench === 'helm' && s.img === `img/helm-departed-${r}.png`;
      await key(p, 'F2'); s = await S(p); const dockShut = s.bench === 'helm';
      await click(p, '[data-act="tab:work"]'); s = await S(p); const toWork = s.bench === 'work' && s.card.includes('冷藏货柜\n4.0 °C') && s.buttons.length === 0;
      await key(p, 'F1'); s = await S(p); const back = s.bench === 'helm' && s.step === 'departed';
      await act(p, 'arrive'); await click(p, '[data-act="helm:deliver"]'); s = await S(p); const delivered = s.step === 'unloading' && s.toast === '结算 +830 CR · 卸货中';
      await act(p, 'unloaded'); s = await S(p); const settled = s.step === 'settled' && s.section === 'ledger' && s.card.includes('当前余额\n2,983 CR');
      await key(p, '2'); s = await S(p); const order = s.card.includes('已结算净收入\n830 CR') && s.buttons.some(b => b.t === '查看新订单' && b.en);
      await key(p, 'F3'); s = await S(p); const stored = s.card.includes('已入库 4 U') && s.card.includes('在船   8 / 24 U');
      check(`chainNormal:${r}`, start && loading && cBlocked && departed && dockShut && toWork && back && delivered && settled && order && stored, { start, loading, cBlocked, departed, dockShut, toWork, back, delivered, settled, order, stored });
      await p.close(); }
    // a normal flight asks nothing: the window frame unchanged, the in-flight bench without a button or a notice
    { const p = await open(r, '&reduced=1'); await click(p, '[data-act="act:load"]'); await act(p, 'loaded'); await key(p, 'C'); let s = await S(p);
      const quietHelm = s.toast === null && s.buttons.length === 0 && s.card.trim() === ''; await key(p, 'F3'); s = await S(p);
      const quietWork = s.toast === null && s.buttons.length === 0 && !s.card.includes('⚠');
      check(`normalFlightQuiet:${r}`, quietHelm && quietWork && N.chance === 0 && N.plan === 'none', { quietHelm, quietWork }); await p.close(); }
    // the independent fault sample: one action at a time - the alarm, the bench entry, the 8 °C note at Mk.1's 51 s
    { const p = await open(r, '&reduced=1&route=fault'); let s = await S(p); const alarm = s.step === 'alarm' && s.img === `img/helm-fault-${r}.png`;
      await key(p, 'F3'); s = await S(p); const entry = JSON.stringify(s.buttons.map(b => [b.t, b.en])) === JSON.stringify([['离座检修', true]]) && s.card.includes('冷藏货柜\n4.0 °C');
      await click(p, '[data-act="interact"]'); s = await S(p); const stays = s.step === 'alarm';
      await act(p, 'hot'); s = await S(p); const over = s.step === 'over8' && s.img === `img/helm-over8-${r}.png`;
      await key(p, 'F3'); s = await S(p); const hot = s.card.includes('冷藏货柜\n8.0 °C') && D.fault.grade1.cross8 > D.fault.grade0.cross8;
      check(`chainFault:${r}`, alarm && entry && stays && over && hot, { alarm, entry, stays, over, hot }); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, go] of STATES) { await set(p, { route: name[0] === 'f' ? 'fault' : 'normal' }); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.o,.act,.toast,.msg,.sub,.line,.nav .it,.tabs span,.bay small,.bay b')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel,.bay')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  // ---------- clip (720p) ----------
  { const dir = mk(path.join(OUT, 'clip')); const p = await open(720, '&reduced=1'); const steps = []; let i = 0;
    const shot = async label => { await imgs(p); const f = path.join(dir, `s${String(i++).padStart(2, '0')}.png`); await p.locator('#card').screenshot({ path: f }); steps.push({ file: path.basename(f), label }); };
    await shot('已接单：一键装货'); await click(p, '[data-act="act:load"]'); await shot('装货：药品 4 U 进 1 号货位'); await act(p, 'loaded'); await shot('已归位：启航 C');
    await key(p, 'C'); await shot('出港：只有窗外'); await key(p, 'F3'); await shot('途中 F3：冷却正常，4.0 °C'); await key(p, 'F1'); await act(p, 'arrive'); await shot('到港：交付并卸货');
    await key(p, 'Enter'); await shot('结算 +830 CR，卸货中'); await act(p, 'unloaded'); await shot('账本：最近结算，余额 2,983 CR');
    await set(p, { route: 'fault' }); await shot('独立故障样本：冷却泵异常'); await key(p, 'F3'); await shot('作业台：离座检修');
    await act(p, 'hot'); await shot('隔热 Mk.1：51 秒才过 8 °C');
    fs.writeFileSync(path.join(dir, 'steps.json'), JSON.stringify(steps, null, 1)); await p.close(); }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'voyage-check.json'), JSON.stringify(res, null, 1));
  console.log('VOYAGE_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

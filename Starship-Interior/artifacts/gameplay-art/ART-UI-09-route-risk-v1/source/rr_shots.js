// ART-UI-09-ROUTE-RISK (Claude): checks and frames of the 接单前选择风险 sample on MAIN312's settled save at 远望.
//   keyframes/<r>/ the key states (card 1080p / 720p, normal motion, still); reduced/<r>/ the same states in reduced motion;
//   risk-check.json. Each state is read the way 玩家界面文案必读 asks: the list shows each order's grade and 净收入上限 for the chosen
//   route; the selected order shows one risk source, the interception chance and the premium inside 报酬, each once; nothing is a note.
//   The quotes are recomputed here from the tariff fields alone (lanes, declared value per U, thresholds) and compared with the page.
// Usage: node rr_shots.js <playwright-core dir> <edge exe> <route-risk-sample.html> <out dir>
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
  // Enter with nothing focused: the amber button (a clicked control keeps focus, and Enter would press it instead)
  const enter = async p => { await p.evaluate(() => document.activeElement && document.activeElement.blur()); await key(p, 'Enter'); };
  // the route is chosen on F1 航线 (MAIN317: the order page only shows it); the sample's tool bar stands in for that page
  const route = (p, id) => p.evaluate(id => __choose(id), id);
  const click = (p, sel) => p.locator('#card ' + sel).first().click();
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => D); await p.close(); return d; })();
  const O = Object.fromEntries(D.offers.map(o => [o.id, o])); const P = D.places;
  const fmt = n => (n < 0 ? '−' : '') + Math.abs(n).toLocaleString('en-US');
  // ---------- the tariff, recomputed from its fields only ----------
  const lane = (a, b) => D.lanes[[a, b].sort().join('-')];
  const tq = (o, to) => { const x = lane(D.dock, to); const declared = (D.unitValue[o.id] ?? D.unitValue['*']) * o.units;
    const vp = declared >= 5000 ? 2 : declared >= 2500 ? 1 : 0, tier = 1 + Math.min(2, x + vp), pct = tier === 3 ? 35 : tier === 2 ? 15 : 0, premium = Math.floor(o.gross * pct / 100);
    return { tier, grade: ['', 'Ⅰ 常规', 'Ⅱ 警戒', 'Ⅲ 高危'][tier], premium, chance: tier === 3 ? 100 : tier === 2 ? 35 : 0, gross: o.gross + premium, net: o.gross + premium - o.service }; };
  { let ok = true; const bad = [];
    for (const o of D.offers) for (const [to, q] of Object.entries(o.quotes)) { const t = tq(o, to); for (const k of Object.keys(t)) if (t[k] !== q[k]) { ok = false; bad.push([o.id, to, k, t[k], q[k]]); } }
    check('quotesFollowTariff', ok && D.offers.filter(o => o.selectable).length === 5, bad); }
  const STATES = [
    ['r01-patrol-relief', async p => {}],
    ['r02-wild-relief', async p => { await route(p, 'mine_surface'); }],
    ['r03-patrol-medical', async p => { await click(p, '[data-o="medical"]'); }],
    ['r04-wild-relief-accepted', async p => { await route(p, 'mine_surface'); await enter(p); }],
    ['r05-greenhouse-own-route', async p => { await click(p, '[data-o="greenhouse"]'); }],
    ['r06-bulk-short', async p => { await click(p, '[data-o="bulk"]'); }],
    ['r07-other-port-order', async p => { await click(p, '[data-more]'); await click(p, '[data-o="precision"]'); }]];
  const B = (...l) => l.map(x => Array.isArray(x) ? x : [x, true]);
  const Q = (id, to) => O[id].quotes[to];
  const terms = q => ['报酬\n' + fmt(q.gross) + ' CR'].concat(q.premium ? ['含风险津贴\n' + fmt(q.premium) + ' CR'] : []).concat(q.chance ? ['截击概率\n' + q.chance + '%'] : []);
  const EXPECT = {
    'r01-patrol-relief': { route: 'haven', sel: 'relief', why: ['沿线有巡逻', '1'], b: B('接取委托'), has: [...terms(Q('relief', 'haven')), '储运\n常温', '服务费\n−70 CR'], not: ['截击概率', '含风险津贴'] },
    'r02-wild-relief': { route: 'mine_surface', sel: 'relief', why: ['航线经过无人区', '3'], b: B('接取委托'), has: [...terms(Q('relief', 'mine_surface')), '服务费\n−70 CR'] },
    'r03-patrol-medical': { route: 'haven', sel: 'medical', why: ['货物价值高', '2'], b: B('接取委托'), has: [...terms(Q('medical', 'haven')), '储运\n冷藏'] },
    'r04-wild-relief-accepted': { route: 'mine_surface', sel: 'relief', why: ['航线经过无人区', '3'], b: B('一键装货'), has: [...terms(Q('relief', 'mine_surface')), '已接单'], locked: true },
    'r05-greenhouse-own-route': { route: 'meadow', sel: 'greenhouse', why: ['沿线巡逻稀疏', '2'], b: B('接取委托'), has: terms(Q('greenhouse', 'meadow')) },
    'r06-bulk-short': { route: 'haven', sel: 'bulk', why: ['沿线有巡逻', '1'], b: B(['接取委托', false], '卖配件', '扩容'), has: ['余舱还缺\n4 U', ...terms(Q('bulk', 'haven'))], not: ['还缺 4 U 货位'] },
    'r07-other-port-order': { route: 'haven', sel: 'precision', why: ['', ''], b: B(['接取委托', false]), has: ['请到启明港接取这份委托。'], not: ['截击概率', '报酬'] } };
  // a player image carries no notes: no source, rule or proposal words, no explanation of the grade
  const NOTE_WORDS = ['建议', '样板', '现装', 'WFSecurity', 'Quote', 'ChooseDestination', 'MAIN31', '重绘', '对比', '工作副本', 'SHA', '契约', '津贴比例', '期望', '模拟'];
  const count = (s, x) => s.split(x).length - 1;
  // the list for a route: every takeable order, its grade and net for that route (a fixed-destination order keeps its own)
  const listOk = (s, route) => { const mine = D.offers.filter(o => o.selectable); const rows = s.rows.filter(r => !r.far);
    return rows.length === mine.length && mine.every((o, i) => { const q = o.quotes[o.dest || route], r = rows[i];
      return r.id === o.id && r.grade === q.grade && r.net === fmt(q.net) && r.units === o.units + ' U' && r.dst === (o.dest && o.dest !== route ? P[o.dest] : ''); }); };
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('.panel *,.tabs *')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, go] of STATES) { const p = await open(r, `&reduced=${mode}`); await go(p); await p.evaluate(() => document.activeElement && document.activeElement.blur());
      await p.mouse.move(0, 0); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      if (mode === '1') { const X = EXPECT[name]; const sel = O[X.sel], q = sel.selectable ? sel.quotes[sel.dest || X.route] : null;
        const btns = JSON.stringify(s.buttons.map(x => [x.t, x.en])) === JSON.stringify(X.b), has = X.has.every(t => s.card.includes(t)), not = (X.not || []).every(t => !s.card.includes(t));
        const chips = s.chips.map(c => c.id).join() === D.routes.join() && s.chips.filter(c => c.on).map(c => c.id).join() === X.route && s.chips.every(c => c.en === !X.locked);
        const list = listOk(s, X.route) && s.rows.filter(x => x.sel).map(x => x.id).join() === X.sel;
        // MAIN317: the card shows the route actually chosen, read-only; its only controls are the order rows, the fold and the action(s)
        const routeLine = s.routeText.replace(/\s+/g, ' ').trim() === '航线 ' + P[D.dock] + ' → ' + P[X.route] && s.cardButtons === s.rows.length + 1 + s.buttons.length;
        const why = s.why === X.why[0] && s.whyTier === X.why[1];
        // each fact once: the selected net only in its row; 货量 and 净收入上限 are not repeated in the detail; the premium and chance once
        const once = (!q || (count(s.card, fmt(q.net)) === 1 && !s.detail.includes(fmt(q.net)) && (!q.premium || count(s.card, fmt(q.premium) + ' CR') === 1) && (!q.chance || count(s.card, q.chance + '%') === 1))) &&
          !s.card.includes('净收入上限') && !s.detail.includes('货量') && !s.detail.includes(sel.units + ' U') && count(s.card, '风险津贴') <= 1 && !s.detail.includes('Ⅰ') && !s.detail.includes('Ⅱ') && !s.detail.includes('Ⅲ');
        const clean = NOTE_WORDS.every(w => !s.card.includes(w)) && !(await p.evaluate(() => !!document.querySelector('#card .toast')));
        check(`playerImage:${r}:${name}`, btns && has && not && chips && list && routeLine && why && once && clean,
          { btns: btns || s.buttons, has: has || X.has.filter(t => !s.card.includes(t)), not, chips: chips || s.chips, list: list || s.rows, routeLine: routeLine || [s.routeText, s.cardButtons], why: why || [s.why, s.whyTier], once, clean: clean || NOTE_WORDS.filter(w => s.card.includes(w)) }); }
      await p.close(); } }
  for (const r of [1080, 720]) {
    // every route re-quotes every takeable order; the fixed-destination one stays on its own route and says where
    { const p = await open(r, '&reduced=1'); let ok = true; const bad = [];
      for (const to of D.routes) { await route(p, to); const s = await S(p); if (!(s.route === to && listOk(s, to))) { ok = false; bad.push([to, s.rows]); } }
      check(`everyRouteRequotes:${r}`, ok, bad); await p.close(); }
    // same cargo, two routes: grade, chance, premium and net all move with the route; nothing else in the detail changes
    { const p = await open(r, '&reduced=1'); const a = await S(p); await route(p, 'mine_surface'); const b = await S(p);
      const qa = Q('relief', 'haven'), qb = Q('relief', 'mine_surface');
      const ok = a.preview === 'relief' && b.preview === 'relief' && qa.tier === 1 && qb.tier === 3 && a.why === '沿线有巡逻' && b.why === '航线经过无人区' &&
        !a.card.includes('截击概率') && b.card.includes('截击概率\n100%') && !a.card.includes('含风险津贴') && b.card.includes('含风险津贴\n420 CR') &&
        a.card.includes('报酬\n1,200 CR') && b.card.includes('报酬\n1,620 CR') && a.rows[0].net === '1,130' && b.rows[0].net === '1,550' && qb.gross - qb.premium === qa.gross;
      check(`sameCargoTwoRoutes:${r}`, ok, { a: [a.why, a.rows[0]], b: [b.why, b.rows[0]] }); await p.close(); }
    // same route, two cargos: the declared value makes 医疗专送 a grade higher on the patrolled route
    { const p = await open(r, '&reduced=1'); const a = await S(p); await click(p, '[data-o="medical"]'); const b = await S(p);
      const ok = a.route === 'haven' && b.route === 'haven' && a.rows.find(x => x.id === 'relief').grade === 'Ⅰ 常规' && b.rows.find(x => x.id === 'medical').grade === 'Ⅱ 警戒' &&
        b.why === '货物价值高' && b.card.includes('截击概率\n35%') && b.card.includes('含风险津贴\n135 CR') && Q('medical', 'haven').declared === 2600 && Q('relief', 'haven').declared === 720;
      check(`sameRouteTwoCargos:${r}`, ok, { a: a.why, b: [b.why, b.card] }); await p.close(); }
    // SelectOrder / ChooseDestination as the engine does them: a fixed order brings its route; another route drops it back to 边境补给
    { const p = await open(r, '&reduced=1'); await click(p, '[data-o="greenhouse"]'); let s = await S(p); const own = s.route === 'meadow' && s.preview === 'greenhouse' && !s.rows.find(x => x.id === 'greenhouse').dst;
      await route(p, 'haven'); s = await S(p); const back = s.route === 'haven' && s.preview === 'relief' && s.rows.find(x => x.id === 'greenhouse').dst === '麦穗站';
      await click(p, '[data-o="medical"]'); await route(p, 'agri_surface'); s = await S(p); const keep = s.preview === 'medical' && s.why === '高值货物走巡逻稀疏的航线' && s.card.includes('截击概率\n100%');
      check(`routeAndSelectionFollowEngine:${r}`, own && back && keep, { own, back, keep }); await p.close(); }
    // accepting locks the quoted terms: the route and the list no longer move; the detail keeps the same grade source, chance and premium
    { const p = await open(r, '&reduced=1'); await route(p, 'mine_surface'); const before = await S(p); await enter(p); let s = await S(p);
      const locked = s.taken === 'relief' && s.pri[0] === '一键装货' && s.chips.every(c => !c.en) && s.rows.every(x => x.id) && s.why === before.why && s.card.includes('含风险津贴\n420 CR') && s.card.includes('截击概率\n100%');
      await p.evaluate(() => __choose('haven')); await p.evaluate(() => __select('medical')); s = await S(p);
      const still = s.route === 'mine_surface' && s.preview === 'relief' && s.taken === 'relief';
      check(`acceptLocksTerms:${r}`, locked && still, { locked, still }); await p.close(); }
    // orders taken elsewhere are folded; opened, each says where to take it and cannot be accepted
    { const p = await open(r, '&reduced=1'); let s = await S(p); const folded = s.rows.every(x => !x.far) && s.card.includes('其他港口的委托（7）');
      await click(p, '[data-more]'); s = await S(p); const far = D.offers.filter(o => !o.selectable); let ok = s.rows.filter(x => x.far).length === far.length && s.rows.filter(x => x.far).every(x => x.grade === '' && x.net === '');
      for (const o of far) { await click(p, `[data-o="${o.id}"]`); const t = await S(p); ok = ok && t.card.includes(o.reason) && t.buttons.length === 1 && !t.buttons[0].en && !t.why; }
      check(`otherPortOrdersFolded:${r}`, folded && ok && far.length === 7, { folded, ok }); await p.close(); }
    // keyboard: Tab starts on the first order (nothing on the card changes the route); Enter presses the focused control, and focus
    // survives the redraw; Enter with nothing focused is the amber button
    { const p = await open(r, '&reduced=1'); await p.keyboard.press('Tab'); let s = await S(p); const chip = s.focus === '[data-o="relief"]' && s.route === 'haven';
      await p.keyboard.press('Tab'); await p.keyboard.press('Enter'); s = await S(p); const row = s.preview === 'bulk' && s.taken === null && s.focus === '[data-o="bulk"]';
      await p.evaluate(() => document.activeElement.blur()); await p.keyboard.press('Enter'); s = await S(p); const noAccept = s.taken === null;   // 工程物资 is short of space
      await click(p, '[data-o="relief"]'); await p.evaluate(() => document.activeElement.blur()); await p.keyboard.press('Enter'); s = await S(p); const accept = s.taken === 'relief';
      check(`keyboard:${r}`, chip && row && noAccept && accept, { chip, row, noAccept, accept }); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, go] of STATES) { await set(p, { reset: true }); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.o,.o>*,.act,.msg,.why,.head,.route,.more,.nav .it,.tabs span')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'risk-check.json'), JSON.stringify(res, null, 1));
  console.log('RR_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

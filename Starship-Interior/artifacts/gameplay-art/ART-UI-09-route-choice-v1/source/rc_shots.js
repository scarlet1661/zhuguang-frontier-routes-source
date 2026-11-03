// ART-UI-09-ROUTE-CHOICE (Claude): checks and frames of the 同一票货选航路 sample.
//   keyframes/<r>/ the key states (card 1080p / 720p, normal motion, still); reduced/<r>/ the same in reduced motion; route-check.json.
//   Read the way 玩家界面文案必读 asks: while choosing, each route shows only 耗时, 风险 and 预计净收, both routes on the same screen;
//   the order panel repeats none of them; no implementation or candidate words on the card (they live in route-fields.md).
// Usage: node rc_shots.js <playwright-core dir> <edge exe> <route-choice-sample.html> <out dir>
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
  const S = p => p.evaluate(() => __state()); const ev = (p, f, a) => p.evaluate(f, a);
  const click = (p, sel) => p.locator('#card ' + sel).first().click(); const blur = p => p.evaluate(() => document.activeElement && document.activeElement.blur());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => D); await p.close(); return d; })();
  const fmt = n => n.toLocaleString('en-US');
  const optText = (r, o) => { const Q = r.quotes[o]; return r.name + ' 量子' + r.seconds + ' 秒 ' + Q.grade + ' ' + Q.reason + ' ' + fmt(Q.net) + ' CR'; };
  const STATES = [
    ['s01-precision-patrol', 'precision', async p => {}],
    ['s02-precision-wild', 'precision', async p => { await click(p, '[data-route="wild"]'); }],
    ['s03-precision-accepted', 'precision', async p => { await click(p, '[data-route="wild"]'); await blur(p); await ev(p, () => __key('Enter')); }],
    ['s04-relief-patrol', 'relief', async p => {}],
    ['s05-relief-wild', 'relief', async p => { await click(p, '[data-route="wild"]'); }]];
  const NOTE_WORDS = ['方案', '候选', '已实现', '设计', '出处', '现装', 'MAIN31', 'SHA', '契约', '暴露度', '倍', '津贴', '截击', '报酬', '服务费'];
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('.panel *,.tabs *')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, order, go] of STATES) { const p = await open(r, `&reduced=${mode}&o=${order}`); await go(p); await blur(p); await p.mouse.move(0, 0); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      if (mode === '1') { const chosen = name.includes('wild') || name.includes('accepted') ? 'wild' : 'patrol', taken = name.includes('accepted');
        // both routes on one screen, each with exactly its three readings, the chosen one marked
        const opts = s.opts.length === 2 && D.routes.every((rt, i) => s.opts[i].id === rt.id && s.opts[i].text === optText(rt, order) && s.opts[i].on === (rt.id === chosen) && s.opts[i].en === !taken);
        // the order panel holds the order, never a route's reading; the action is one
        const right = !/CR|秒|Ⅰ|Ⅱ|Ⅲ/.test(s.right) && s.right.includes('货量\n' + D.orders[order].units + ' U') && s.right.includes('去向\n' + D.destination) &&
          JSON.stringify(s.buttons) === JSON.stringify(taken ? ['一键装货'] : ['接取委托']) && (!taken || s.right.includes('已接单'));
        const clean = NOTE_WORDS.every(w => !s.card.includes(w)) && s.cardButtons === 2 + 1;
        check(`playerImage:${r}:${name}`, opts && right && clean, { opts: opts || s.opts, right: right || [s.right, s.buttons], clean: clean || NOTE_WORDS.filter(w => s.card.includes(w)) }); }
      await p.close(); } }
  // the two orders: the high-value one stays Ⅲ on the patrol detour (no false downgrade); the low-value one changes grade with the zone
  { const P = D.routes.map(r => r.quotes.precision), L = D.routes.map(r => r.quotes.relief);
    check('precisionNotDowngraded', P.every(q => q.tier === 3 && q.premium === 560 && q.net === 2090) && P[0].reason === '货物价值高' && D.routes[0].exposure === 0, P);
    check('reliefZoneChangesGrade', L[0].tier === 1 && L[0].net === 1130 && L[1].tier === 3 && L[1].premium === 420 && L[1].net === 1550, L);
    check('timesFromPreview', D.routes[1].seconds === Math.ceil(D.previewData.quantumSeconds) && D.routes[0].seconds === Math.ceil(D.previewData.chargeSeconds + D.previewData.cruiseSeconds * D.detourFactor + D.previewData.exitSeconds), D.routes.map(r => r.seconds)); }
  // the cells of the comparison at 720p, for the annotated design sheet (route-02-方案.png) - never drawn on a player image
  { const cells = {};
    for (const order of ['precision', 'relief']) { const p = await open(720, `&reduced=1&o=${order}`);
      cells[order] = await p.evaluate(() => { const c = document.getElementById('card').getBoundingClientRect();
        return [...document.querySelectorAll('#card .opt')].map(o => Object.fromEntries(['time', 'risk', 'net'].map(k => { const r = o.querySelector('.' + k).getBoundingClientRect();
          return [k, [r.left - c.left, r.top - c.top, r.right - c.left, r.bottom - c.top].map(v => Math.round(v))]; }))); });
      await p.close(); }
    fs.writeFileSync(path.join(OUT, 'route-cells.json'), JSON.stringify(cells, null, 1)); check('cellsExported', cells.precision.length === 2 && cells.relief.length === 2); }
  for (const r of [1080, 720]) {
    // keyboard: Tab lands on the chosen route; arrows move the choice and the focus; Enter on a route keeps it; Enter alone signs
    { const p = await open(r, '&reduced=1'); await p.keyboard.press('Tab'); let s = await S(p); const first = s.focus === 'patrol';
      await p.keyboard.press('ArrowDown'); s = await S(p); const moved = s.route === 'wild' && s.focus === 'wild';
      await p.keyboard.press('ArrowDown'); s = await S(p); const wrap = s.route === 'patrol' && s.focus === 'patrol';
      await p.keyboard.press('Enter'); s = await S(p); const stays = s.route === 'patrol' && !s.taken;
      await p.keyboard.press('ArrowUp'); await blur(p); await p.keyboard.press('Enter'); s = await S(p); const signed = s.taken && s.route === 'wild';
      await p.keyboard.press('ArrowDown'); s = await S(p); const locked = s.route === 'wild' && s.opts.every(o => !o.en);
      check(`keyboard:${r}`, first && moved && wrap && stays && signed && locked, { first, moved, wrap, stays, signed, locked }); await p.close(); }
    // choosing changes nothing but the mark; the numbers of the other route stay in view; signing locks the choice
    { const p = await open(r, '&reduced=1&o=relief'); const a = await S(p); await click(p, '[data-route="wild"]'); const b = await S(p);
      const same = a.opts.map(o => o.text).join('|') === b.opts.map(o => o.text).join('|') && !a.taken && !b.taken && b.route === 'wild';
      await blur(p); await ev(p, () => __key('Enter')); await ev(p, () => __choose('patrol')); const c = await S(p);
      check(`choiceThenSign:${r}`, same && c.taken && c.route === 'wild', { same, c: [c.taken, c.route] }); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, order, go] of STATES) { await ev(p, o => __set({ reset: true, order: o }), order); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.opt,.opt>*,.head,.act,.msg,.nav .it,.tabs span')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'route-check.json'), JSON.stringify(res, null, 1));
  console.log('RC_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

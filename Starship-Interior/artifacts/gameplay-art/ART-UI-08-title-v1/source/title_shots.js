// ART-UI-08-TITLE (Claude, MAIN315 / MAIN316): player images, layered resources and checks of the title page sample.
//   keyframes/<r>/ (normal motion, after the menu has settled), reduced/<r>/ (reduced motion), layers/<r>/ (L0 key art, L1 shade, L2 the
//   interface of each state on transparency); title-check.json. Each load result is read the way 玩家界面文案必读 and the MAIN316
//   entry contract ask: its actions in order (main first), at most one line of reason above and one line under the main action, no
//   invented place on a protected save, the focus on the main action and its ring visible, the font notice only in 制作信息, no notes.
//   Keyboard: ↑ ↓ cycle, Enter presses, F8 reports, Esc closes 制作信息; mouse: click.
// Usage: node title_shots.js <playwright-core dir> <edge exe> <title-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('requestfailed', q => errors.push('request failed ' + q.url()));
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const D = await (async () => { const p = await open(1080); const d = await p.evaluate(() => D); await p.close(); return d; })(); const C = D.copy;
  const M = '@MOTION@', COMMON = [M, C.report, C.credits, C.quit], PROT = [C.quit, C.readonlyPreview, M, C.report, C.credits];
  //            name                         state         focus credits buttons                    why            under           art
  const STATES = [
    ['s01-new', 'new', 0, 0, [C.start, ...COMMON], [], [], true],
    ['s02-continue', 'continue', 0, 0, [C.continue, ...COMMON], [], [C.situation], true],
    ['s03-backup', 'backup', 0, 0, [C.continue, ...COMMON], [], [C.backup], true],
    ['s04-protected-newer', 'newer', 0, 0, PROT, [C.newer], [], true],
    ['s05-protected-unverified', 'unverified', 0, 0, PROT, [C.unverified], [], true],
    ['s06-startup-error', 'error', 0, 0, [C.quit], [C.startup], [], false],
    ['s07-continue-focus-motion', 'continue', 1, 0, [C.continue, ...COMMON], [], [C.situation], true],
    ['s08-credits', 'new', 0, 1, [C.close], [], [], true]];
  const NOTE = ['建议', '样板', '现装', '未实拍', '重绘', 'MAIN', 'Codex', '实拍', '出处'];
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('*')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, st, focus, cr, buttons, why, under, art] of STATES) {
      const p = await open(r, `&reduced=${mode}&state=${st}&focus=${focus}&credits=${cr}`); let s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      s = await S(p);
      const want = buttons.map(t => t === M ? (mode === '1' ? C.motionOn : C.motionOff) : t);
      const oneLine = await p.evaluate(() => [...document.querySelectorAll('#card .line')].every(e => e.getBoundingClientRect().height < parseFloat(getComputedStyle(e).fontSize) * 1.7));
      const font = await p.evaluate(() => document.fonts.check('700 76px "Noto Sans SC Game"') && [...document.fonts].some(f => f.family.includes('Noto Sans SC Game') && f.status === 'loaded'));
      const notice = cr ? C.fontNotice.every(t => s.card.includes(t)) : !s.card.includes('HarmonyOS');
      const noPlace = !['newer', 'unverified', 'error'].includes(st) || !s.card.includes(C.situation);
      const ok = JSON.stringify(s.buttons) === JSON.stringify(want) && JSON.stringify(s.why) === JSON.stringify(why) && JSON.stringify(s.under) === JSON.stringify(under) && s.art === art &&
        s.focus === focus && s.ring.style === 'solid' && s.ring.w >= 1.9 && oneLine && font && notice && noPlace && NOTE.every(w => !s.card.includes(w)) && s.card.includes(C.title);
      check(`playerImage:${mode === '1' ? 'reduced' : 'normal'}:${r}:${name}`, ok, { s: { buttons: s.buttons, why: s.why, under: s.under, art: s.art, focus: s.focus, ring: s.ring }, want, oneLine, font, notice, noPlace });
      await p.close(); } }
  // layered resources: L0 key art, L1 shade, L2 the interface of each state, each on transparency
  for (const r of [1080, 720]) { const dir = mk(path.join(OUT, 'layers', String(r)));
    for (const [layer, st, file, cr] of [['art', 'new', 'L0-art', 0], ['shade', 'new', 'L1-shade', 0], ...STATES.filter(x => x[0] !== 's07-continue-focus-motion').map(x => ['ui', x[1], 'L2-ui-' + x[0], x[3]])]) {
      const p = await open(r, `&reduced=1&state=${st}&credits=${cr}&layer=${layer}`);
      await p.locator('#card').screenshot({ path: path.join(dir, file + '.png'), omitBackground: true }); await p.close(); } }
  for (const r of [1080, 720]) {
    // keyboard: ↑ ↓ cycle through every action, Enter presses the focused one, F8 reports, Esc closes 制作信息 and the focus returns
    { const p = await open(r, '&reduced=1&state=continue'); const seen = [];
      for (let i = 0; i < 6; i++) { seen.push((await S(p)).focus); await p.keyboard.press('ArrowDown'); }
      await p.keyboard.press('ArrowUp'); await p.keyboard.press('ArrowUp'); const up = (await S(p)).focus;     // 0 -> 4
      await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowDown');                                 // 4 -> 0 -> 1 (减少动态效果)
      await p.keyboard.press('Enter'); let s = await S(p); const toggled = s.buttons[1] === C.motionOff && !s.reduced && s.focus === 1;   // opened with reduced motion on
      await p.keyboard.press('Enter'); s = await S(p); const back = s.buttons[1] === C.motionOn && s.reduced;
      await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter'); s = await S(p);
      const opened = s.credits && JSON.stringify(s.buttons) === JSON.stringify([C.close]) && s.focus === 0;
      await p.keyboard.press('Escape'); s = await S(p); const closed = !s.credits && s.focus === 3;
      await p.keyboard.press('F8'); s = await S(p); const f8 = s.log[0].startsWith('报告问题');
      for (let i = 0; i < 3; i++) await p.keyboard.press('ArrowUp'); await p.keyboard.press('Enter'); s = await S(p); const enter = s.log[0] === '继续航程：回到 ' + C.situation;
      check(`keyboard:${r}`, JSON.stringify(seen) === '[0,1,2,3,4,0]' && up === 4 && toggled && back && opened && closed && f8 && enter, { seen, up, toggled, back, opened, closed, f8, enter }); await p.close(); }
    // mouse
    { const p = await open(r, '&reduced=1&state=new'); await p.click('#card [data-a="credits"]'); let s = await S(p); const opened = s.credits;
      await p.click('#card [data-a="close"]'); s = await S(p); const closed = !s.credits; await p.click('#card [data-a="start"]'); s = await S(p);
      check(`mouse:${r}`, opened && closed && s.log[0] === '开始游戏：进入启明港机库', { opened, closed, log: s.log }); await p.close(); }
    // protected: the main action quits; the preview is named as such and enters read-only
    { const p = await open(r, '&reduced=1&state=newer'); await p.keyboard.press('Enter'); let s = await S(p); const quit = s.log[0] === '退出游戏：不写存档';
      await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter'); s = await S(p);
      check(`protectedQuitFirst:${r}`, quit && s.log[0] === '只读预览：' + C.readOnlyResume, s.log); await p.close(); }
    { const p = await open(r, '&reduced=1&state=error'); await p.keyboard.press('F8'); let s = await S(p); const noReport = s.log.length === 0;
      await p.keyboard.press('Enter'); s = await S(p);
      check(`errorQuitOnly:${r}`, noReport && s.buttons.length === 1 && s.log[0] === '退出游戏：不写存档' && !s.art, s); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, st, f, cr] of STATES) { await p.evaluate(o => __set(o), { state: st, credits: !!cr });
        const m = await p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect(); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.b,.line,.name,.credits p,.credits h3')) { const r = el.getBoundingClientRect(); if (el.scrollWidth > el.clientWidth + 1 || r.right > cr.right || r.bottom > cr.bottom) spill.push(el.className + ':' + el.textContent.slice(0, 12)); }
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'title-check.json'), JSON.stringify(res, null, 1));
  console.log('TITLE_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();

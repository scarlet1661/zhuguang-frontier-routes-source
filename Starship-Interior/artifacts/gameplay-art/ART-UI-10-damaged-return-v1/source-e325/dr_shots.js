// ART-UI-10 (Claude): player images and checks of the 带伤回港 sample.
//   player/<state>-<r>.png  the unannotated card (720p / 1080p) of every state in D.player, reached by real clicks and keys from the start;
//   dr-check.json           per state: the buttons [label, enabled], texts that must be there / must not, the notice; buy vs use: a buying
//                           state has a 价格 row with an empty cell and an amber +1 place, a using state has no CR anywhere in its detail
//                           pane and a teal −1 place; undecided money is an empty cell, never a number; no note words in a player image.
// Usage: node dr_shots.js <playwright-core dir> <edge exe> <dr-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const run = {}; const info = {};
const check = (k, v, i) => { run[k] = !!v; if (i !== undefined) info[k] = i; if (!v) errors.push('check failed: ' + k + (i ? ' ' + JSON.stringify(i).slice(0, 500) : '')); };
const B = (...l) => l.map(x => Array.isArray(x) ? x : [x, true]);
// the way to each state from the start of its save, with the sample's own controls (click = the card button with that label)
const PATH = {
  a1: [], a2: ['确认购买'], a3: ['确认购买', 'N'], a4: ['确认购买', 'N', '授权使用抢修件'], a5: ['确认购买', 'N', '授权使用抢修件', 'N'],
  a6: ['fail', '确认购买', 'N', '授权使用抢修件', 'N', '确认彻修'], a7: ['确认购买', 'N', '授权使用抢修件', 'N', '确认彻修'],
  a8: ['确认购买', 'N', '授权使用抢修件', 'N', '确认彻修', 'nav:委托'],
  b1: [], b2: ['取消报价', 'N'], b3: ['取消报价', 'N', '配平推力'], b4: ['取消报价', 'N', '配平推力', '就近返港']};
const EXPECT = {
  a1: { b: B('确认购买', '取消报价'), has: ['补给', '抢修包', '购入', '1 → 2 / 2', '价格', '购买后余额\n80 CR'], kind: 'buy', blanks: 1 },
  a2: { b: B(['查看价格', false]), has: ['2 / 2', '备件柜已满。'], toast: ['抢修包已购入。', false], blanks: 0 },
  a3: { b: B('授权使用抢修件', '接手检修台'), has: ['左推 39%', '轮机员到岗 · 等待授权', '39% → 约 69%', '领用', '抢修包 ×1　2 → 1 / 2'], kind: 'use', img: 1, blanks: 0 },
  a4: { b: [], has: ['左推 69%', '左推进限功运行', '装甲破口\n进港彻修', '抢修包 1 / 2'], img: 1, blanks: 0 },
  a5: { b: B('确认彻修', '改用港供件', '取消报价'), has: ['检测结果', '限功 69%', '破口', '自备件', '抢修包 ×1　1 → 0 / 2', '港供件\n不需要', '工时', '合计', '修后余额'], kind: 'use', blanks: 3 },
  a6: { b: B('重试彻修', '改用港供件', '取消报价'), toast: ['彻修未保存，余额、备件和船况未变。', true], has: ['抢修包 ×1　1 → 0 / 2'], blanks: 3 },
  a7: { b: [], toast: ['左推进已彻修。', false], has: ['出力\n100%', '装甲\n完好', '抢修包 0 / 2'], blanks: 0 },
  a8: { b: B('查看新订单'), has: ['BR-004 医疗专送', '去向\n启明港', '已结算净收入\n830 CR'], blanks: 0 },
  b1: { b: B('确认购买', '取消报价'), has: ['0 → 1 / 2', '价格', '购买后余额', '本航线有截击风险，柜内没有抢修包。'], kind: 'buy', blanks: 2 },
  b2: { b: B(['授权使用抢修件', false], '配平推力', '就近返港'), has: ['抢修包 0 / 2', '备件柜没有抢修包，航行中无法补买。'], img: 1, blanks: 0, noCR: true },
  b3: { b: B('就近返港'), has: ['左推进受损 · 已配平', '抢修包 0 / 2'], img: 1, blanks: 0 },
  // E325-02: no 港供件 / 工时 quote -> the confirm is greyed as in a5p, the shared reason sits beside it, cancel stays
  b4: { b: B(['确认彻修', false], '取消报价'), has: ['受损 39%', '自备件\n柜内无件', '港供件', '工时', '合计', '修后余额', '港供件和工时尚未报价。'], blanks: 4 }};
const NOTE_WORDS = ['样板', '建议', '现装', '提案', '候选', 'MAIN', '待定', '未定', '出处', '重绘', '演示', '分支', '存档'];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const D = await (async () => { const p = await browser.newPage(); await p.goto(base); await p.waitForFunction(() => window.__ready); const d = await p.evaluate(() => D); await p.close(); return d; })();
  for (const r of [1080, 720]) {
    fs.mkdirSync(path.join(OUT, 'player'), { recursive: true });
    for (const s of D.player) {
      const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 }, deviceScaleFactor: 1 });
      p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
      await p.goto(`${base}?r=${r}&card=1&s=${s[0] === 'b' ? 'b1' : 'a1'}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready);
      for (const step of PATH[s]) {
        if (step === 'N') await p.evaluate(() => __key('n'));
        else if (step === 'fail') await p.evaluate(() => __set({ fail: true }));
        else if (step.startsWith('nav:')) await p.locator('#card [data-nav="' + step.slice(4) + '"]').click();
        else await p.locator('#card .act', { hasText: step }).first().click();
      }
      const st = await p.evaluate(() => __state()); const E = EXPECT[s];
      check(`${r} ${s} reached by clicks`, st.key === s, st.key);
      const got = st.buttons.map(b => [b.t, b.en]); check(`${r} ${s} buttons`, JSON.stringify(got) === JSON.stringify(E.b), got);
      const miss = E.has.filter(t => !st.card.includes(t)); check(`${r} ${s} texts`, miss.length === 0, miss);
      check(`${r} ${s} notice`, JSON.stringify(st.toast ? [st.toast.t, st.toast.bad] : null) === JSON.stringify(E.toast || null), st.toast);
      check(`${r} ${s} empty money cells`, st.blanks === E.blanks, st.blanks);
      const notes = NOTE_WORDS.filter(w => st.card.includes(w)); check(`${r} ${s} no note words`, notes.length === 0, notes);
      check(`${r} ${s} no invented price (no digits before CR in a blank row)`, !/(价格|工时|合计|港供件)\n[0-9]/.test(st.card));
      if (E.kind === 'buy') check(`${r} ${s} buying: 价格 row + amber +1, no −1`, st.right.includes('价格') && st.buy === 1 && st.use === 0, [st.buy, st.use]);
      if (E.kind === 'use') check(`${r} ${s} using: teal −1, no +1, no money on the part row`, st.use === 1 && st.buy === 0 && !/(领用|自备件)[^\n]*\n[^\n]*CR/.test(st.right), [st.buy, st.use]);
      if (s === 'a3' || E.noCR) check(`${r} ${s} in flight: no CR anywhere on the work pane`, !st.right.includes('CR'), st.right);
      if (E.img) check(`${r} ${s} the four-wheel robot is shown`, st.img === E.img, st.img);
      const file = path.join(OUT, 'player', `${s}-${r}.png`); await p.locator('#card').screenshot({ path: file });
      const dim = await p.evaluate(() => { const b = document.getElementById('card').getBoundingClientRect(); return [b.width, b.height]; });
      check(`${r} ${s} image size`, dim[0] === (r === 1080 ? 1920 : 1280) && dim[1] === (r === 1080 ? 1080 : 720), dim);
      // nothing may leave its pane: every row fits the pane width
      const over = await p.evaluate(() => [...document.querySelectorAll('#card .panel')].flatMap(pn => { const pb = pn.getBoundingClientRect();
        return [...pn.querySelectorAll('.row,.o,.act,.msg,h2,.who')].filter(e => { const b = e.getBoundingClientRect(); return b.right > pb.right + 0.5 || b.bottom > pb.bottom + 0.5 || e.scrollWidth > e.clientWidth + 1; }).map(e => e.innerText.slice(0, 30)); }));
      check(`${r} ${s} nothing overflows its pane`, over.length === 0, over);
      await p.close();
    }
  }
  // the clickable walk in the review page (not card mode): both saves, the failure toggle, the notes of buttons that do not move
  const p = await browser.newPage({ viewport: { width: 1600, height: 1000 } }); p.on('pageerror', e => errors.push(String(e)));
  await p.goto(base); await p.waitForFunction(() => window.__ready);
  const S = () => p.evaluate(() => __state());
  await p.locator('#card .act', { hasText: '取消报价' }).click(); check('walk A 取消报价 → a0 (no charge)', (await S()).key === 'a0');
  await p.locator('#card .act', { hasText: '查看价格' }).click(); check('walk A 查看价格 → a1', (await S()).key === 'a1');
  await p.keyboard.press('Enter'); check('walk A Enter buys → a2', (await S()).key === 'a2');
  await p.locator('#bNext').click(); check('walk A 下一刻 → a3', (await S()).key === 'a3');
  await p.locator('#card .act', { hasText: '接手检修台' }).click(); let s = await S(); check('walk A 接手检修台 stays, note in the log', s.key === 'a3' && s.log[0].startsWith('接手检修台'), s.log[0]);
  await p.keyboard.press('Enter'); check('walk A Enter authorises → a4', (await S()).key === 'a4');
  await p.keyboard.press('ArrowRight'); check('walk A → a5', (await S()).key === 'a5');
  await p.locator('#card .act', { hasText: '改用港供件' }).click(); s = await S(); check('walk A 改用港供件 → a5p (confirm needs a price)', s.key === 'a5p' && s.buttons[0].en === false, s.buttons);
  check('walk A a5p shows the shared reason beside the greyed confirm', s.right.includes('港供件和工时尚未报价。'), s.right);
  await p.keyboard.press('Enter'); let s2 = await S(); check('walk A a5p Enter submits nothing', s2.key === 'a5p' && s2.card === s.card && s2.log.length === s.log.length, [s2.key, s2.log[0]]);
  await p.locator('#card .act', { hasText: '改用自备件' }).click(); check('walk A 改用自备件 → a5', (await S()).key === 'a5');
  await p.locator('#bFail').click(); await p.keyboard.press('Enter'); check('walk A failed write → a6', (await S()).key === 'a6');
  await p.keyboard.press('Enter'); check('walk A 重试彻修 → a7', (await S()).key === 'a7');
  await p.locator('#card [data-nav="委托"]').click(); check('walk A nav 委托 → a8', (await S()).key === 'a8');
  await p.locator('#gb [data-b="B"]').click(); check('walk B starts at b1', (await S()).key === 'b1');
  await p.locator('#card .act', { hasText: '确认购买' }).click(); s = await S(); check('walk B 确认购买 stays (this save does not buy)', s.key === 'b1' && s.log[0].startsWith('确认购买'), s.log[0]);
  await p.locator('#card .act', { hasText: '取消报价' }).click(); await p.keyboard.press('n'); check('walk B → b2', (await S()).key === 'b2');
  await p.locator('#card .act', { hasText: '授权使用抢修件' }).click({ force: true }); check('walk B disabled 授权 does nothing', (await S()).key === 'b2');
  await p.keyboard.press('Enter'); check('walk B Enter trims → b3', (await S()).key === 'b3');
  await p.keyboard.press('Enter'); s = await S(); check('walk B 就近返港 → b4', s.key === 'b4');
  // E325-02: neither a mouse click on the greyed 确认彻修 nor Enter submits or changes the page (stock, ship state, balance, log)
  await p.locator('#card .act', { hasText: '确认彻修' }).click({ force: true }); s2 = await S();
  check('walk B b4 click on greyed 确认彻修 changes nothing', s2.key === 'b4' && s2.card === s.card && s2.log.length === s.log.length && s2.buttons[0].en === false, [s2.key, s2.log[0]]);
  await p.keyboard.press('Enter'); s2 = await S(); check('walk B b4 Enter changes nothing', s2.key === 'b4' && s2.card === s.card && s2.log.length === s.log.length, [s2.key, s2.log[0]]);
  await p.locator('#card .act', { hasText: '取消报价' }).click(); s2 = await S(); check('walk B b4 取消报价 → b4c (quote closed, damage kept)', s2.key === 'b4c' && s2.card.includes('装甲破口\n待修'), s2.key);
  await p.keyboard.press('Enter'); check('walk B b4c 查看报价 → b4', (await S()).key === 'b4');
  await p.keyboard.press('r'); check('walk B R → b1', (await S()).key === 'b1');
  await p.close(); await browser.close();
  check('no page errors', errors.filter(e => !e.startsWith('check failed')).length === 0, errors.filter(e => !e.startsWith('check failed')));
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean), run, info, errors };
  fs.writeFileSync(path.join(OUT, 'dr-check.json'), JSON.stringify(res, null, 1)); console.log('DR_SHOTS', res.checks, res.passed, errors.slice(0, 6));
})().catch(e => { console.error(e); process.exit(1); });

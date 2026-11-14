// ART-UI-17 supply agreement source-p0 (Claude, MAIN504): checks + three representative player images per tier.
//   A  sa_view.js under node: null fields hide rows; the completion reward is never shown as settled before the third batch; one primary action
//   B  the page under headless Edge, by real clicks: the whole three-batch flow with a refused accept and a refused delivery (same button, no cap),
//      other business between batches, all-null run, no keys, layout (overflow / smallest type / cause right above the action), both tiers
//   C  three card images per tier (layout preset typed in the tool bar): terms of batch 1, refused delivery of batch 2 with in-place retry, all done
// Usage: node sa_shots.js <playwright-core dir> <edge exe> <supply-sample.html> <out dir> <sa_view.js> <fields.json>
const [PW, EDGE, HTML, OUT, VIEW, FIELDS] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { viewSupply } = require(VIEW);
const F = JSON.parse(fs.readFileSync(FIELDS, 'utf8')); const P = F.layoutPreset.values; const res = {}, errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const NUL = { name: null, units: null, origin: null, destination: null, net: [null, null, null], reward: null };
const st = (phase, batch, f, fail) => ({ phase, batch, loaded: false, failed: { accept: fail === 'accept', deliver: fail === 'deliver' }, fields: f });
const PH = ['terms', 'accepted', 'transit', 'arrived', 'delivered', 'completed'];
// ---------------- A
let v = viewSupply(st('terms', 1, NUL)); check('A1 all fields null: only the batch row, every planned row hidden and listed as a gap, heading falls back to 长期供货', v.rows.length === 1 && v.rows[0][0] === '批次' && v.gaps.length === 4 && v.heading === '长期供货', v);
v = viewSupply(st('terms', 1, P)); check('A2 layout preset, terms: 批次 / 货量 / 路线 / 净收入上限 / 履约奖励 · 三批完成后, primary 接本批', JSON.stringify(v.rows.map(r => r[0])) === JSON.stringify(['批次', '货量', '路线', '净收入上限', '履约奖励 · 三批完成后']) && v.primary.caption === '接本批', v);
let early = []; for (const b of [1, 2, 3]) for (const ph of PH) if (!(ph === 'completed')) { const x = viewSupply(st(ph, b, P)); if (x.rows.some(r => r[0] === '已结算履约奖励')) early.push([b, ph]); }
check('A3 the reward is shown as settled only in the completed state (never in any phase of batches 1-3 before)', early.length === 0 && viewSupply(st('completed', 3, P)).rows.some(r => r[0] === '已结算履约奖励'), early);
const settledLabel = PH.map(ph => [ph, (viewSupply(st(ph, 2, P)).rows.find(r => r[1] === '1400 CR') || [])[0]]);
check('A4 batch income: 净收入上限 until the batch settles, 已结算净收入 after (installed labels)', JSON.stringify(settledLabel) === JSON.stringify([['terms', '净收入上限'], ['accepted', '净收入上限'], ['transit', '净收入上限'], ['arrived', '净收入上限'], ['delivered', '已结算净收入'], ['completed', '已结算净收入']]), settledLabel);
const prim = PH.map(ph => viewSupply(st(ph, 1, P)).primary); check('A5 exactly one primary action per state; transit disabled with the installed reason', prim.every(p => p) && !prim[2].enabled && viewSupply(st('transit', 1, P)).cause === '停靠后在驾驶或站点服务界面操作。', prim);
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(HTML).href; const shots = {};
  const dupNumbers = s => { const n = (s.rows.map(r => r[1]).join(' ').match(/\d{2,}/g) || []); return n.filter((x, i) => n.indexOf(x) !== i); };
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const T = h + 'p '; const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?card=1&r=' + h + '&preset=layout'); await pg.waitForFunction(() => window.__ready);
    const S = () => pg.evaluate(() => window.__state()), click = async id => { await pg.click('#card .act[data-act="' + id + '"]'); return S(); }, tool = (k, a) => pg.evaluate(([k, a]) => window.__tool[k](a), [k, a]);
    const lay = s => !s.overflow && s.minFontPx >= (h === 720 ? 13.5 : 20) && s.buttons.length === 1; const bad = [];
    let s = await S(); if (!lay(s)) bad.push('terms'); if (dupNumbers(s).length) bad.push('dup terms');
    await tool('fail', true); s = await click('supply:accept');
    check(T + 'B1 refused accept: still batch 1 terms, 重试接单 in place with 接单未保存，委托未生效。 right above it', s.S.phase === 'terms' && s.buttons[0].t === '重试接单' && s.cause[0] === '接单未保存，委托未生效。' && s.causeAboveButton && s.writes.length === 1 && s.writes[0].write === 'refused', s);
    await tool('fail', true); s = await click('supply:accept'); check(T + 'B2 refused twice: same screen, same button, no cap', s.S.phase === 'terms' && s.buttons[0].t === '重试接单' && s.writes.length === 2, s.writes);
    for (let b = 1; b <= 3; b++) {
      if (b > 1 || true) { s = await click('supply:accept'); }
      if (s.S.phase !== 'accepted') { bad.push('accept b' + b); break; }
      check(T + 'B3.' + b + ' batch ' + b + ' accepted: 本趟委托, 已接单, 一键装货; no tabs', s.what === '已接单' && s.buttons[0].t === '一键装货' && !s.text.includes('本港委托'), s.text);
      s = await click('act:load'); if (s.buttons[0].t !== '看装货   F3') bad.push('loaded b' + b);
      await tool('depart'); s = await S(); check(T + 'B4.' + b + ' transit: 货物仍在船上，未交付; 卸货并结算 disabled under 停靠后在驾驶或站点服务界面操作。', s.S.phase === 'transit' && s.what === '货物仍在船上，未交付' && !s.buttons[0].en && s.cause[0] === '停靠后在驾驶或站点服务界面操作。' && s.nav === null, s);
      await tool('arrive'); s = await S(); if (!lay(s)) bad.push('arrived b' + b);
      if (b === 2) {
        await tool('fail', true); s = await click('act:deliver');
        check(T + 'B5 refused delivery (batch 2): stays arrived, 重试交付 in place under 交付保存失败，货物和余额未变。, income still 净收入上限', s.S.phase === 'arrived' && s.buttons[0].t === '重试交付' && s.cause[0] === '交付保存失败，货物和余额未变。' && s.causeAboveButton && s.rows.some(r => r[0] === '净收入上限') && !s.rows.some(r => r[0] === '已结算净收入'), s);
        const png = path.join(OUT, 'frames', String(h), 'supply-02-delivery-retry.png'); fs.mkdirSync(path.dirname(png), { recursive: true }); await pg.locator('#card').screenshot({ path: png }); (shots[h] = shots[h] || []).push(path.relative(OUT, png).split(path.sep).join('/'));
      }
      s = await click('act:deliver');
      if (b < 3) {
        check(T + 'B6.' + b + ' batch ' + b + ' delivered: 已交付, 已结算净收入, reward still 履约奖励 · 三批完成后, primary 查看下一批', s.S.phase === 'delivered' && s.what === '已交付' && s.rows.some(r => r[0] === '已结算净收入') && s.rows.some(r => r[0] === '履约奖励 · 三批完成后') && s.buttons[0].t === '查看下一批', s);
        const before = JSON.stringify(s.S); await tool('away'); await tool('away'); s = await S();
        check(T + 'B7.' + b + ' other business between batches: the agreement waits unchanged, no timer / auto-accept / offline words', JSON.stringify(s.S) === before && !/倒计时|剩余|自动|离线|秒|分钟|小时/.test(s.text), s.text);
        s = await click('supply:next-batch'); check(T + 'B8.' + b + ' next batch terms: 第 ' + (b + 1) + ' / 3 批, 接本批', s.S.phase === 'terms' && s.rows[0][1] === '第 ' + (b + 1) + ' / 3 批' && s.buttons[0].t === '接本批', s.rows);
      } else check(T + 'B9 all three done: 三批已完成, 已结算净收入 + 已结算履约奖励, 查看新订单', s.S.phase === 'completed' && s.what === '三批已完成' && s.rows.some(r => r[0] === '已结算履约奖励') && s.buttons[0].t === '查看新订单' && s.writes.filter(w => w.action === 'act:deliver' && w.write === 'ok').length === 3, s);
    }
    check(T + 'B10 layout in every visited state: no overflow, smallest type ' + (h === 720 ? '>= 13.5' : '>= 20') + ' px, one button, no repeated number', bad.length === 0, bad);
    const key0 = JSON.stringify((await S()).S); for (const k of ['Enter', 'Escape', 'r', ' ']) await pg.keyboard.press(k); check(T + 'B11 no keys: Enter / Escape / R / Space change nothing', JSON.stringify((await S()).S) === key0);
    const png3 = path.join(OUT, 'frames', String(h), 'supply-03-all-done.png'); await pg.locator('#card').screenshot({ path: png3 }); shots[h].push(path.relative(OUT, png3).split(path.sep).join('/'));
    await tool('reset'); s = await S(); const png1 = path.join(OUT, 'frames', String(h), 'supply-01-terms.png'); await pg.locator('#card').screenshot({ path: png1 }); shots[h].unshift(path.relative(OUT, png1).split(path.sep).join('/'));
    check(T + 'B12 reset shows batch 1 terms', s.S.phase === 'terms' && s.S.batch === 1 && s.buttons[0].t === '接本批');
    await tool('nulls'); s = await S(); check(T + 'B13 all null: no CR, no U, no route arrow, no dock name; batch row + 接本批 only', !/CR| U|→/.test(s.text) && s.rows.length === 1 && s.nav === null && s.buttons[0].t === '接本批', s.text);
    await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots, preset: P, presetIsSynthetic: true };
  fs.writeFileSync(path.join(OUT, 'supply-check.json'), JSON.stringify(out, null, 1)); console.log('SA_SHOTS', out.passed + '/' + out.total, errors.join('\n')); process.exit(errors.length ? 1 : 0);
})();

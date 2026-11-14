// ART-UI-17 supply agreement source-p2 (Claude, MAIN506): checks of the MAIN506 changes only (E506-01 risk, D1 storage / destination, D2 reward position,
// D6 order list, D7 no route row, D3 / D5 completion from the matching receipt) + the backup probe (ordinary receipt as business.latest) + three key
// frames per tier. P0 / P1 branches that did not change are not re-run (P1 18/18 reused).
// Usage: node sa2_shots.js <playwright-core dir> <edge exe> <supply-sample.html> <out dir> <sa_adapter.js> <supply-p2.json>
const [PW, EDGE, HTML, OUT, ADAPTER, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adaptSupply } = require(ADAPTER);
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const F = D.frames, N = D.names; const res = {}, errors = []; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const J = JSON.stringify, A = (n, ui) => adaptSupply(F[n], N, ui || {}), lab = m => m.rows.map(r => Array.isArray(r) ? r[0] : '·'), rows = m => Object.fromEntries(m.rows.filter(Array.isArray));
const fieldNumbers = f => new Set((J(f.offer) + J(f.business ? f.business.latest : {})).match(/\d+/g));
const shown = m => (m.rows.map(r => Array.isArray(r) ? r[1] : r.line).join(' ') + ' ' + (m.list.row ? m.list.row[1] : '')).match(/\d+/g) || [];
const ALL = D.order.concat(['probe-ordinary-latest']);
let bad = ALL.filter(n => shown(A(n)).filter(x => !['1', '2', '3'].includes(x)).some(x => !fieldNumbers(F[n]).has(x)));
check('A1 every number on the card and in the list row is a frame field (nothing computed or summed)', bad.length === 0, bad);
let m = A('browse-batch1');
check('A2 E506-01 / D1 batch 1 terms: 去向, 供货批次, 货量, 储运 常温, 航线风险 Ⅲ 高危, the premium line from WFSecurity::Reason, 本批净收入上限 1685, 完成三批奖励 450 directly below',
  J(lab(m)) === J(['去向', '供货批次', '货量', '储运', '航线风险', '·', '本批净收入上限', '完成三批奖励']) && rows(m)['航线风险'] === 'Ⅲ 高危' && m.rows[5].line === '航线经过无人区，报酬含 455 CR 风险津贴。' && rows(m)['去向'] === '砾环采掘点', m.rows);
const probeDrive = JSON.parse(J(F['browse-batch1'])); probeDrive.offer.driveAtRisk = true; const md = adaptSupply(probeDrive, N, {});
check('A3 the drive-pod line appears exactly when offer.driveAtRisk and offer.selectable (probe input, never a picture)', md.rows.some(r => r.line === '推进舱可能中弹，临修只能恢复部分推力。') && !m.rows.some(r => r.line === '推进舱可能中弹，临修只能恢复部分推力。'));
check('A4 D6 order list keeps tier / units / net while browsing (batch 1 and batch 3), the installed name line otherwise',
  J(A('browse-batch1').list) === J({ header: ['可选委托', '货量 / 上限 CR'], row: ['Ⅲ　矿带长期供货', '8 U     1685'] }) && A('final-offer-state').list.row[1] === '8 U     2135' && A('final-arrived').list.line === '矿带长期供货');
const order = n => { const L = lab(A(n)); return L.indexOf('其中履约奖励') - L.indexOf('本批净收入上限'); };
check('A5 D2 其中履约奖励 directly below 本批净收入上限 (batch 3 terms, arrived, refused)', ['final-offer-state', 'final-arrived', 'final-refused'].every(n => order(n) === 1), ['final-offer-state', 'final-arrived', 'final-refused'].map(order));
check('A6 D7 destination only: 去向 on every open state, no 路线 row anywhere', D.order.every(n => !lab(A(n)).includes('路线')) && ['browse-batch1', 'first-arrived', 'first-settled', 'final-offer-state', 'final-refused'].every(n => rows(A(n))['去向'] === '砾环采掘点'));
check('A7 risk only before acceptance: no 航线风险 / premium line on arrived, refused or settled frames', ['first-arrived', 'first-settled', 'final-arrived', 'final-refused'].every(n => !lab(A(n)).includes('航线风险') && !A(n).rows.some(r => r.line)));
m = A('final-settled'); check('A8 D3 / D5 completion: 三批已完成, 本批实收 2135 CR + 其中履约奖励 450 CR from the matching receipt BR-004, 查看新订单', m.status === '三批已完成' && J(m.rows) === J([['本批实收', '2135 CR'], ['其中履约奖励', '450 CR']]) && m.primary.caption === '查看新订单', m);
m = A('completed-at-origin'); check('A9 D4 completed agreement at the origin: status, receipt rows, no acceptance action', !m.primary && m.status === '三批已完成' && rows(m)['本批实收'] === '2135 CR', m);
m = A('probe-ordinary-latest');
check('A10 backup: after the ordinary BR-005 became business.latest the agreement stays 三批已完成, its money is hidden (no 1685 from BR-005, no 2135 from a preview), gap named, no action',
  m.status === '三批已完成' && m.rows.length === 0 && !m.primary && m.gaps.some(g => /BR-005/.test(g)) && !/1685|2135/.test(J(m.rows)), m);
fs.writeFileSync(path.join(OUT, 'completion-latest.json'), JSON.stringify({ schema: 'ui17-completion-latest/1', probe: F['probe-ordinary-latest'].source, latest: F['probe-ordinary-latest'].business.latest,
  card: { status: m.status, rows: m.rows, primary: m.primary }, missing: m.gaps, matching: { frame: 'final-settled / completed-at-origin', latest: F['final-settled'].business.latest.id, card: A('final-settled').rows },
  rule: 'completion money only from business.latest whose order is this final batch and which carries completion_bonus; otherwise the agreement stays 三批已完成 with the money hidden and the missing receipt named; never the ordinary receipt or the offer preview' }, null, 1));
(async () => {
  const br = await chromium.launch({ executablePath: EDGE, headless: true }); const url = pathToFileURL(HTML).href; const shots = {};
  const KEY = [['browse-batch1', 'supply-p2-01-terms-risk.png'], ['final-refused', 'supply-p2-02-final-refused.png'], ['final-settled', 'supply-p2-03-completed.png']];
  for (const [w, h] of [[1920, 1080], [1280, 720]]) {
    const T = h + 'p '; const pg = await br.newPage({ viewport: { width: w, height: h } }); await pg.goto(url + '?card=1&r=' + h); await pg.waitForFunction(() => window.__ready);
    const S = () => pg.evaluate(() => window.__state()), set = o => pg.evaluate(o => window.__set(o), o); const lay = [], mism = [];
    for (const n of D.order) { await set({ frame: n, failedAccept: false }); const s = await S(); const mm = s.model;
      if (s.overflow || s.minFontPx < (h === 720 ? 13 : 19.5) || s.buttons.length > 1) lay.push([n, s.overflow, s.minFontPx]);
      if (J(s.rows) !== J(mm.rows.filter(Array.isArray)) || J(s.lines) !== J(mm.rows.filter(r => !Array.isArray(r)).map(r => r.line)) || (mm.list.row && !s.listText.includes(mm.list.row[1]))) mism.push(n); }
    check(T + 'B1 every frame: card rows / lines / list exactly as the adapter, no overflow, smallest type ok, at most one button', lay.length === 0 && mism.length === 0, { lay, mism });
    for (const [n, f] of KEY) { await set({ frame: n, failedAccept: false }); const p = path.join(OUT, 'frames', String(h), f); fs.mkdirSync(path.dirname(p), { recursive: true }); await pg.locator('#card').screenshot({ path: p }); (shots[h] = shots[h] || []).push(path.relative(OUT, p).split(path.sep).join('/')); }
    await pg.close();
  }
  await br.close();
  const out = { passed: Object.values(res).filter(Boolean).length, total: Object.keys(res).length, errors, checks: res, frames: shots, keyFrames: KEY, reused: 'P1 18/18 (staging-p1 supply-p1-check.json) for unchanged branches' };
  fs.writeFileSync(path.join(OUT, 'supply-p2-check.json'), JSON.stringify(out, null, 1)); console.log('SA2_SHOTS', out.passed + '/' + out.total, errors.join('\n')); process.exit(errors.length ? 1 : 0);
})();

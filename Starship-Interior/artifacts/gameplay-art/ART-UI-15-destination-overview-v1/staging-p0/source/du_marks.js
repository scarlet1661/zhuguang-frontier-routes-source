// ART-UI-15 backup (Claude, MAIN442): three small place marks — 空间站, 地表港, 开采点 — as plain geometry on a 16-unit grid.
// Writes place-marks.json (the geometry), place-marks.svg (editable), place-marks-board.html and place-marks-board.png (small sizes, three tints, greyscale),
// and checks that the three stay apart at 12 px and readable without colour. Independent of the main preview; nothing here is installed.
// Usage: node du_marks.js <playwright-core dir> <edge exe> <out dir> <overview.json>
const [PW, EDGE, OUT, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const K = JSON.parse(fs.readFileSync(DATA, 'utf8')).colours; const PANEL = '#0e1a1f';
const dome = Array.from({ length: 13 }, (_, i) => { const a = Math.PI + i * Math.PI / 12; return [+(8 + 5 * Math.cos(a)).toFixed(3), +(11.5 + 5 * Math.sin(a)).toFixed(3)]; });
const MARKS = {
  station: { name: '空间站', reading: 'a ring with two arms', prims: [{ t: 'ring', cx: 8, cy: 8, r: 4, sw: 2 }, { t: 'rect', x: 0.5, y: 7, w: 2.5, h: 2 }, { t: 'rect', x: 13, y: 7, w: 2.5, h: 2 }] },
  surface: { name: '地表港', reading: 'a dome on a ground line', prims: [{ t: 'poly', pts: dome }, { t: 'rect', x: 1, y: 12.5, w: 14, h: 2 }] },
  mining: { name: '开采点', reading: 'a drill point under a beam', prims: [{ t: 'rect', x: 3, y: 2, w: 10, h: 2 }, { t: 'poly', pts: [[5, 5.5], [11, 5.5], [8, 14]] }] }
};
const svgPrims = (m, col) => m.prims.map(p => p.t === 'ring' ? `<circle cx="${p.cx}" cy="${p.cy}" r="${p.r}" fill="none" stroke="${col}" stroke-width="${p.sw}"/>` : p.t === 'rect' ? `<rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}" fill="${col}"/>` : `<polygon points="${p.pts.map(z => z.join(',')).join(' ')}" fill="${col}"/>`).join('');
const errors = []; const res = {}; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 500) : '')); };
const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4)); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
(async () => {
  fs.mkdirSync(OUT, { recursive: true }); const ids = Object.keys(MARKS); const TINT = [['teal', K.teal, '当前'], ['amber', K.amber, '目的地'], ['sub', K.sub, '其它']];
  fs.writeFileSync(path.join(OUT, 'place-marks.json'), JSON.stringify({ schema: 'ui15-place-marks/1', grid: 16, note: 'filled shapes on a 16-unit grid; ring = a circle outline of the given stroke width. The shape carries the kind of place, the tint carries nothing on its own.', tints: Object.fromEntries(TINT.map(t => [t[0], t[1]])), marks: MARKS }, null, 1));
  fs.writeFileSync(path.join(OUT, 'place-marks.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 32" width="320" height="128">\n<rect width="80" height="32" fill="${PANEL}"/>\n` + ids.map((id, i) => `<g id="mark-${id}" transform="translate(${8 + i * 24} 8)"><title>${MARKS[id].name}</title>${svgPrims(MARKS[id], K.sub)}</g>`).join('\n') + '\n</svg>\n');
  const cell = (id, size, col) => `<svg width="${size}" height="${size}" viewBox="0 0 16 16">${svgPrims(MARKS[id], col)}</svg>`; const SIZES = [12, 16, 24, 32];
  const block = grey => `<div class="blk${grey ? ' grey' : ''}"><h2>${grey ? '去色' : '原色'}</h2><table><tr><th></th>${SIZES.map(s => `<th colspan="3">${s} px</th>`).join('')}</tr>` + ids.map(id => `<tr><td class="n">${MARKS[id].name}</td>${SIZES.map(s => TINT.map(t => `<td>${cell(id, s, t[1])}</td>`).join('')).join('')}</tr>`).join('') + '</table></div>';
  const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>地点标记检查板</title><style>body{margin:0;background:${PANEL};color:#a9bcba;font:14px "Microsoft YaHei",sans-serif;padding:18px;width:900px}h1{font-size:16px;margin:0 0 4px;color:#e8efec}p{margin:0 0 10px;color:#5e777c}h2{font-size:14px;margin:10px 0 4px}td{padding:5px 7px;vertical-align:middle;text-align:center}td.n{text-align:left;padding-right:14px;color:#e8efec}th{font-weight:400;color:#5e777c;font-size:12px}.grey{filter:grayscale(1)}svg{display:block}</style></head><body><h1>地点标记检查板（作者用，不是玩家画面）</h1><p>每组三列依次为青、琥珀、灰三种色调；下半为同一内容去色。</p>${block(false)}${block(true)}<canvas id="c" width="12" height="12" style="display:none"></canvas></body></html>`;
  fs.writeFileSync(path.join(OUT, 'place-marks-board.html'), html);
  const browser = await chromium.launch({ executablePath: EDGE, headless: true }); const p = await browser.newPage({ viewport: { width: 936, height: 420 }, deviceScaleFactor: 1 }); p.on('pageerror', e => errors.push(String(e)));
  await p.goto(pathToFileURL(path.join(OUT, 'place-marks-board.html')).href);
  // coverage masks at 12 px and at 16 px, drawn by the browser from the same geometry
  const masks = await p.evaluate(async ([marks, sizes]) => { const out = {}; for (const size of sizes) for (const [id, svg] of Object.entries(marks)) { const im = new Image(); im.src = 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 16 16">${svg}</svg>`); await im.decode(); const c = document.createElement('canvas'); c.width = c.height = size; const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, size, size).data; out[id + '@' + size] = Array.from({ length: size * size }, (_, i) => d[i * 4 + 3] >= 128 ? 1 : 0); } return out; }, [Object.fromEntries(ids.map(id => [id, svgPrims(MARKS[id], '#ffffff')])), [12, 16]]);
  for (const size of [12, 16]) { for (const id of ids) { const n = masks[id + '@' + size].reduce((a, b) => a + b, 0); check(`${MARKS[id].name} at ${size} px keeps enough ink (${n} of ${size * size} pixels, between 15% and 60%)`, n >= .15 * size * size && n <= .6 * size * size, n); }
    for (let i = 0; i < 3; i++) for (let j = i + 1; j < 3; j++) { const a = masks[ids[i] + '@' + size], b = masks[ids[j] + '@' + size]; let diff = 0, uni = 0; a.forEach((v, k) => { if (v || b[k]) uni++; if (v !== b[k]) diff++; }); check(`${MARKS[ids[i]].name} / ${MARKS[ids[j]].name} at ${size} px: silhouettes differ in at least half of their joint area (${diff} of ${uni})`, diff / uni >= .5, [diff, uni]); } }
  for (const [nm, col] of TINT.map(t => [t[0], t[1]])) check(`tint ${nm} against the panel: contrast at least 4.5 (${ratio(col, PANEL).toFixed(2)})`, ratio(col, PANEL) >= 4.5);
  const grey = h => { const v = Math.round(255 * Math.pow(lum(h) <= .0031308 ? 12.92 * lum(h) : 1.055 * Math.pow(lum(h), 1 / 2.4) - .055, 1)); const s = v.toString(16).padStart(2, '0'); return '#' + s + s + s; };
  for (const [nm, col] of TINT.map(t => [t[0], t[1]])) check(`tint ${nm} without colour still stands off the panel: contrast at least 4.5 (${ratio(grey(col), grey(PANEL)).toFixed(2)})`, ratio(grey(col), grey(PANEL)) >= 4.5);
  check('without colour the three tints are NOT told apart reliably (teal / amber luminance within 1.3) — so the kind of place is carried by the shape alone', ratio(grey(K.teal), grey(K.amber)) < 1.3, ratio(grey(K.teal), grey(K.amber)));
  await p.screenshot({ path: path.join(OUT, 'place-marks-board.png'), fullPage: true }); await browser.close();
  const tot = Object.keys(res).length, ok = Object.values(res).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'place-marks-check.json'), JSON.stringify({ task: 'ART-UI-15 backup: three place marks', passed: ok, total: tot, errors, checks: res }, null, 1));
  console.log('DU_MARKS', ok + '/' + tot, errors.length ? 'ERRORS\n' + errors.join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

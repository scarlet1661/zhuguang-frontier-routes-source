// ART-UI-15 destination overview staging-p0 (Claude, MAIN442): checks, the six frames and the editable SVG.
//   A  the adapter alone (node): ends, regions, labels, readout, nothing invented, every docked pair
//   B  the page (headless Edge): installed panel geometry, port buttons as the only operation, read-only in transit
// Usage: node du_shots.js <playwright-core dir> <edge exe> <destination-overview.html> <out dir> <overview-adapter.js> <overview.json>
const [PW, EDGE, HTML, OUT, ADAPTER, DATA] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url'); const { adapt, list } = require(ADAPTER);
const D = JSON.parse(fs.readFileSync(DATA, 'utf8')); const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const res = {}; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b); const ids = D.places.map(p => p.id); const name = Object.fromEntries(D.places.map(p => [p.id, p.name]));
const docked = (dock, destination, preview) => ({ data: D, ui: { docked: true, dock, destination }, preview: preview === undefined ? { valid: true, straightMetres: D.straight[dock] && D.straight[dock][destination] ? D.straight[dock][destination].straightMetres : null } : preview });
const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
// every label inside its view, clear of every mark, stem, other label and the scale bar
function clean(V) { const bad = []; if (!V) return bad; const [W, H] = V.size; const L = V.items.filter(i => i.label);
  for (const a of L) { const b = a.labelBox; if (!a.labelClear) bad.push([a.label, 'not clear']); if (b.x < 0 || b.y < 0 || b.x + b.w > W || b.y + b.h > H) bad.push([a.label, 'outside']);
    for (const m of V.items) if (hit(b, { x: m.at[0] - 7, y: m.at[1] - 7, w: 14, h: 14 })) bad.push([a.label, 'on a mark']); for (const o of L) if (o !== a && hit(b, o.labelBox)) bad.push([a.label, o.label]); }
  return bad; }
(async () => {
  let a = adapt(docked('haven', 'meadow'));
  check('A near: current 启明港, destination 麦穗站; both in one region of the overview; local zoom shows that region with its body and all three places named', a.from === 'haven' && a.to === 'meadow' && eq(a.overview.items.map(i => i.role), ['both', 'other', 'other', 'other']) && a.local && a.local.region === 0 && a.local.bodies.length === 1 && eq(a.local.items.map(i => i.id + ':' + i.role), ['meadow:to', 'haven:from', 'agri_surface:other']) && a.local.items.every(i => i.label === name[i.id]), a);
  check('A near: readout is the installed format of the given straight distance', a.readout === '直线 11540.4 km', a.readout);
  a = adapt(docked('haven', 'belt_mine'));
  check('A outer: overview marks two different regions, labels are the two place names, local zoom is the outer belt with height stems and no body', eq(a.overview.items.map(i => i.role + ':' + i.label), ['from:启明港', 'other:', 'other:', 'to:砾环采掘点']) && a.local.region === 3 && a.local.stems && a.local.bodies.length === 0 && eq(a.local.items.map(i => i.id + ':' + i.role), ['belt_mine:to', 'outer_hub:other', 'silent_relay:other']), a.overview.items);
  check('A outer: readout', a.readout === '直线 ' + D.straight.haven.belt_mine.label && /^直线 \d+\.\d\d万 km$/.test(a.readout), a.readout);
  a = adapt({ data: D, ui: { docked: false, hasTransit: true, origin: 'haven', destination: 'outer_hub' }, preview: null });
  check('A transit: read-only, origin and destination only, legend says 出发, no distance', a.readOnly && a.from === 'haven' && a.to === 'outer_hub' && a.legend.from === '出发' && a.legend.to === '目的地' && a.readout === null && a.local.region === 3, a);
  check('A transit: a preview passed by mistake still gives no readout', adapt({ data: D, ui: { docked: false, hasTransit: true, origin: 'haven', destination: 'outer_hub' }, preview: { valid: true, straightMetres: 5 } }).readout === null);
  const prims = list(adapt(docked('haven', 'belt_mine'))); const longLines = prims.filter(p => p.t === 'line' && Math.hypot(p.x2 - p.x1, p.y2 - p.y1) > 30 && !(p.y1 >= 108 && p.y1 <= 122 || p.y2 >= 108 && p.y2 <= 122) && p.x1 !== p.x2 && p.y1 !== p.y2);
  check('A no route line: the display list holds no slanted line except the two zoom guides between the views; the output has no route field', longLines.length === 0 && !('route' in a) && !JSON.stringify(prims).includes('route'), longLines);
  check('A nothing is moved: every mark sits exactly on the projected installed position', adapt(docked('haven', 'belt_mine')).overview.items.every((i, n) => eq(i.at, D.overview.regions[n].at)) && [0, 2, 3].every(r => { const v = adapt(docked('relay', D.regions[r].places[0])).local; return v.items.every(i => eq(i.at, D.locals[r].places.find(p => p.id === i.id).at)); }));
  let n = 0, bad = []; for (const f of ids) for (const t of ids) { if (f === t) continue; n++; const v = adapt(docked(f, t)); for (const b of clean(v.overview).concat(clean(v.local))) bad.push([f, t].concat(b)); if (!v.shown || v.from !== f || v.to !== t) bad.push([f, t, 'ends']); }
  check('A all ' + n + ' docked pairs: both ends marked, every label inside its view and clear of marks, stems, other labels and the scale bar', n === 56 && bad.length === 0, bad.slice(0, 8));
  bad = []; for (const f of ids) for (const t of ids) { if (f === t) continue; const v = adapt({ data: D, ui: { docked: false, hasTransit: true, origin: f, destination: t } }); for (const b of clean(v.overview).concat(clean(v.local))) bad.push([f, t].concat(b)); }
  check('A all 56 transfers in transit: labels clean as well', bad.length === 0, bad.slice(0, 8));
  a = adapt(docked('haven', 'relay')); check('A a lone place (远望站) gets no local zoom: nothing to separate', a.local === null && a.overview.items[1].role === 'to' && a.height === D.overview.size[1] + 26, a.local);
  a = adapt(docked('haven', 'mine_surface')); check('A 石脊矿港: local zoom shows the port on its body', a.local && a.local.bodies.length === 1 && a.local.items.length === 1 && Math.abs(Math.hypot(a.local.items[0].at[0] - a.local.bodies[0].at[0], a.local.items[0].at[1] - a.local.bodies[0].at[1]) - a.local.bodies[0].radiusUnits) < a.local.bodies[0].radiusUnits * .6, a.local);
  a = adapt(docked('haven', '')); check('A no destination chosen: only the current place is marked', a.shown && a.from === 'haven' && a.to === null && a.legend.to === null && a.readout === null && a.overview.items.filter(i => i.role !== 'other').length === 1, a.overview && a.overview.items);
  a = adapt(docked('haven', 'haven')); check('A destination equal to the dock is no destination', a.to === null && a.readout === null);
  a = adapt(docked('haven', 'nowhere_9')); check('A an unknown destination id marks nothing', a.to === null && a.readout === null && a.overview.items.filter(i => i.role !== 'other').length === 1);
  a = adapt({ data: D, ui: { docked: true, dock: 'atlantis', destination: 'elsewhere' } }); check('A two unknown ids: the block is not shown', a.shown === false && a.height === 0 && list(a).length === 0);
  a = adapt({ data: D, ui: { dock: 'haven', destination: 'meadow' } }); check('A docking flag missing and no transfer: no current place is claimed; the destination alone is marked', a.from === null && a.to === 'meadow' && a.legend.from === null && a.readout === null, a);
  for (const v of [null, undefined, NaN, Infinity, -1, '12']) { a = adapt(docked('haven', 'meadow', { valid: true, straightMetres: v })); check('A straight distance ' + String(v) + ' (' + typeof v + ') is hidden', a.readout === null, a.readout); }
  check('A preview not valid hides the distance', adapt(docked('haven', 'meadow', { valid: false, straightMetres: 1000 })).readout === null);
  check('A installed distance format on both sides of 100000 km', adapt(docked('haven', 'meadow', { valid: true, straightMetres: 99999900 })).readout === '直线 99999.9 km' && adapt(docked('haven', 'meadow', { valid: true, straightMetres: 123456789000 })).readout === '直线 12345.68万 km');
  check('A scale bars differ between the overview and every local view (none is the overview scale)', D.locals.filter(l => l.shown).every(l => l.scaleBar.label !== D.overview.scaleBar.label && l.scaleBar.units >= 30 && l.scaleBar.units <= 120) && D.overview.scaleBar.units >= 30 && D.overview.scaleBar.units <= 120, D.locals.map(l => l.scaleBar));
  const TXT = JSON.stringify([adapt(docked('haven', 'belt_mine')), adapt(docked('haven', 'meadow'))].map(list)); check('A no word the player picture must not carry: 真实比例, 轨道, 跃迁, 秒', !/真实比例|轨道|跃迁|秒/.test(TXT));
  // ---------------- the editable SVG: the same display lists
  const K = Object.assign({ panel: '#0e1a1f', well: '#0a151a', body: '#13282e' }, D.colours), col = c => K[c] || c, esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'); let svg = '', oy = 0; const fx = JSON.parse(fs.readFileSync(path.join(path.dirname(ADAPTER), 'fixture.json'), 'utf8'));
  for (const [id, s] of Object.entries(fx.states)) { const A = adapt({ data: D, ui: s, preview: s.docked ? { valid: true, straightMetres: D.straight[s.dock][s.destination].straightMetres } : null }); const at = v => (s2 => s2 ? ` fill="${col(s2)}"` : ' fill="none"')(v.fill) + (v.stroke ? ` stroke="${col(v.stroke)}" stroke-width="${v.sw}"` : '');
    svg += `<g id="state-${id}" transform="translate(14 ${oy + 14})"><title>${esc(s.title)}</title>\n` + list(A).map(p => p.t === 'rect' ? `<rect x="${p.x}" y="${p.y}" width="${p.w}" height="${p.h}"${at(p)}/>` : p.t === 'line' ? `<line x1="${p.x1}" y1="${p.y1}" x2="${p.x2}" y2="${p.y2}" stroke="${col(p.stroke)}" stroke-width="${p.sw}"/>`
      : p.t === 'circle' ? `<circle cx="${p.cx}" cy="${p.cy}" r="${p.r}"${at(p)}/>` : p.t === 'poly' ? `<polygon points="${p.pts.map(z => z.join(',')).join(' ')}"${at(p)}/>` : `<text x="${p.x}" y="${p.y}" font-size="${p.size}" fill="${col(p.fill)}" dominant-baseline="central"${p.anchor === 'end' ? ' text-anchor="end"' : ''}>${esc(p.s)}</text>`).join('\n') + '\n</g>\n'; oy += A.height + 28; }
  fs.writeFileSync(path.join(mk(OUT), 'destination-overview.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 ${oy}" width="380" height="${oy}" font-family="Microsoft YaHei, Noto Sans SC, sans-serif">\n<rect width="380" height="${oy}" fill="${K.panel}"/>\n${svg}</svg>\n`);
  check('A editable SVG: three state groups, text kept as text', (svg.match(/<g id="state-/g) || []).length === 3 && svg.includes('<text') && svg.includes('砾环采掘点'));
  // ---------------- B: the page
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, state) { const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 }, deviceScaleFactor: 1 }); p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1&state=${state}`); await p.waitForFunction(() => window.__ready); return p; }
  const St = p => p.evaluate(() => __state()); const inside = s => s.block && s.block.x === 1522 && s.block.w === 352 && s.block.y + s.block.h <= s.page.y + s.page.h;
  const amber = (p, s, r) => p.evaluate(([b, k]) => { const c = document.getElementById('card').getContext('2d'), d = c.getImageData(Math.round(b.x * k), Math.round(b.y * k), Math.round(b.w * k), Math.round(b.h * k)).data; let am = 0, te = 0; for (let i = 0; i < d.length; i += 4) { if (d[i] > 220 && d[i + 1] > 150 && d[i + 1] < 210 && d[i + 2] < 120) am++; if (d[i] < 130 && d[i + 1] > 180 && d[i + 2] > 170 && d[i + 2] < 220) te++; } return [am, te]; }, [s.block, r / 1080]);
  for (const r of [1080, 720]) {
    const t = 'B r' + r + ' '; const dir = mk(path.join(OUT, 'frames', String(r)));
    let p = await open(r, 'near'), s = await St(p), px = await amber(p, s, r);
    check(t + 'panel at the installed size: 380 SU wide, 32 from the right and top; the preview fills the 352 SU inner width and the page ends above the bottom 100 SU margin', s.page.w === 380 && s.page.x === 1508 && s.page.y === 32 && inside(s) && s.page.y + s.page.h <= 980 && s.hits.every(h => h.x >= 1522 && h.x + h.w <= 1874), [s.page, s.block]);
    check(t + 'near: seven port buttons are the only hit areas; nothing inside the preview can be clicked', s.hits.length === 7 && s.hits.every(h => h.id.startsWith('port:') && (h.y + h.h <= s.block.y || h.y >= s.block.y + s.block.h)), s.hits.map(h => h.id));
    check(t + 'near: both marks are really drawn (amber and teal pixels inside the block)', px[0] > 20 && px[1] > 20, px); await p.screenshot({ path: path.join(dir, 'k01-near-port-choice.png') });
    await p.evaluate(() => __click('port:belt_mine')); s = await St(p); const viaClick = JSON.stringify(s.A); await p.close();
    p = await open(r, 'outer'); s = await St(p); px = await amber(p, s, r);
    check(t + 'outer: choosing 砾环采掘点 with the existing button gives exactly the outer state; the preview follows the selection', JSON.stringify(s.A) === viaClick && s.A.to === 'belt_mine' && s.A.local.region === 3 && inside(s) && s.page.y + s.page.h <= 980 && px[0] > 20 && px[1] > 20, [s.page, px]); await p.screenshot({ path: path.join(dir, 'k02-outer-destination.png') });
    await p.evaluate(() => __click('port:relay')); s = await St(p); check(t + 'choosing 远望站: no local zoom, shorter block', s.A.local === null && s.A.to === 'relay' && inside(s), s.block); await p.close();
    p = await open(r, 'transit'); s = await St(p); px = await amber(p, s, r);
    check(t + 'transit: no port list and no hit area at all, preview present and read-only, no distance', s.hits.length === 0 && s.A.readOnly && s.A.readout === null && inside(s) && px[0] > 20 && px[1] > 20, [s.hits, px]);
    await p.evaluate(() => __click('port:meadow')); const s2 = await St(p); check(t + 'transit: a port command changes nothing', JSON.stringify(s2.A) === JSON.stringify(s.A)); await p.screenshot({ path: path.join(dir, 'k03-transit-read-only.png') }); await p.close();
  }
  await browser.close(); const tot = Object.keys(res).length, ok = Object.values(res).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'overview-check.json'), JSON.stringify({ task: 'ART-UI-15 destination overview staging-p0 (MAIN442)', passed: ok, total: tot, errors, scope: 'adapter alone under node (A), page geometry and operation entry under headless Edge (B). No Unreal, no GPU.', checks: res }, null, 1));
  console.log('DU_SHOTS', ok + '/' + tot, errors.length ? 'ERRORS\n' + errors.slice(0, 14).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();

// ART-UI-15 destination overview staging-p0 (Claude, MAIN442): the read-only presentation adapter of the spatial preview.
// One pure function: explicit inputs in, a display list out. It plans no route, draws no route line (there is no installed route array to read),
// moves no place and offers no command. Unknown ids and missing values are left out, never guessed.
//   input.data     overview.json: the eight installed places, their regions and the fixed oblique projection (computed by du_prep.py)
//   input.ui       docked (WFUI225 Docked), dock (G.Flight.State.Dock), destination (G.Flight.Destination), hasTransit (FSnapshot.HasTransit), origin (transfer origin id)
//   input.preview  WFRoutePreview::Query of the selected destination while docked: { valid, straightMetres }
(function (root) {
  const FONT = 15, GAP = 14, LEGEND = 26, FRAME = 13, num = v => typeof v === 'number' && isFinite(v);
  // the installed distance format (WayfarerRoutePreview.cpp)
  const km = m => { const k = m / 1000; return k >= 100000 ? (k / 10000).toFixed(2) + '万 km' : k.toFixed(1) + ' km'; };
  const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  const around = (p, r) => ({ x: p[0] - r, y: p[1] - r, w: 2 * r, h: 2 * r });
  // labels never move a mark: each label tries eight positions around its own mark and takes the first that touches nothing
  function label(items, W, H, blocked) {
    const taken = blocked.slice();
    for (const it of items) { taken.push(around(it.at, it.keep || 8)); if (it.foot) taken.push({ x: it.at[0] - 2, y: Math.min(it.at[1], it.foot[1]), w: 4, h: Math.abs(it.foot[1] - it.at[1]) }); }
    for (const it of items) {
      if (!it.label) continue; const w = it.label.length * FONT, h = FONT + 3, [x, y] = it.at;
      const g = (it.keep || 8) + 4, d = g - 2;
      const cand = [[x + g, y - h / 2], [x - g - w, y - h / 2], [x - w / 2, y - g - h], [x - w / 2, y + g], [x + d, y - h - 5], [x + d, y + 5], [x - d - w, y - h - 5], [x - d - w, y + 5]].map(c => ({ x: c[0], y: c[1], w, h }));
      const score = b => (b.x < 3 || b.y < 3 || b.x + b.w > W - 3 || b.y + b.h > H - 3 ? 10 : 0) + taken.filter(t => hit(b, t)).length;
      let best = cand[0]; for (const c of cand) if (score(c) < score(best)) best = c;
      it.labelBox = { x: +best.x.toFixed(2), y: +best.y.toFixed(2), w, h }; it.labelClear = score(best) === 0; taken.push(best);
    }
  }
  function adapt(input) {
    const D = input.data, U = input.ui || {}, P = input.preview || null, byId = Object.fromEntries(D.places.map(p => [p.id, p])), known = id => typeof id === 'string' && byId[id] ? id : null;
    const docked = U.docked === true, transit = !docked && U.hasTransit === true;
    const from = docked ? known(U.dock) : transit ? known(U.origin) : null, to = known(U.destination) && U.destination !== from ? U.destination : null;
    if (!from && !to) return { shown: false, from: null, to: null, readOnly: !docked, overview: null, local: null, readout: null, height: 0 };
    const rf = from ? byId[from].region : -1, rt = to ? byId[to].region : -1, focus = to ? rt : rf;
    const ov = { size: D.overview.size, bar: D.overview.scaleBar, items: D.overview.regions.map(r => ({ region: r.index, at: r.at, foot: r.foot, role: r.index === rf && r.index === rt ? 'both' : r.index === rf ? 'from' : r.index === rt ? 'to' : 'other',
      label: r.index === rf ? byId[from].name : r.index === rt ? byId[to].name : '' })), focus };
    // the overview keeps its scale bar at the top left: no place lies there and the zoom guides only run downwards; a local view keeps it at the bottom left
    ov.barX = 10; ov.barY = 14;
    const bar = (b, y, x) => ({ x: x - 8, y: y - 12, w: b.units + 24 + b.label.length * 9, h: 24 });
    const L = D.locals[focus], fi = ov.items[focus], guides = L.shown ? [-FRAME, FRAME].map(dx => ({ x: fi.at[0] + dx - 2, y: fi.at[1] + FRAME, w: 4, h: ov.size[1] - fi.at[1] - FRAME })) : []; if (L.shown) fi.keep = FRAME + 2;
    label(ov.items.filter(i => i.label).concat(ov.items.filter(i => !i.label)), ov.size[0], ov.size[1], [bar(ov.bar, ov.barY, ov.barX)].concat(guides));
    let local = null;
    if (L.shown) {
      const order = id => id === to ? 0 : id === from ? 1 : 2, header = D.regions[focus].header || '';
      local = { region: focus, size: L.size, bar: L.scaleBar, barX: 10, barY: L.size[1] - 12, stems: L.stems, bodies: L.bodies, caption: header, captionBox: header ? { x: 8, y: 6, w: header.length * 13, h: 16 } : null, items: L.places.map(p => ({ id: p.id, at: p.at, foot: L.stems ? p.foot : null, role: p.id === from ? 'from' : p.id === to ? 'to' : 'other', label: byId[p.id].name })).sort((a, b) => order(a.id) - order(b.id)) };
      label(local.items, L.size[0], L.size[1], [bar(L.scaleBar, L.size[1] - 12, 10)].concat(header ? [local.captionBox] : []));
    }
    // one readout: the straight distance of the docked preview, only when the installed query gave a finite number
    const readout = docked && from && to && P && P.valid === true && num(P.straightMetres) && P.straightMetres >= 0 ? '直线 ' + km(P.straightMetres) : null;
    const out = { shown: true, from, to, readOnly: !docked, legend: { from: from ? (docked ? '当前' : '出发') : null, to: to ? '目的地' : null }, overview: ov, local, readout };
    out.height = ov.size[1] + (local ? GAP + local.size[1] : 0) + LEGEND; return out;
  }
  // ---- the display list: plain primitives in Slate units, origin at the top left of the block, 352 wide. Canvas and SVG both draw exactly this.
  function markPrims(o, x, y, role, s) {
    const k = s || 1, sq = h => [[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h]], di = h => [[x, y - h], [x + h, y], [x, y + h], [x - h, y]];
    if (role === 'from') o.push({ t: 'poly', pts: sq(5 * k), fill: 'teal' });
    else if (role === 'to') o.push({ t: 'poly', pts: di(8 * k), fill: 'panel', stroke: 'amber', sw: 2.5 * k });
    else if (role === 'both') { o.push({ t: 'poly', pts: di(11 * k), fill: 'panel', stroke: 'amber', sw: 2.5 * k }); o.push({ t: 'poly', pts: sq(4 * k), fill: 'teal' }); }
    else o.push({ t: 'circle', cx: x, cy: y, r: 3 * k, fill: 'panel', stroke: 'sub', sw: 1.5 * k });
  }
  function view(o, V, oy, withBodies) {
    const [W, H] = V.size; o.push({ t: 'rect', x: 1, y: oy + 1, w: W - 2, h: H - 2, stroke: 'rule', sw: 2, fill: 'well' });
    if (withBodies) for (const b of V.bodies) o.push({ t: 'circle', cx: b.at[0], cy: oy + b.at[1], r: b.radiusUnits, fill: 'body', stroke: 'rule', sw: 2 });
    for (const it of V.items) if (it.foot && Math.abs(it.foot[1] - it.at[1]) > 2) { o.push({ t: 'line', x1: it.at[0], y1: oy + it.at[1], x2: it.foot[0], y2: oy + it.foot[1], stroke: 'dim', sw: 1 }); o.push({ t: 'line', x1: it.foot[0] - 4, y1: oy + it.foot[1], x2: it.foot[0] + 4, y2: oy + it.foot[1], stroke: 'dim', sw: 1 }); }
    for (const it of V.items.slice().reverse()) markPrims(o, it.at[0], oy + it.at[1], it.role);
    for (const it of V.items) if (it.label) o.push({ t: 'text', x: it.labelBox.x, y: oy + it.labelBox.y + it.labelBox.h / 2, s: it.label, size: FONT, fill: it.role === 'other' ? 'sub' : 'main' });
    const bx = V.barX, by = oy + V.barY;
    o.push({ t: 'line', x1: bx, y1: by, x2: bx + V.bar.units, y2: by, stroke: 'sub', sw: 2 }); o.push({ t: 'line', x1: bx, y1: by - 4, x2: bx, y2: by + 4, stroke: 'sub', sw: 2 }); o.push({ t: 'line', x1: bx + V.bar.units, y1: by - 4, x2: bx + V.bar.units, y2: by + 4, stroke: 'sub', sw: 2 });
    o.push({ t: 'text', x: bx + 8 + V.bar.units, y: by, s: V.bar.label, size: 13, fill: 'dim' });
    if (V.caption) o.push({ t: 'text', x: V.captionBox.x, y: oy + V.captionBox.y + 8, s: V.caption, size: 13, fill: 'dim' });
  }
  function list(A) {
    const o = []; if (!A.shown) return o; const OH = A.overview.size[1], W = A.overview.size[0]; view(o, A.overview, 0, false); let y = OH;
    if (A.local) { const f = A.overview.items.find(i => i.region === A.overview.focus), r = FRAME;
      o.push({ t: 'rect', x: f.at[0] - r, y: f.at[1] - r, w: 2 * r, h: 2 * r, stroke: 'sub', sw: 1 });
      for (const dx of [-r, r]) o.push({ t: 'line', x1: f.at[0] + dx, y1: f.at[1] + r, x2: f.at[0] + dx, y2: OH, stroke: 'rule', sw: 1 });      o.push({ t: 'line', x1: f.at[0] - r, y1: OH, x2: 0, y2: OH + GAP, stroke: 'sub', sw: 1 }); o.push({ t: 'line', x1: f.at[0] + r, y1: OH, x2: W, y2: OH + GAP, stroke: 'sub', sw: 1 });
      view(o, A.local, OH + GAP, true); y = OH + GAP + A.local.size[1]; }
    let x = 6; const cy = y + LEGEND / 2 + 2;
    if (A.legend.from) { markPrims(o, x + 6, cy, 'from'); o.push({ t: 'text', x: x + 18, y: cy, s: A.legend.from, size: 14, fill: 'sub' }); x += 18 + A.legend.from.length * 14 + 18; }
    if (A.legend.to) { markPrims(o, x + 8, cy, 'to', .75); o.push({ t: 'text', x: x + 20, y: cy, s: A.legend.to, size: 14, fill: 'sub' }); }
    if (A.readout) o.push({ t: 'text', x: W - 2, y: cy, s: A.readout, size: 15, fill: 'main', anchor: 'end' });
    return o;
  }
  root.adaptDestinationOverview = adapt; root.destinationOverviewList = list;
  if (typeof module !== 'undefined') module.exports = { adapt, list, km };
})(typeof window !== 'undefined' ? window : globalThis);

// ART-UI-15 destination overview staging-p1 (Claude, MAIN443): the read-only presentation adapter of the spatial preview.
// One pure function: explicit inputs in, a display list out. No clock, no route, no ship position, no command, nothing saved.
// Place names are 21 SU and secondary text (scale, legend, group caption) 18 SU: 14 px and 12 px at 720p. Nothing is ever shrunk to fit.
//   input.data      overview.json: the eight installed places, the display groups and the fixed oblique projection (du_prep.py)
//   input.snapshot  G.TransitPresentation(): HasTransit, Valid, Origin, Destination (stable place ids). Suspended and the phases are not read.
//   input.flight    dock (G.Flight.State.Dock), destination (G.Flight.Destination): stable place ids
//   input.preview   WFRoutePreview::Query of the selected destination while docked: { valid, straightMetres }
// Ends (MAIN443 receipt): an admitted transfer (HasTransit && Valid) gives origin = snapshot.Origin, destination = snapshot.Destination;
// otherwise a known dock gives current = dock, destination = flight.destination; otherwise no origin at all. Ids are never looked up from names.
(function (root) {
  const FONT = 21, SEC = 18, GAP = 14, ROW = 30, FRAME = 15, num = v => typeof v === 'number' && isFinite(v);
  const tw = (s, size) => Array.from(s).reduce((a, c) => a + (c.charCodeAt(0) > 0x2e7f ? size : c === ' ' ? size * .32 : size * .58), 0);
  // the installed distance format (WayfarerRoutePreview.cpp)
  const km = m => { const k = m / 1000; return k >= 100000 ? (k / 10000).toFixed(2) + '万 km' : k.toFixed(1) + ' km'; };
  const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  const around = (p, r) => ({ x: p[0] - r, y: p[1] - r, w: 2 * r, h: 2 * r });
  // labels never move a mark: each label tries eight positions around its own mark and takes the one that touches the least (0 = clear)
  function label(items, W, H, blocked) {
    const taken = blocked.slice();
    for (const it of items) { taken.push(around(it.at, it.keep || 9)); if (it.foot) taken.push({ x: it.at[0] - 2, y: Math.min(it.at[1], it.foot[1]), w: 4, h: Math.abs(it.foot[1] - it.at[1]) }); }
    for (const it of items) {
      if (!it.label) continue; const w = tw(it.label, FONT), h = FONT + 4, [x, y] = it.at, g = (it.keep || 9) + 4, d = g - 3;
      const cand = [[x + g, y - h / 2], [x - g - w, y - h / 2], [x - w / 2, y - g - h], [x - w / 2, y + g], [x + d, y - h - 4], [x + d, y + 4], [x - d - w, y - h - 4], [x - d - w, y + 4], [x - w * .25, y - g - h], [x - w * .75, y - g - h], [x - w * .25, y + g], [x - w * .75, y + g]].map(c => ({ x: c[0], y: c[1], w, h }));
      const score = b => (b.x < 4 || b.y < 4 || b.x + b.w > W - 4 || b.y + b.h > H - 4 ? 10 : 0) + taken.filter(t => hit(b, t)).length;
      let best = cand[0]; for (const c of cand) if (score(c) < score(best)) best = c;
      it.labelBox = { x: +best.x.toFixed(2), y: +best.y.toFixed(2), w, h }; it.labelClear = score(best) === 0; taken.push(best);
    }
  }
  function adapt(input) {
    const D = input.data, S = input.snapshot || {}, F = input.flight || {}, P = input.preview || null, byId = Object.fromEntries(D.places.map(p => [p.id, p])), known = id => typeof id === 'string' && byId[id] ? id : null;
    const transit = S.HasTransit === true && S.Valid === true, docked = !transit && known(F.dock) !== null;
    const from = transit ? known(S.Origin) : docked ? F.dock : null, want = transit ? known(S.Destination) : known(F.destination), to = want && want !== from ? want : null;
    if (!from && !to) return { shown: false, docked, transit, from: null, to: null, readOnly: !docked, overview: null, local: null, legend: { from: null, to: null }, readout: null, height: 0 };
    const rf = from ? byId[from].region : -1, rt = to ? byId[to].region : -1, focus = to ? rt : rf;
    const ov = { size: D.overview.size, bar: D.overview.scaleBar, barX: 12, barY: 20, items: D.overview.regions.map(r => ({ region: r.index, at: r.at, foot: r.foot, role: r.index === rf && r.index === rt ? 'both' : r.index === rf ? 'from' : r.index === rt ? 'to' : 'other',
      label: r.index === rf ? byId[from].name : r.index === rt ? byId[to].name : '' })), focus };
    const bar = (V) => ({ x: V.barX - 8, y: V.barY - 13, w: V.bar.units + 26 + tw(V.bar.label, SEC), h: 26 });
    const L = D.locals[focus], fi = ov.items[focus], guides = L.shown ? [-FRAME, FRAME].map(dx => ({ x: fi.at[0] + dx - 2, y: fi.at[1] + FRAME, w: 4, h: ov.size[1] - fi.at[1] - FRAME })) : []; if (L.shown) fi.keep = FRAME + 2;
    ov.barBox = bar(ov); label(ov.items.filter(i => i.label).concat(ov.items.filter(i => !i.label)), ov.size[0], ov.size[1], [ov.barBox].concat(guides));
    let local = null;
    if (L.shown) {
      const order = id => id === to ? 0 : id === from ? 1 : 2, header = D.regions[focus].header || '';
      local = { region: focus, size: L.size, bar: L.scaleBar, barX: 12, barY: L.size[1] - 18, stems: L.stems, bodies: L.bodies, caption: header, captionBox: header ? { x: 10, y: 8, w: tw(header, SEC), h: SEC + 4 } : null,
        items: L.places.map(p => ({ id: p.id, at: p.at, foot: L.stems ? p.foot : null, role: p.id === from ? 'from' : p.id === to ? 'to' : 'other', label: byId[p.id].name })).sort((a, b) => order(a.id) - order(b.id)) };
      local.barBox = bar(local); label(local.items, L.size[0], L.size[1], [local.barBox].concat(header ? [local.captionBox] : []));
    }
    // one readout: the straight distance of the docked preview, only when the installed query gave a finite number
    const readout = docked && from && to && P && P.valid === true && num(P.straightMetres) && P.straightMetres >= 0 ? '直线 ' + km(P.straightMetres) : null;
    const out = { shown: true, docked, transit, from, to, readOnly: !docked, legend: { from: from ? (docked ? '当前' : '出发') : null, to: to ? '目的地' : null }, overview: ov, local, readout };
    out.mapsBottom = ROW + ov.size[1] + (local ? GAP + local.size[1] : 0); out.height = out.mapsBottom + (readout ? ROW : 0); return out;
  }
  // ---- the display list: plain primitives in Slate units, origin at the top left of the block, 352 wide. Canvas and SVG both draw exactly this.
  function markPrims(o, x, y, role, s) {
    const k = s || 1, sq = h => [[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h]], di = h => [[x, y - h], [x + h, y], [x, y + h], [x - h, y]];
    if (role === 'from') o.push({ t: 'poly', pts: sq(6 * k), fill: 'teal' });
    else if (role === 'to') o.push({ t: 'poly', pts: di(9 * k), fill: 'panel', stroke: 'amber', sw: 2.5 * k });
    else if (role === 'both') { o.push({ t: 'poly', pts: di(12 * k), fill: 'panel', stroke: 'amber', sw: 2.5 * k }); o.push({ t: 'poly', pts: sq(4.5 * k), fill: 'teal' }); }
    else o.push({ t: 'circle', cx: x, cy: y, r: 3.5 * k, fill: 'panel', stroke: 'sub', sw: 1.5 * k });
  }
  function view(o, V, oy, withBodies) {
    const [W, H] = V.size; o.push({ t: 'rect', x: 1, y: oy + 1, w: W - 2, h: H - 2, stroke: 'rule', sw: 2, fill: 'well' });
    if (withBodies) for (const b of V.bodies) o.push({ t: 'circle', cx: b.at[0], cy: oy + b.at[1], r: b.radiusUnits, fill: 'body', stroke: 'rule', sw: 2 });
    for (const it of V.items) if (it.foot && Math.abs(it.foot[1] - it.at[1]) > 2) { o.push({ t: 'line', x1: it.at[0], y1: oy + it.at[1], x2: it.foot[0], y2: oy + it.foot[1], stroke: 'dim', sw: 1 }); o.push({ t: 'line', x1: it.foot[0] - 4, y1: oy + it.foot[1], x2: it.foot[0] + 4, y2: oy + it.foot[1], stroke: 'dim', sw: 1 }); }
    for (const it of V.items.slice().reverse()) markPrims(o, it.at[0], oy + it.at[1], it.role);
    for (const it of V.items) if (it.label) o.push({ t: 'text', x: it.labelBox.x, y: oy + it.labelBox.y + it.labelBox.h / 2, s: it.label, size: FONT, fill: it.role === 'other' ? 'sub' : 'main', role: 'placeName' });
    const bx = V.barX, by = oy + V.barY;
    o.push({ t: 'line', x1: bx, y1: by, x2: bx + V.bar.units, y2: by, stroke: 'sub', sw: 2 }); o.push({ t: 'line', x1: bx, y1: by - 5, x2: bx, y2: by + 5, stroke: 'sub', sw: 2 }); o.push({ t: 'line', x1: bx + V.bar.units, y1: by - 5, x2: bx + V.bar.units, y2: by + 5, stroke: 'sub', sw: 2 });
    o.push({ t: 'text', x: bx + 8 + V.bar.units, y: by, s: V.bar.label, size: SEC, fill: 'sub', role: 'scale' });
    if (V.caption) o.push({ t: 'text', x: V.captionBox.x, y: oy + V.captionBox.y + V.captionBox.h / 2, s: V.caption, size: SEC, fill: 'sub', role: 'caption' });
  }
  function list(A) {
    // order: legend row, overview, local zoom, distance row. The legend and both views are what a selection changes, so they come first.
    const o = []; if (!A.shown) return o; const T = ROW, OH = A.overview.size[1], W = A.overview.size[0]; let x = 6; const cy = ROW / 2 - 2;
    if (A.legend.from) { markPrims(o, x + 7, cy, 'from'); o.push({ t: 'text', x: x + 22, y: cy, s: A.legend.from, size: SEC, fill: 'sub', role: 'legend' }); x += 22 + tw(A.legend.from, SEC) + 22; }
    if (A.legend.to) { markPrims(o, x + 9, cy, 'to', .8); o.push({ t: 'text', x: x + 24, y: cy, s: A.legend.to, size: SEC, fill: 'sub', role: 'legend' }); }
    view(o, A.overview, T, false); let y = T + OH;
    if (A.local) { const f = A.overview.items.find(i => i.region === A.overview.focus), r = FRAME, fy = T + f.at[1];
      o.push({ t: 'rect', x: f.at[0] - r, y: fy - r, w: 2 * r, h: 2 * r, stroke: 'sub', sw: 1 });
      for (const dx of [-r, r]) o.push({ t: 'line', x1: f.at[0] + dx, y1: fy + r, x2: f.at[0] + dx, y2: y, stroke: 'rule', sw: 1 });
      o.push({ t: 'line', x1: f.at[0] - r, y1: y, x2: 0, y2: y + GAP, stroke: 'sub', sw: 1 }); o.push({ t: 'line', x1: f.at[0] + r, y1: y, x2: W, y2: y + GAP, stroke: 'sub', sw: 1 });
      view(o, A.local, y + GAP, true); y += GAP + A.local.size[1]; }
    if (A.readout) o.push({ t: 'text', x: 6, y: y + ROW / 2 + 2, s: A.readout, size: FONT, fill: 'main', role: 'readout' });
    return o;
  }
  root.adaptDestinationOverview = adapt; root.destinationOverviewList = list;
  if (typeof module !== 'undefined') module.exports = { adapt, list, km, tw, FONT, SEC };
})(typeof window !== 'undefined' ? window : globalThis);

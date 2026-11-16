// ART-UI-19 navigation map staging-p0 (Claude, MAIN573): PURE view adapter. adapt(nav, input) -> view model in 1920 x 1080 SU; intent(vm, event) -> what a click
// asks for. No gameplay rule lives here: admission, reasons, quantum / jump seconds, task stages and targets are INPUTS (engineering fields, see field-mapping.json);
// a missing input hides its row instead of being guessed. Marker states: current dock (filled square), committed destination (hollow diamond), unconfirmed
// preview (ring with four ticks), task location (pennant). Shapes differ, so the states read without colour.
'use strict';
const SU = { panel: { x: 180, y: 90, w: 1560, h: 900 }, pad: 28, map: { x: 208, y: 222, w: 1000, h: 740 }, col: { x: 1236, y: 170, w: 476 }, inset: { w: 330, h: 240, gap: 20 },
  mark: 22, name: 21, small: 21, title: 30, row: 56 };
const KIND_ROW = (kind, s) => kind + (s === null || s === undefined || !isFinite(s) ? '' : ' · 量子 ' + Math.ceil(s) + ' 秒');
const textW = (s, size) => { let w = 0; for (const ch of String(s)) w += /[　-鿿＀-￯]/.test(ch) ? size : ch === ' ' ? size * 0.3 : size * 0.56; return w; };
const has = v => v !== null && v !== undefined;
function projector(pts, box, margin) {
  const xs = pts.map(p => p[0]), zs = pts.map(p => p[2]); const x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs);
  const sx = (box.w - 2 * margin) / Math.max(x1 - x0, 1), sz = (box.h - 2 * margin) / Math.max(z1 - z0, 1); const s = Math.min(sx, sz);
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2; return { s, at: p => [box.x + box.w / 2 + (p[0] - cx) * s, box.y + box.h / 2 - (p[2] - cz) * s] };
}
function niceBar(s, maxPx) { const m = maxPx / s; const p = Math.pow(10, Math.floor(Math.log10(m))); const v = [5, 2, 1].map(k => k * p).find(v => v <= m) || p; const km = v / 1000;
  return { metres: v, px: v * s, label: km >= 100000 ? (km / 10000) + '万 km' : km + ' km' }; }
function stateOf(id, inp, taskTargets) { return { current: id === inp.dockedId, committed: id === inp.committedDestinationId, preview: has(inp.previewDestinationId) && id === inp.previewDestinationId && id !== inp.committedDestinationId, task: taskTargets.has(id) }; }
function extents(m) {                                                                                   // every box a state shape covers (ring ticks, pennant), used as label obstacles
  const [x, y] = m.at, st = m.st, R = st.preview ? 22 : st.committed ? 15 : 13; const out = [{ x: x - R, y: y - R, w: 2 * R, h: 2 * R }];
  if (st.task) out.push({ x: x + 9, y: y - 32, w: 21, h: 28 }); return out;
}
function placeLabel(m, size, obstacles, view) {
  const w = textW(m.name, size), h = size * 1.25, r = (m.st.preview ? 22 : m.st.committed ? 15 : 13) + 6;
  const cands = [[m.at[0] + r, m.at[1] - h / 2], [m.at[0] - r - w, m.at[1] - h / 2], [m.at[0] - w / 2, m.at[1] - r - h], [m.at[0] - w / 2, m.at[1] + r], [m.at[0] + r, m.at[1] - h - 4], [m.at[0] + r, m.at[1] + 4]];
  const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  for (const [x, y] of cands) { const b = { x, y, w, h }; if (b.x < view.x + 4 || b.y < view.y + 4 || b.x + b.w > view.x + view.w - 4 || b.y + b.h > view.y + view.h - 4) continue; if (!obstacles.some(o => hit(b, o))) return b; }
  return { x: m.at[0] + r, y: m.at[1] - h / 2, w, h, forced: true };
}
function adapt(nav, inp) {
  const sys = nav.systems.find(s => s.id === (inp.system || 'home')) || nav.systems[0]; const N = Object.fromEntries(nav.nodes.map(n => [n.id, n]));
  const known = id => has(id) && !!N[id]; const inFlight = !known(inp.dockedId);
  const tasks = (inp.taskLinks || []).filter(t => t && t.id && t.name && ['remote', 'local', 'accepted', 'loaded', 'settled'].includes(t.stage));
  const taskTargets = new Set(tasks.filter(t => (t.stage === 'remote' || t.stage === 'loaded') && known(t.targetId)).map(t => t.targetId));
  const vm = { system: sys.id, tabs: nav.systems.map(s => ({ id: s.id, label: s.tab, on: s.id === sys.id })), markers: [], clusters: [], insets: [], bars: [], lines: [], card: null, tasks: [], texts: [], hits: [] };
  // ---------------- map: overview of cluster centroids, one inset per multi-port cluster
  const cl = sys.clusters.map(ids => ({ ids, c: [0, 1, 2].map(k => ids.reduce((a, i) => a + N[i].pos[k], 0) / ids.length) }));
  const V = SU.map, I = SU.inset, ov = projector(cl.map(c => c.c), V, 110); const slots = [{ x: V.x + I.gap, y: V.y + I.gap }, { x: V.x + V.w - I.gap - I.w, y: V.y + V.h - I.gap - I.h }];
  const multi = cl.filter(c => c.ids.length > 1).sort((a, b) => ov.at(a.c)[1] - ov.at(b.c)[1]);                       // the upper cluster takes the lower-right slot (keeps leaders apart)
  const insetFor = new Map(); multi.forEach((c, k) => insetFor.set(c, slots[(k + 1) % 2]));
  const obstacles = [];
  for (const c of cl) {
    const at = ov.at(c.c);
    if (c.ids.length === 1) vm.markers.push({ id: c.ids[0], name: N[c.ids[0]].name, at, view: 'overview', st: stateOf(c.ids[0], inp, taskTargets) });
    else { const box = Object.assign({ w: I.w, h: I.h }, insetFor.get(c)); vm.clusters.push({ at, r: 10, box, ids: c.ids, heading: c.ids.includes('outer_hub') ? '外缘矿带' : null });
      const inner = { x: box.x + 16, y: box.y + (c.ids.includes('outer_hub') ? 44 : 16), w: box.w - 32, h: box.h - (c.ids.includes('outer_hub') ? 60 : 32) }; const pj = projector(c.ids.map(i => N[i].pos), inner, 54);
      vm.insets.push({ box, heading: c.ids.includes('outer_hub') ? '外缘矿带' : null, scale: pj.s });
      for (const i of c.ids) vm.markers.push({ id: i, name: N[i].name, at: pj.at(N[i].pos), view: 'inset', st: stateOf(i, inp, taskTargets) });
      const b = niceBar(pj.s, 110), bx = box.x + box.w - 16 - b.px; vm.bars.push(Object.assign({ x: bx, y: box.y + box.h - 14, lx: Math.max(box.x + 14, bx + b.px - textW(b.label, SU.small)) /* label right-aligned to the bar end, inside the inset */ }, b)); obstacles.push({ x: Math.min(bx, vm.bars[vm.bars.length - 1].lx) - 4, y: box.y + box.h - 52, w: box.x + box.w - Math.min(bx, vm.bars[vm.bars.length - 1].lx), h: 44 }); }
  }
  if (cl.length > 1) { const b = niceBar(ov.s, 180); vm.bars.push(Object.assign({ x: V.x + 20, y: V.y + V.h - 16 }, b)); obstacles.push({ x: V.x + 16, y: V.y + V.h - 54, w: Math.max(b.px, textW(b.label, SU.small)) + 8, h: 46 }); }
  for (const box of vm.insets.map(i => i.box)) obstacles.push(box);
  for (const c of vm.clusters) obstacles.push({ x: c.at[0] - 14, y: c.at[1] - 14, w: 28, h: 28 });
  for (const m of vm.markers) for (const e of extents(m)) obstacles.push(e);
  // legend (shapes + installed words), top-right of the map: the states read without colour
  vm.legend = { x: V.x + V.w - 20, y: V.y + 16, items: [{ st: { current: true }, label: '当前停靠' }, { st: { committed: true }, label: '目的地' }, { st: { task: true, bare: true }, label: '委托' }] };
  { let lx = vm.legend.x; for (const it of vm.legend.items.slice().reverse()) { const w = textW(it.label, SU.small); lx -= w + 56; it.x = lx; } vm.legend.box = { x: vm.legend.items[0].x - 6, y: V.y + 10, w: V.x + V.w - 14 - vm.legend.items[0].x, h: 40 }; obstacles.push(vm.legend.box); }
  for (const ins of vm.insets) if (ins.heading) obstacles.push({ x: ins.box.x + 12, y: ins.box.y + 8, w: textW(ins.heading, SU.small) + 4, h: 30 });
  for (const m of vm.markers) { const view = m.view === 'inset' ? vm.insets.find(i => m.at[0] >= i.box.x && m.at[0] <= i.box.x + i.box.w && m.at[1] >= i.box.y && m.at[1] <= i.box.y + i.box.h).box : V;
    const own = obstacles.filter(o => !(o.x === view.x && o.y === view.y && o.w === view.w)); m.label = placeLabel(m, SU.name, own, view); obstacles.push(m.label);
    m.emphasis = m.st.current || m.st.committed || m.st.preview || m.st.task; vm.hits.push({ id: 'map:' + m.id, x: m.at[0] - 20, y: m.at[1] - 20, w: 40, h: 40, enabled: true }); }
  // route ends: current -> committed destination, in the view that holds both, else between overview anchors
  const anchor = id => { const m = vm.markers.find(k => k.id === id); if (!m) return null; if (m.view === 'overview') return { v: 'overview', at: m.at }; const c = vm.clusters.find(c => c.ids.includes(id)); return { v: 'cluster', at: c.at, inset: m.at, cl: c }; };
  if (!inFlight && known(inp.committedDestinationId) && inp.committedDestinationId !== inp.dockedId) { const a = anchor(inp.dockedId), b = anchor(inp.committedDestinationId);
    if (a && b) { if (a.v === 'cluster' && b.v === 'cluster' && a.cl === b.cl) vm.lines.push({ from: a.inset, to: b.inset, kind: 'set' }); else vm.lines.push({ from: a.at, to: b.at, kind: 'set' }); } }
  // ---------------- card: the previewed (or committed) target
  const target = known(inp.previewDestinationId) ? inp.previewDestinationId : known(inp.committedDestinationId) ? inp.committedDestinationId : null; const pv = inp.preview || {};
  if (target) { const n = N[target], pending = target !== inp.committedDestinationId; const card = { id: target, title: n.name, sub: null, reason: null, action: null };
    if (target === inp.dockedId) card.sub = '当前停靠';
    else if (pv.interstellar) { if (pv.visible === false) card.reason = pv.reason || null; else card.sub = has(pv.durationSeconds) && isFinite(pv.durationSeconds) ? '跨星系跃迁 · 约 ' + Math.ceil(pv.durationSeconds) + '秒' : null; }
    else card.sub = has(pv.valid) && pv.valid === false ? null : KIND_ROW(has(pv.destinationType) ? pv.destinationType : n.kind, pv.quantumSeconds);
    const localTask = tasks.find(t => t.id === inp.selectedTaskId && (t.stage === 'local' || t.stage === 'accepted'));
    if (localTask) { card.title = localTask.name; card.sub = null; card.action = { id: 'task:open:' + localTask.id, caption: '看委托   F2', enabled: true }; }
    else if (inFlight) card.reason = has(inp.confirmReason) && inp.confirmReason !== '' ? inp.confirmReason : '航行中只能查看；停靠后再选择。';
    else if (target === inp.dockedId) {}
    else if (pending) { const why = has(inp.feedback) && inp.feedback !== '' ? inp.feedback : (pv.valid === false ? pv.reason : (inp.canConfirm === false ? inp.confirmReason : null));
      card.reason = card.reason || why || null; card.action = { id: 'confirm:' + target, caption: '设为目的地', enabled: inp.canConfirm === true && pv.valid !== false }; }
    else { card.reason = inp.canDepart === false ? (inp.departureReason || null) : null; card.action = { id: 'travel', caption: '启航 · C', enabled: inp.canDepart === true }; }
    if (card.reason && card.sub && card.reason === card.sub) card.sub = null; vm.card = card; }
  // ---------------- tasks: one row each; the value names where the map points
  for (const t of tasks) { if (t.stage === 'settled') continue; const port = known(t.targetId) ? N[t.targetId].name : null;
    const value = t.stage === 'remote' && port ? '需在' + port + '接单' : t.stage === 'local' ? '本港委托' : t.stage === 'loaded' && port ? '交付地 ' + port : null;
    vm.tasks.push({ id: t.id, name: t.name, value, on: t.id === inp.selectedTaskId, intent: t.stage === 'local' || t.stage === 'accepted' ? { type: 'openOrder', id: t.id } : port ? { type: 'preview', id: t.targetId, task: t.id } : null }); }
  return vm;
}
// a click -> what it asks for; preview / cancel / task locate never produce a gameplay command
function intent(vm, ev) {
  if (ev.type === 'map') return { type: 'preview', id: ev.id };
  if (ev.type === 'tab') return { type: 'system', id: ev.id };
  if (ev.type === 'task') { const t = vm.tasks.find(k => k.id === ev.id); return t && t.intent ? Object.assign({}, t.intent) : { type: 'none' }; }
  if (ev.type === 'cancel') return { type: 'cancelPreview' };
  if (ev.type === 'action') { const a = vm.card && vm.card.action; if (!a || !a.enabled) return { type: 'none' };
    if (a.id.startsWith('confirm:')) return { type: 'command', command: 'port:' + a.id.slice(8) }; if (a.id === 'travel') return { type: 'command', command: 'travel' };
    if (a.id.startsWith('task:open:')) return { type: 'openOrder', id: a.id.slice(10) }; }
  return { type: 'none' };
}
if (typeof module !== 'undefined') module.exports = { adapt, intent, SU, textW, extents };
if (typeof window !== 'undefined') window.NM = { adapt, intent, SU, textW, extents };

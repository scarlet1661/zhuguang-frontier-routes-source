// ART-UI-14 work-interstellar-p0 (Claude, MAIN495 item 4): read-only adapter for the cross-system states on the accepted F1 instrument and the
// 船务 > 航行 panel. One pure function; it formats only what the game already returns and computes no price, time, distance or rule.
// Inputs (all read-only, names as in the installed source):
//   snapshot  WFUI225::FSnapshot  Docked, ModeId, Mode, Eta, Progress, Destination, DestinationType, DynamicVisible, Auto, Segment, Speed, Distance
//   ui        installed HUD state  dock (port id), showBrake / canStop (the HUD's X guard), message (game Message line), travelCaption, defaultDestination
//   routes    [{port, name, preview}]  preview = WFRoutePreview::ForSession(...) as returned: valid, visible, interstellar, reason, durationSeconds
//             (+ optional summary / detail strings when engineering passes WFRoutePreview::Summary / Detail directly)
// Output: {surface, instrument, panel, actions, hints, gaps}. Missing fields are hidden ('—' or absent), never invented.
'use strict';
const INTERSTELLAR = ['interstellar_align', 'interstellar_crossing', 'interstellar_exit'];
const num = v => typeof v === 'number' && isFinite(v);
function summaryOf(p) {                                 // WFRoutePreview::Summary literals; the duration is the plan value the game returns
  if (!p || p.valid !== true) return p && p.reason ? p.reason : '';
  if (typeof p.summary === 'string') return p.summary;
  if (p.interstellar === true && num(p.durationSeconds)) return '跨星系跃迁 · 约 ' + Math.ceil(p.durationSeconds) + '秒';
  return '';
}
function detailOf(p) {                                  // WFRoutePreview::Detail literals
  if (!p || p.valid !== true) return p && p.reason ? p.reason : '';
  if (typeof p.detail === 'string') return p.detail;
  if (p.interstellar === true && num(p.durationSeconds)) return '准备、跃迁及退出约 ' + Math.ceil(p.durationSeconds) + '秒，离港与停靠另计。';
  return '';
}
function adaptInterstellar(input) {
  const s = (input && input.snapshot) || {}; const ui = (input && input.ui) || {}; const routes = (input && input.routes) || []; const gaps = [];
  const docked = ui.docked === true || (ui.docked === undefined && s.Docked === true);
  const inter = INTERSTELLAR.includes(s.ModeId); const paused = s.ModeId === 'paused';
  const live = s.DynamicVisible === true && !docked;
  const eta = live && num(s.Eta) && s.Eta >= 0 ? s.Eta : -1;
  // instrument (SWayfarerInstrument225 screen 0): mode chip, time / speed column, distance column, progress
  const instrument = {
    destination: s.Destination || '', destinationType: s.DestinationType || '',
    mode: s.Mode || '', hold: s.Mode === '暂停' || s.Mode === '终端暂缓',
    timeLabel: eta >= 0 ? '剩余' : '航速',                                   // proposal P1: the installed label reads 航速 above a time value
    readout: docked || !live ? '—' : eta >= 0 ? '约 ' + eta.toFixed(0) + ' 秒' : (inter ? '—' : (num(s.Speed) ? s.Speed.toFixed(0) + ' m/s' : '—')),
    distance: inter || !live ? '—' : (typeof s.Distance === 'string' && s.Distance ? s.Distance : '—'),   // proposal P2: no guide distance exists in a cross-system transfer
    progress: eta >= 0 && num(s.Progress) ? Math.max(0, Math.min(1, s.Progress)) : -1,
    resumeCaption: !docked && s.Auto === false && ui.travelCaption ? 'C  ' + ui.travelCaption : ''
  };
  if (inter && !num(s.Eta)) gaps.push('snapshot.Eta missing in a live interstellar phase: time hidden');
  // panel (船务 > 航行): docked = destination rows from the game's previews; rows the game marks invisible are not drawn
  const rows = docked ? routes.filter(r => r && r.preview && r.preview.visible !== false && r.port !== ui.dock).map(r => ({
    port: r.port, name: r.name || r.port, interstellar: r.preview.interstellar === true, enabled: r.preview.valid === true,
    summary: summaryOf(r.preview), detail: detailOf(r.preview), selected: r.port === ui.defaultDestination })) : [];
  if (docked && ui.defaultDestination && !rows.some(r => r.selected)) gaps.push('default destination ' + ui.defaultDestination + ' has no visible preview row');
  const sel = rows.find(r => r.selected) || null;
  // actions: docked C 启航 only for a valid selected row; in flight X only as the HUD guard says (crossing: not offered), C only when the game asks
  const actions = {
    c: docked ? (sel ? { caption: '启航', enabled: sel.enabled } : null) : (ui.message === '按 C 继续跃迁。' || (paused && ui.resumeRequired === true) ? { caption: '继续', enabled: true } : null),
    x: !docked && ui.showBrake === true ? { caption: '制动', enabled: ui.canStop === true } : null,
    e: !docked ? { caption: '离座', enabled: ui.canLeave !== false } : null
  };
  if (!docked && inter && ui.showBrake === undefined) gaps.push('HUD X guard (showBrake / canStop) not supplied: X hidden');
  const hints = [];
  if (typeof ui.message === 'string' && ui.message) hints.push(ui.message);                       // the game's own line, never a synthesised one
  return { surface: docked ? 'docked' : 'flight', interstellar: inter, paused, instrument, panel: { rows, selected: sel ? sel.port : null }, actions, hints, gaps };
}
if (typeof module !== 'undefined') module.exports = { adaptInterstellar, summaryOf, detailOf };
if (typeof window !== 'undefined') window.adaptInterstellar = adaptInterstellar;

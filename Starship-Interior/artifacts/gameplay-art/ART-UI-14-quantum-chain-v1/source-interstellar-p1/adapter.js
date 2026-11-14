// ART-UI-14 work-interstellar-p1 (Claude, MAIN497 backup): the p0 read-only adapter, changed only where engineering added explicit fields.
// Cross-system state now comes from FSnapshot booleans (WayfarerInterface225.h): Interstellar, CanCancelInterstellar, InterstellarResumeRequired.
// No Message parsing and no inference from the Chinese mode word. Ordinary same-system quantum keeps the p0 logic (HUD X guard, caption 制动).
//   X  cross-system: shown only when CanCancelInterstellar === true, caption 取消跃迁 (= WayfarerClientHUD BrakeCaption); otherwise hidden
//   C  cross-system: 继续 only when InterstellarResumeRequired === true
//   time = Eta as given (read-only); cross-system distance '—'; a missing field hides what depends on it and is listed in gaps
'use strict';
const num = v => typeof v === 'number' && isFinite(v);
function summaryOf(p) {
  if (!p || p.valid !== true) return p && p.reason ? p.reason : '';
  if (typeof p.summary === 'string') return p.summary;
  if (p.interstellar === true && num(p.durationSeconds)) return '跨星系跃迁 · 约 ' + Math.ceil(p.durationSeconds) + '秒';
  return '';
}
function detailOf(p) {
  if (!p || p.valid !== true) return p && p.reason ? p.reason : '';
  if (typeof p.detail === 'string') return p.detail;
  if (p.interstellar === true && num(p.durationSeconds)) return '准备、跃迁及退出约 ' + Math.ceil(p.durationSeconds) + '秒，离港与停靠另计。';
  return '';
}
function adaptInterstellar(input) {
  const s = (input && input.snapshot) || {}; const ui = (input && input.ui) || {}; const routes = (input && input.routes) || []; const gaps = [];
  const docked = ui.docked === true || (ui.docked === undefined && s.Docked === true);
  const known = typeof s.Interstellar === 'boolean'; const inter = s.Interstellar === true;
  if (!known && !docked) gaps.push('FSnapshot.Interstellar missing: cross-system actions hidden, nothing inferred');
  const live = s.DynamicVisible === true && !docked;
  const eta = live && num(s.Eta) && s.Eta >= 0 ? s.Eta : -1;
  const instrument = {
    destination: s.Destination || '', destinationType: s.DestinationType || '',
    mode: s.Mode || '', hold: s.Mode === '暂停' || s.Mode === '终端暂缓',
    timeLabel: eta >= 0 ? '剩余' : '航速',
    readout: docked || !live ? '—' : eta >= 0 ? '约 ' + eta.toFixed(0) + ' 秒' : ((inter || !known) ? '—' : (num(s.Speed) ? s.Speed.toFixed(0) + ' m/s' : '—')),
    distance: (inter || !known) ? '—' : (!live ? '—' : (typeof s.Distance === 'string' && s.Distance ? s.Distance : '—')),
    progress: eta >= 0 && num(s.Progress) ? Math.max(0, Math.min(1, s.Progress)) : -1,
    resumeCaption: !docked && s.Auto === false && ui.travelCaption ? 'C  ' + ui.travelCaption : ''
  };
  if (inter && live && !num(s.Eta)) gaps.push('FSnapshot.Eta missing in a live cross-system phase: time hidden');
  const rows = docked ? routes.filter(r => r && r.preview && r.preview.visible !== false && r.port !== ui.dock).map(r => ({
    port: r.port, name: r.name || r.port, interstellar: r.preview.interstellar === true, enabled: r.preview.valid === true,
    summary: summaryOf(r.preview), detail: detailOf(r.preview), selected: r.port === ui.defaultDestination })) : [];
  if (docked && ui.defaultDestination && !rows.some(r => r.selected)) gaps.push('default destination ' + ui.defaultDestination + ' has no visible preview row');
  const sel = rows.find(r => r.selected) || null; let x = null, c = null;
  if (docked) c = sel ? { caption: '启航', enabled: sel.enabled } : null;
  else if (inter) {
    if (typeof s.CanCancelInterstellar !== 'boolean') gaps.push('FSnapshot.CanCancelInterstellar missing: X hidden');
    if (typeof s.InterstellarResumeRequired !== 'boolean') gaps.push('FSnapshot.InterstellarResumeRequired missing: C hidden');
    x = s.CanCancelInterstellar === true ? { caption: '取消跃迁', enabled: true } : null;
    c = s.InterstellarResumeRequired === true ? { caption: '继续', enabled: true } : null;
  } else if (known) x = ui.showBrake === true ? { caption: '制动', enabled: ui.canStop === true } : null;
  const actions = { c, x, e: !docked ? { caption: '离座', enabled: ui.canLeave !== false } : null };
  const hints = !inter && typeof ui.message === 'string' && ui.message ? [ui.message] : [];
  return { surface: docked ? 'docked' : 'flight', interstellar: inter, interstellarKnown: known, instrument, panel: { rows, selected: sel ? sel.port : null }, actions, hints, gaps };
}
if (typeof module !== 'undefined') module.exports = { adaptInterstellar, summaryOf, detailOf };
if (typeof window !== 'undefined') window.adaptInterstellar = adaptInterstellar;

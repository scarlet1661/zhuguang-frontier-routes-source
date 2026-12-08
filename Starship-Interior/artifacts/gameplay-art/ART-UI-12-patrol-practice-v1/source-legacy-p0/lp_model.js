// ART-UI-12 legacy panes (Claude): field model of the three old drills for the candidate sample. Every enable rule is the installed runtime
// guard (WayfarerGameRuntime.cpp Execute), never a new one; the HUD only hides or disables. Fields per drill:
//   common  result (WFPursuit::EResult name), paused, auto
//   light   sep (km as displayed), rate (opening rate m/s; >= 0 reads 拉开)
//   shield  charge 0..1, broadside, fired, plate (EPlate name | null), integrity, through
//   limp    port, starboard, balanced, firstShot, fired, speed (m/s)
// null = not recorded in the same-version original and not derivable: the page leaves it blank.
const LP = (() => {
  const live = f => f.result === 'Pursuing' && !f.paused;
  const GUARD = {
    'practice:pause': () => true,                                                       // Execute:131, no result guard
    'practice:turnaft': f => f.drill === 'shield' && live(f),                           // Execute:132-138 (Protection.Equipped && !Paused && Pursuing)
    'practice:turnside': f => f.drill === 'shield' && live(f),
    'practice:balance': f => f.drill === 'limp' && live(f),                             // Execute:147-152 (TwinDrive && !Paused && Pursuing)
    'practice:fullthrust': f => f.drill === 'limp' && live(f),
  };
  for (const p of ['light', 'full', 'defend', 'incoming', 'shield', 'limp', 'damaged', 'patrol', 'reserve', 'escort', 'patch', 'back']) GUARD['practice:' + p] = () => true;
  function exec(cmd, f) {                                                               // mirrors AWayfarerGameRuntime::Execute for a running practice
    if (!(cmd in GUARD) || !GUARD[cmd](f)) return {ok: false};
    if (cmd === 'practice:pause') { f.paused = !f.paused; return {ok: true}; }
    if (cmd === 'practice:turnaft' || cmd === 'practice:turnside') { f.auto = true; f.broadside = cmd === 'practice:turnside'; return {ok: true}; }
    if (cmd === 'practice:balance' || cmd === 'practice:fullthrust') { f.balanced = cmd === 'practice:balance'; return {ok: true}; }
    if (cmd === 'practice:back') return {ok: true, leave: 'back'};                      // EndPursuitPractice
    const p = cmd.slice(9);
    return ['light', 'shield', 'limp'].includes(p) ? {ok: true, restart: p} : {ok: true, leave: p};   // StartPursuitPractice(p): a fresh FPractice
  }
  const key = (k, f) => {                                                               // PlayerController routes while the viewport has focus
    if (k === 'Escape') return exec('practice:pause', f);                               // ToggleMenu -> TogglePause (GameRuntime.cpp:122)
    if (k === 'C') { f.auto = true; return {ok: true}; }                                // travel (Execute:160), no pause / result guard
    if (k === 'X') { f.auto = false; return {ok: true}; }                               // stop (Execute:161)
    return {ok: false};                                                                 // Enter / Space: no drill button is focusable
  };
  const blur = f => { f.paused = true; };                                               // LoseFocus (GameRuntime.cpp:121), also after a result
  const drive = (name, cap, f) => {                                                     // WFDriveReadout::Side (WayfarerDriveReadout326.h:6-11)
    const out = f.balanced ? Math.min(f.port, f.starboard) : cap;
    return name + ' ' + Math.round(100 * out) + '%' + (out < cap ? '（配平）' : '');
  };
  return {GUARD, exec, key, blur, live, drive};
})();

// ART-UI-12 remaining variants (Claude): field model of the seven old-pane drills for the candidate sample. Every enable rule is the
// installed runtime guard (WayfarerGameRuntime.cpp Execute / FPractice::Evade), never a new one; the HUD only hides or disables.
// Fields by kind (null = no source at that moment: the page leaves it blank):
//   list      result, paused, auto, sep (km as displayed), rate (opening m/s), zone (km to the zone edge, patrol only)
//   shield    + charge, broadside, fired, plate, integrity, through                       (reserve)
//   limp      + port, starboard, balanced, firstShot, fired, speed                        (escort)
//   defend    list fields + authorized, ammo, arc, onAim
//   incoming  list fields + fired, held (s the enemy gun has held aim), strafe (s of side thrust left)
const VP = (() => {
  const KIND = {full: 'list', damaged: 'list', patrol: 'list', reserve: 'shield', escort: 'limp', defend: 'defend', incoming: 'incoming'};
  const live = f => f.result === 'Pursuing' && !f.paused;
  const protection = f => ['shield', 'limp'].includes(KIND[f.drill]);           // reserve / escort: Protection.Equipped (WayfarerPursuit.cpp:336, 340)
  const incomingOn = f => KIND[f.drill] !== 'list' && KIND[f.drill] !== 'defend';  // Incoming.Enabled (WayfarerPursuit.cpp:344)
  const GUARD = {
    'practice:pause': () => true,                                                  // Execute:131, no result guard
    'practice:turnaft': f => protection(f) && live(f),                             // Execute:134
    'practice:turnside': f => protection(f) && live(f),
    'practice:balance': f => KIND[f.drill] === 'limp' && live(f),                  // Execute:149
    'practice:fullthrust': f => KIND[f.drill] === 'limp' && live(f),
    'practice:permit': f => f.drill === 'defend' && live(f),                       // Execute:155
    'practice:evade': f => incomingOn(f) && live(f) && !(f.strafe > 0),            // Execute:153 -> FPractice::Evade (WayfarerPursuit.cpp:390)
  };
  for (const p of ['light', 'full', 'defend', 'incoming', 'shield', 'limp', 'damaged', 'patrol', 'reserve', 'escort', 'patch', 'back']) GUARD['practice:' + p] = () => true;
  const SCOPE = Object.keys(KIND);
  function exec(cmd, f) {
    if (!(cmd in GUARD) || !GUARD[cmd](f)) return {ok: false};                     // the runtime returns without effect
    if (cmd === 'practice:pause') { f.paused = !f.paused; return {ok: true}; }
    if (cmd === 'practice:turnaft' || cmd === 'practice:turnside') { f.auto = true; f.broadside = cmd === 'practice:turnside'; return {ok: true}; }
    if (cmd === 'practice:balance' || cmd === 'practice:fullthrust') { f.balanced = cmd === 'practice:balance'; return {ok: true}; }
    if (cmd === 'practice:permit') { f.authorized = !f.authorized; return {ok: true}; }
    if (cmd === 'practice:evade') { f.strafe = 5; return {ok: true}; }             // StrafeRemaining=5 (WayfarerPursuit.cpp:391)
    if (cmd === 'practice:back') return {ok: true, leave: 'back'};
    const p = cmd.slice(9);
    return SCOPE.includes(p) ? {ok: true, restart: p} : {ok: true, leave: p};      // StartPursuitPractice(p)
  }
  const key = (k, f) => {
    if (k === 'Escape') return exec('practice:pause', f);                          // HUD OnPreviewKeyDown / ToggleMenu -> TogglePause
    if (k === 'C') { f.auto = true; return {ok: true}; }                           // travel, no pause / result guard
    if (k === 'X') { f.auto = false; return {ok: true}; }                          // stop
    return {ok: false};                                                            // Enter / Space: no drill button is focusable
  };
  const blur = f => { f.paused = true; };                                          // LoseFocus
  const drive = (name, cap, f) => { const out = f.balanced ? Math.min(f.port, f.starboard) : cap;   // HUD393 PracticeDrive393
    return name + ' ' + Math.round(100 * out) + '%' + (f.balanced && out < cap ? '（配平）' : ''); };
  return {KIND, GUARD, exec, key, blur, live, drive};
})();

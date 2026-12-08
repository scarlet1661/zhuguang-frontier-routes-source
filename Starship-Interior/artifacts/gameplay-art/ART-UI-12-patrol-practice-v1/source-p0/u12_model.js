// ART-UI-12 (Claude): field model of the drive-pod repair drill for the clickable sample. Mirrors FPractice for the contract's
// runtimeReadOnly fields plus the two inputs the runtime guards read (CrewPresent; Incoming not used). Guards are the runtime ones
// (WayfarerGameRuntime.cpp:129-159, WayfarerPursuit.cpp:350-368); the HUD may hide or disable a control but never relax them.
// Time-driven steps follow the Review383 scripted run (hit 6.28 s, crew at console 31.04 s, isolate 2 s, bypass 4 s, entry 47.72 s).
const U12 = (() => {
  const INIT = () => ({elapsed: 0.0, paused: false, result: 'Pursuing', firstShot: 'Pursuing', port: 1, starboard: 1, balanced: false, speed: 80,
                       stage: 'Standby', crewBlocked: false, operator: false, kits: 2, locker: false, console: false, crewPresent: false, damaged: 1});
  const base = f => !f.paused && f.result === 'Pursuing';
  const hit = f => f.firstShot === 'HullHit' && f.port < 1 && f.stage !== 'Limited';               // WayfarerPursuit.cpp:352
  const GUARD = {
    'practice:balance': f => base(f), 'practice:fullthrust': f => base(f),                          // WayfarerGameRuntime.cpp:147-151
    'patch:dispatch': f => base(f) && hit(f) && f.stage === 'Standby',                             // WayfarerPursuit.cpp:353
    'patch:take': f => base(f) && hit(f) && !f.operator,                                            // :356
    'patch:authorize': f => base(f) && hit(f) && f.kits > 0 && f.stage === 'Permission' && (f.operator || f.crewPresent),   // :361
    'patch:bypass': f => base(f) && hit(f) && f.stage === 'Isolated' && f.operator,                 // :365
    'patch:locker': () => true, 'patch:view': () => true,                                           // WayfarerGameRuntime.cpp:142-143
    'practice:pause': () => true, 'practice:patch': () => true, 'practice:light': () => true, 'practice:back': () => true,
  };
  const EFFECT = {
    'practice:balance': f => { f.balanced = true; }, 'practice:fullthrust': f => { f.balanced = false; },
    'patch:dispatch': f => { f.stage = 'EnRoute'; },
    'patch:take': f => { f.operator = true; f.console = true; f.locker = false; if (f.stage === 'Standby' || f.stage === 'EnRoute') f.stage = 'Permission'; },
    'patch:authorize': f => { f.kits -= 1; f.damaged = f.port; f.stage = 'Isolating'; },
    'patch:bypass': f => { f.stage = 'Bypassing'; },
    'patch:locker': f => { f.locker = !f.locker; }, 'patch:view': f => { f.console = !f.console; f.locker = false; },
    'practice:pause': f => { f.paused = !f.paused; },
  };
  function exec(cmd, f) {                                       // returns {ok, leave}; practice:patch/light/back are handled by the page
    if (!(cmd in GUARD)) throw new Error('unknown command ' + cmd);
    if (!GUARD[cmd](f)) return {ok: false};
    if (cmd === 'practice:patch') return {ok: true, restart: true};
    if (cmd === 'practice:light' || cmd === 'practice:back') return {ok: true, leave: cmd};
    EFFECT[cmd](f); return {ok: true};
  }
  // available drive per side as the installed drive line prints it (WayfarerDriveReadout326.h): Available()=min(Port,Starboard) when balanced
  function drive(f) {
    const avail = f.balanced ? Math.min(f.port, f.starboard) : null;
    const side = cap => ({pct: Math.round(100 * (f.balanced ? avail : cap)), held: f.balanced && avail < cap - 1e-9, damaged: cap < 1 - 1e-9});
    return {left: side(f.port), right: side(f.starboard), speed: Math.round(f.speed)};
  }
  // scripted time steps (one click of the review chrome's 下一时刻); never runs while paused or after a result
  function next(f, opts) {
    if (f.paused || f.result !== 'Pursuing') return false;
    if (f.firstShot === 'Pursuing') { Object.assign(f, {firstShot: 'HullHit', port: 0.38839, elapsed: 6.28, speed: 92.56}); return true; }
    if (f.stage === 'Standby') { f.elapsed = Math.max(f.elapsed, 17.6); f.speed = f.balanced ? 95.54 : 93.0; return 'waits'; }
    if (f.stage === 'EnRoute') { if (opts && opts.blocked) { f.crewBlocked = true; return true; } f.crewBlocked = false; f.crewPresent = true; f.stage = 'Permission'; f.elapsed = 31.04; return true; }
    if (f.stage === 'Permission') return 'waits';
    if (f.stage === 'Isolating') { f.port = 0; f.stage = f.operator ? 'Isolated' : 'Bypassing'; f.elapsed += 2.0; return true; }
    if (f.stage === 'Isolated') return 'waits';
    if (f.stage === 'Bypassing') { f.port = f.damaged + (1 - f.damaged) * 0.5; f.stage = 'Limited'; f.elapsed += 4.0; return true; }
    if (f.stage === 'Limited') {
      if (f.elapsed < 46.7) { f.elapsed = 46.7; f.speed = 107.77; return true; }
      f.result = opts && opts.miss ? 'MissedGate' : 'Patrol'; f.elapsed = opts && opts.miss ? 48.48 : 47.72; return true;
    }
    return false;
  }
  return {INIT, GUARD, exec, drive, next};
})();
if (typeof module !== 'undefined') module.exports = U12;

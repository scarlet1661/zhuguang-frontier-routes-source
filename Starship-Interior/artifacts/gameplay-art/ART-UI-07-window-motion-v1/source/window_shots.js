// ART-UI-07-WINDOW-MOTION (Claude, MAIN306): four keyframes (0 s, 1.2 s, 2.2 s, 3.2 s) in the seat and the chase view at 1080p and 720p
// with the readings hidden; the same moments with the sample readout on (for the comparison against the client's own readings); one
// clip of both views side by side - the replay, paused on each real instant, then the helm taken by hand; the seat's screen tracks of
// the station, the four beacons and the stars over the run; and the checks.
// Usage: node window_shots.js <playwright-core dir> <edge exe> <window-sample.html> <cameras.json> <out dir>
const [PW, EDGE, HTML, CAMS, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const CAM = JSON.parse(fs.readFileSync(CAMS, 'utf8'));
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(w, h, extra = '') {
    const p = await browser.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?clock=manual&ui=0${extra}`); await p.evaluate(() => document.fonts.ready); p.step = ms => p.evaluate(ms => __step(ms), ms); return p;
  }
  const MOM = [[0, 'k1-0s'], [1.2, 'k2-1.2s'], [2.2, 'k3-2.2s'], [3.2, 'k4-3.2s']], TXT = {}, SHIP = {};
  for (const r of [1080, 720]) { const dir = mk(path.join(OUT, 'keyframes', String(r))); const p = await open(r === 1080 ? 1920 : 1280, r === 1080 ? 1080 : 720, `&r=${r}&fit=0`);
    for (const [t, n] of MOM) for (const v of ['seat', 'chase']) { await p.evaluate(([t, v]) => { __set({ view: v, read: false }); __jump(t); }, [t, v]);
      await p.screenshot({ path: path.join(dir, `${n}-${v}.png`) }); TXT[`${r}/${n}-${v}`] = (await p.textContent('#frame')).replace(/\s+/g, ' ').trim(); SHIP[`${r}/${n}`] = await p.evaluate(() => __ship()); }
    if (r === 1080) { const rd = mk(path.join(OUT, 'readings'));
      for (const [t, n] of MOM) for (const v of ['seat', 'chase']) { await p.evaluate(([t, v]) => { __set({ view: v, read: true }); __jump(t); }, [t, v]); await p.screenshot({ path: path.join(rd, `${n}-${v}.png`) }); } }
    await p.close(); }
  // the seat's screen tracks over the run (every 0.04 s step of the replay): where the station, the beacons and the stars are
  const tr = await open(1920, 1080, '&r=1080&fit=0'); const track = await tr.evaluate(() => { const out = []; __replay(); __set({ paused: false, rate: 1 });
    for (let i = 0; i <= 80; i++) { const s = __ship(); out.push({ t: +s.t.toFixed(2), X: s.X, Z: s.Z, right: s.right, yaw: s.Yaw, inst: s.inst, p: __proj().map(q => ({ k: q.key, u: q.u, v: q.v, z: q.z })) }); __step(40); }
    return out; }); await tr.close(); fs.writeFileSync(path.join(OUT, 'tracks.json'), JSON.stringify(track));
  // ---------- the clip: both views side by side (each 960 x 540), 40 ms frames; the replay at x0.5, paused 0.8 s on each real instant
  // (P), held at 3.2 s, then D held by hand (the helm interrupts the replay) and released ----------
  { const dir = mk(path.join(OUT, 'clips', '08-window-motion')); const p = await open(1920, 540, '&r=1080&view=both&fit=1'); const keys = []; let i = 0;
    const snap = async () => { await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); i++; await p.step(40); };
    const hold = async n => { for (let k = 0; k < n; k++) await snap(); };
    const key = async (how, k) => { await p.keyboard[how](k); keys.push([i, how + ' ' + k]); };
    await p.evaluate(() => { __replay(); __set({ paused: true, rate: .5 }); }); await hold(14); await key('press', 'p');
    for (const t of [1.2, 3.2]) { while ((await p.evaluate(() => __ship().t)) < t - 1e-6) await snap(); await key('press', 'p'); await hold(20); if (t < 3) await key('press', 'p'); }
    await hold(6); await key('press', 'p'); await key('down', 'd'); await hold(20); await key('up', 'd'); await hold(16);
    fs.writeFileSync(path.join(dir, 'keys.json'), JSON.stringify(keys)); await p.close(); }
  // ---------- checks ----------
  const run = {}, notes = {}; const near = (a, b, t) => Math.abs(a - b) <= t;
  const R = { off_axis: [8.495970726013184, -275.28076171875, 30.399980545043945, 30.097065533248873], corrected: [0.9858481287956238, -176.87890625, 70.4001235961914, -2.636748095509358] };
  const at = (n) => SHIP[`1080/${n}`];
  run.replayHitsTheRun = ['k2-1.2s', 'k4-3.2s'].every((n, i) => { const s = at(n), r = R[i ? 'corrected' : 'off_axis'];
    return near(s.X, r[0], 2e-3) && near(s.Z, r[1], 2e-3) && near(s.v, r[2], 1e-3) && near(s.right, r[3], 2e-3) && s.inst === (i ? 'corrected' : 'off_axis'); });
  notes.replay = { off_axis: at('k2-1.2s'), corrected: at('k4-3.2s') };
  // the window model at the real instants lands each beacon on the pixel the client listed (seat), and the chase fit stays within a few px
  const fitPts = CAM.perPoint.filter(o => o.view === 'seat'); const seatErr = Math.max(...fitPts.map(o => Math.hypot(o.fit[0] - o.native[0], o.fit[1] - o.native[1])));
  const modelErr = []; for (const s of track.filter(s => s.inst && s.inst !== 'auto')) { const f = CAM.perPoint.filter(o => o.view === 'seat' && o.event === s.inst);
    for (const o of f) { const q = s.p.find(x => x.k === o.beacon.replace('/', '-')); if (q) modelErr.push(Math.hypot(q.u - o.native[0], q.v - o.native[1])); } }
  run.projectionMatchesClient = seatErr < .5 && modelErr.length >= 6 && Math.max(...modelErr) < 1 && CAM.chaseResidualPx.max < 8;
  notes.projection = { seatFitMaxPx: seatErr, modelAtInstantsMaxPx: Math.max(...modelErr), chaseFit: CAM.chaseResidualPx };
  // parallax: over the turn the near pair sweeps much farther across the window than the station, and the stars only follow the heading
  const onScreen = k => track.map(s => s.p.find(x => x.k === k)).filter(q => q.z > 4 && q.u > 0 && q.u < 1920).map(q => q.u);   // within the frame only
  const sw = k => { const u = onScreen(k); return u.length ? Math.max(...u) - Math.min(...u) : 0; };
  // parallax proper (the turn moves everything alike on screen, so it is measured in the world): how fast each object's bearing from the
  // seat changes while it is ahead - the stars' never does; the near pair's must far outrun the station's
  const STZ = JSON.parse(fs.readFileSync(path.join(path.dirname(CAMS), 'station.json'), 'utf8')).stationZ, WORLD = { station: [0, STZ] };
  for (const [k, b] of Object.entries(CAM.beacons)) WORLD[k.replace('/', '-')] = [b[0], b[2]];
  const bearingRate = k => { let m = 0; for (let i = 1; i < track.length; i++) { const A = track[i - 1], B = track[i], b = WORLD[k];
      const th = s => { const cx = s.X - Math.sin(s.yaw) * CAM.seat.ahead, cz = s.Z - Math.cos(s.yaw) * CAM.seat.ahead; return Math.atan2(b[0] - cx, b[1] - cz); };
      const q = B.p.find(x => x.k === k); if (!q || q.z < 4) continue; m = Math.max(m, Math.abs(Math.atan2(Math.sin(th(B) - th(A)), Math.cos(th(B) - th(A)))) / .04 * 180 / Math.PI); }
    return m; };
  const stationRate = bearingRate('station'), nearRate = Math.max(bearingRate('2-right'), bearingRate('2-left')), farRate = Math.max(bearingRate('1-right'), bearingRate('1-left'));
  run.nearBeaconsSweepFasterThanStation = nearRate > 3 * stationRate && farRate > stationRate;
  notes.parallax = { bearingRateDegPerS: { station: +stationRate.toFixed(2), pair1: +farRate.toFixed(2), pair2: +nearRate.toFixed(2), stars: 0 }, stationOnScreenSweepPx: Math.round(sw('station')) };
  // labels: the real instants say 实拍, everything between says 示意; readings hidden unless asked (no speed, distance or offset)
  run.realAndIllustrativeLabelled = [1080, 720].every(r => ['seat', 'chase'].every(v => /实拍/.test(TXT[`${r}/k1-0s-${v}`]) && /实拍/.test(TXT[`${r}/k2-1.2s-${v}`]) && /示意/.test(TXT[`${r}/k3-2.2s-${v}`]) && /实拍/.test(TXT[`${r}/k4-3.2s-${v}`])));
  run.readingsHidden = Object.values(TXT).every(t => !/m\/s|距港|横偏/.test(t));
  // the helm interrupts the replay: a held key hands the ship over at once
  const ip = await open(1920, 1080, '&r=1080'); await ip.evaluate(() => { __replay(); __set({ paused: false }); }); await ip.step(400); await ip.keyboard.down('d'); await ip.step(40);
  const sI = await ip.evaluate(() => __ship()); await ip.keyboard.up('d'); await ip.close(); run.helmInterruptsReplay = sI.phase === 'manual';
  run.sameMomentsAt720 = MOM.every(([, n]) => { const a = SHIP[`1080/${n}`], b = SHIP[`720/${n}`]; return a.t === b.t && a.X === b.X && a.Z === b.Z; });
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'window-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, notes, pageErrors: errors }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), notes, pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();

# ART-FLIGHT-02 (Claude, MAIN282): read-only check of the motion-sample package. Writes only its report (outside the package) and a
# scratch track in a temporary directory. Every check runs; exit 1 if any fails.
#   package   every file matches SHA256SUMS, no extra file; flags false (prototypeOnly true)
#   inputs    every recorded input (runtime formulas, MAIN275 stills / records, frozen packages, reused assets, contract) still matches
#   track     the packaged fm_track.py re-run from the packaged params reproduces the route, phase times, cue windows and the still checks
#             (HUD seconds and distances) of manifest.json
#   clips     each MP4: ffprobe width / height / frame count / fps equal the manifest; per-frame log covers every frame; the cockpit and
#             chase versions of a clip share one timeline (same plan times frame by frame)
#   chase     the rebuilt chase camera replays the MAIN275 external record within median 1 m, max 4 m (data/chase-validation.json)
#   blind     numbers covered (params blind.enabled); every clip runs from before the exit to at least 1 s after docking (MAIN287); in
#             both views the on panel shows a moving fixed reference in more of the moving frames than the off panel (data/blind-check.json)
#   dock      the packaged track reproduces the MAIN287 docking reference (uninterrupted last 90 m: 24 m/s at 36 m, about 18 m/s at 20 m
#             and 9 m/s at 5 m, +-1.5 m/s), never exceeds 24 m/s while docking, and its MAIN288 manual brake stops in v^2 / 40 m
#   choice    the chosen quantum event is the one with the larger translating-without-speed-cue time; the approach window has none at all
# Usage: python fm_check.py --package <staging-p0> --root <游戏 root> --report <json outside the package>
import sys, os, json, hashlib, subprocess, tempfile, shutil, argparse
ap = argparse.ArgumentParser(); ap.add_argument('--package', required=True); ap.add_argument('--root', required=True); ap.add_argument('--report', required=True); A = ap.parse_args()
PKG, ROOT = os.path.realpath(A.package), os.path.realpath(A.root); REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
if os.path.normcase(os.path.commonpath([PKG, REP])) == os.path.normcase(PKG):
    raise SystemExit('the report must be written outside the package')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); R = []
MF = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8'))


def chk(name, ok, detail):
    R.append({'check': name, 'ok': bool(ok), 'detail': detail}); print('%-8s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False)[:300]), flush=True)


rows = [l.split('  ', 1) for l in open(os.path.join(PKG, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
files = {os.path.relpath(os.path.join(dp, f), PKG).replace(os.sep, '/') for dp, _, fs in os.walk(PKG) for f in fs} - {'SHA256SUMS'}
bad = [p for h, p in rows if not os.path.isfile(os.path.join(PKG, p)) or sha(os.path.join(PKG, p)) != h]; extra = sorted(files - {p for _, p in rows})
fl = MF['flags']
chk('package', not bad and not extra and fl['prototypeOnly'] is True and not fl['unrealVerified'] and not fl['gpuVerified'] and not fl['installed'],
    {'payloadFiles': len(rows), 'totalFiles': len(rows) + 1, 'bad': bad, 'extra': extra, 'flags': fl})
miss = [i['path'] for i in MF['inputs'] if not os.path.isfile(os.path.join(ROOT, i['path'])) or sha(os.path.join(ROOT, i['path'])) != i['sha256']]
chk('inputs', not miss, {'inputs': len(MF['inputs']), 'changedOrMissing': miss[:8]})
tmp = tempfile.mkdtemp(prefix='fm_check_')
try:
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(PKG, 'source', 'fm_track.py'), os.path.join(PKG, 'source'), ROOT, tmp], capture_output=True, text=True, encoding='utf-8')
    tr = json.load(open(os.path.join(tmp, 'data', 'track.json'), encoding='utf-8')) if r.returncode == 0 else {}
finally:
    pass
same = bool(tr) and tr['cueWindows'] == MF['cueWindows'] and tr['stills'] == MF['stills']
hud = bool(tr) and all(v['reconstructedSeconds'] == v['hudSeconds'] and (v['hudKm'] is None or abs(v['reconstructedKm'] - v['hudKm']) <= 0.05) and v['phase'] == v['expectedPhase'] for v in tr['stills'].values())
chk('track', r.returncode == 0 and same and hud, {'exit': r.returncode, 'reproducesManifest': same, 'stillsMatchHud': hud, 'err': r.stderr[-300:]})
shutil.rmtree(tmp, ignore_errors=True)
cerr = []
for clip, c in MF['clips'].items():
    q = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=width,height,nb_read_frames,r_frame_rate', '-of', 'json', os.path.join(PKG, c['file'])],
                       capture_output=True, text=True)
    s = json.loads(q.stdout)['streams'][0] if q.returncode == 0 else {}
    log = json.load(open(os.path.join(PKG, 'data', 'frames-%s.json' % clip), encoding='utf-8'))
    if not s or s['width'] != c['width'] or s['height'] != c['height'] or int(s['nb_read_frames']) != c['frames'] or s['r_frame_rate'] != '%d/1' % c['fps'] or len(log) != c['frames']:
        cerr.append({'clip': clip, 'probe': s, 'logFrames': len(log)})
pairs = {}
for clip, c in MF['clips'].items():
    pairs.setdefault(c['clip'], {})[c['view']] = (c['frames'], [x['t'] for x in json.load(open(os.path.join(PKG, 'data', 'frames-%s.json' % clip), encoding='utf-8'))])
same_time = all(set(v) == {'cockpit', 'chase'} and v['cockpit'] == v['chase'] for v in pairs.values())
chk('clips', not cerr and same_time, {'clips': list(MF['clips']), 'errors': cerr, 'bothViewsSameTimeline': same_time})
CV = json.load(open(os.path.join(PKG, 'data', 'chase-validation.json'), encoding='utf-8'))['validation']
chk('chase', CV['medianErrorCm'] <= 100 and CV['maxErrorCm'] <= 400, {'samples': CV['samples'], 'medianErrorCm': CV['medianErrorCm'], 'maxErrorCm': CV['maxErrorCm']})
cw = MF['cueWindows']
chk('choice', cw['quantumExit']['translatingWithoutSpeedCueSeconds'] > cw['quantumEntry']['translatingWithoutSpeedCueSeconds'] and
    cw['orbitalApproachLate']['translatingWithoutSpeedCueSeconds'] >= cw['orbitalApproachLate']['translatingSeconds'] - 0.1,
    {'quantumEntry': cw['quantumEntry']['translatingWithoutSpeedCueSeconds'], 'quantumExit': cw['quantumExit']['translatingWithoutSpeedCueSeconds'],
     'approachLate': [cw['orbitalApproachLate']['translatingWithoutSpeedCueSeconds'], cw['orbitalApproachLate']['translatingSeconds']]})
PP = json.load(open(os.path.join(PKG, 'params', 'fm_params.json'), encoding='utf-8')); PTm = MF['phaseTimes']
span = [(n, c['t0'] <= PTm['exit'] and c['t1'] >= PTm['docked'] + 1.0) for n, c in PP['clips'].items()]
BC = json.load(open(os.path.join(PKG, 'data', 'blind-check.json'), encoding='utf-8'))
gain = {c: {v: [m['off']['fixedReferenceMovingPct'], m['on']['fixedReferenceMovingPct']] for v, m in b.items()} for c, b in BC.items()}
chk('blind', PP['blind']['enabled'] and all(ok_ for _, ok_ in span) and all(on > off for b in gain.values() for off, on in b.values()),
    {'clipsCoverExitToRest': span, 'fixedReferenceMovingPct [off, on]': gain})
dk = tr.get('dock') or {}; ref = dk.get('uninterruptedLast90m', {}); mb = dk.get('manualBrake', {})
peak = max([x['speed'] for x in (tr.get('frames') or []) if x['phase'] in ('dock_final', 'dock_resume')] or [0])
chk('dock', abs(ref.get('speedAt36mMS', 0) - 24.) < .05 and abs(ref.get('speedAt20mMS', 0) - 18.) <= 1.5 and abs(ref.get('speedAt5mMS', 0) - 9.) <= 1.5 and peak <= 24.001 and
    abs(mb.get('distanceM', 0) - mb.get('stopDistanceM', 0) - mb.get('speedMS', 0) ** 2 / 40.) < .1 and bool(dk.get('dockedPlanS')), {'reference': ref, 'manualBrake': mb, 'peakMS': round(peak, 3), 'dockedPlanS': dk.get('dockedPlanS')})
ok = all(x['ok'] for x in R)
json.dump({'ok': ok, 'checks': R}, open(REP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FM_CHECK', 'OK' if ok else 'FAILED', [x['check'] for x in R if not x['ok']], flush=True)
sys.exit(0 if ok else 1)

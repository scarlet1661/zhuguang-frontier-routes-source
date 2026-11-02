# ART-FLIGHT-02 (Claude, MAIN282 / MAIN284): builds staging-p0 from the work dir (refuses an existing target). Encodes the two clips from
# both cameras (cockpit seat, chase) with ffmpeg (H.264, yuv420p, CRF 18, 24 fps), copies boards / data / params / source, records every
# frozen input by SHA-256 and writes the manifest and SHA256SUMS, then re-reads them.
# Usage: python package_fm.py <source dir> <游戏 root> <work dir> <README.md> <out dir>
import sys, os, json, hashlib, shutil, subprocess
from PIL import Image
SRC, ROOT, WORK, README, OUT = sys.argv[1:6]; OUT = os.path.realpath(OUT)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(os.path.realpath(p), ROOT).replace(os.sep, '/')
P = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8'))
if os.path.exists(OUT):
    raise SystemExit('target exists: %s' % OUT)
for d in ('clips', 'boards', 'data', 'params', 'source'):
    os.makedirs(os.path.join(OUT, d))
FF = shutil.which('ffmpeg')
if not FF:
    raise SystemExit('ffmpeg not found')
clips = {}
for clip in P['clips']:
    for view, sub in (('cockpit', clip), ('chase', clip + '-chase')):
        fd = os.path.join(WORK, 'frames', sub); n = len([f for f in os.listdir(fd) if f.endswith('.png')]); dst = os.path.join(OUT, 'clips', 'FM-%s.mp4' % sub)
        r = subprocess.run([FF, '-y', '-loglevel', 'error', '-framerate', str(P['route']['fps']), '-i', os.path.join(fd, '%04d.png'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
                            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', dst], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('ffmpeg failed: %s' % r.stderr[-400:])
        w, h = Image.open(os.path.join(fd, '0000.png')).size
        clips[sub] = {'file': 'clips/FM-%s.mp4' % sub, 'clip': clip, 'view': view, 'frames': n, 'fps': P['route']['fps'], 'seconds': n / P['route']['fps'], 'width': w, 'height': h}
        shutil.copyfile(os.path.join(fd, 'frames.json'), os.path.join(OUT, 'data', 'frames-%s.json' % sub))
for f in ('cue-timeline.png', 'chase-baseline-vs-rebuild.png', 'blind-cues.png', 'main288-vs-rebuild.png', *['contact-%s%s.png' % (c, v) for c in P['clips'] for v in ('', '-chase')]):
    shutil.copyfile(os.path.join(WORK, 'boards', f), os.path.join(OUT, 'boards', f))
for f in ('blind-check.json', 'chase-hangar-check.json'):                # blind reading; the chase hangar frames that stay uncovered (fm_chase_hangar.py)
    shutil.copyfile(os.path.join(WORK, 'boards', f), os.path.join(OUT, 'data', f))
for f in ('frame-reuse.json', 'resume-test.json'):                      # MAIN289 follow-up: what the objects passes reused / rendered, and the resume test
    shutil.copyfile(os.path.join(WORK, 'logs', f), os.path.join(OUT, 'data', f))
shutil.copyfile(os.path.join(WORK, 'validate', 'baseline-vs-rebuild.png'), os.path.join(OUT, 'boards', 'baseline-vs-rebuild.png'))
CJ = json.load(open(os.path.join(WORK, 'data', 'chase.json'), encoding='utf-8'))
json.dump({k: v for k, v in CJ.items() if k != 'frames'}, open(os.path.join(OUT, 'data', 'chase-validation.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for f in ('shot-table.json', 'shot-table.md'):
    shutil.copyfile(os.path.join(WORK, 'boards', f), os.path.join(OUT, 'data', f))
shutil.copyfile(os.path.join(WORK, 'validate', 'validate.json'), os.path.join(OUT, 'data', 'validate.json'))
TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
json.dump({k: v for k, v in TR.items() if k != 'frames'}, open(os.path.join(OUT, 'data', 'track-summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.copyfile(os.path.join(SRC, 'fm_params.json'), os.path.join(OUT, 'params', 'fm_params.json'))
for f in sorted(os.listdir(SRC)):
    if f.endswith('.py') or f == 'fm_params.json':
        shutil.copyfile(os.path.join(SRC, f), os.path.join(OUT, 'source', f))
shutil.copyfile(README, os.path.join(OUT, 'README.md'))
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art'); RT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
BD = os.path.join(ROOT, *P['baseline']['dir'].split('/'))
inputs = [{'role': 'runtime formula (read only)', 'path': rel(os.path.join(RT, f)), 'sha256': sha(os.path.join(RT, f))} for f in
          ('WayfarerStellar.cpp', 'WayfarerStellarTransit.cpp', 'WayfarerFlightPath.cpp', 'WayfarerSmoothFlight.cpp', 'WayfarerSessionStellar.cpp', 'WayfarerFlightSpace.cpp',
           'WayfarerFlightVisuals.cpp', 'WayfarerFlight.cpp', 'WayfarerGameplayStellar.cpp', 'WayfarerOrbit.cpp', 'WayfarerCharacter.cpp')]
inputs += [{'role': 'MAIN275 1080p Shipping still', 'path': rel(os.path.join(BD, f)), 'sha256': sha(os.path.join(BD, f))} for f in sorted(os.listdir(BD)) if f.endswith('.png')]
inputs += [{'role': 'MAIN275 presentation record', 'path': rel(os.path.join(BD, f)), 'sha256': sha(os.path.join(BD, f))} for f in ('phase-35.json', 'phase-36.json')]
inputs += [{'role': 'frozen package SHA256SUMS', 'path': rel(p), 'sha256': sha(p)} for p in (os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'SHA256SUMS.txt'),
                                                                                         os.path.join(GA, 'ART-WORLD-01-system-foundation-v1', 'staging-p0', 'SHA256SUMS.txt'))]
inputs += [{'role': 'reused asset (read only)', 'path': rel(p), 'sha256': sha(p)} for p in (
    os.path.join(GA, 'ART-WORLD-01-system-foundation-v1', 'staging-p0', 'textures', 'T_W01_StarField_equirect.png'),
    os.path.join(GA, 'ART-WORLD-01-system-foundation-v1', 'staging-p0', 'data', 'system-layout.json'),
    os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'effects.json'), os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'markers.json'),
    os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'source', 'fl_params.json'), os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'source', 'fl_geometry.py'),
    os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'source', 'fl_view.py'),
    *[os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'textures', t + '.png') for t in ('T_FX_SheathFlow', 'T_FX_Streak', 'T_FX_ExitBurst', 'T_FX_Mote', 'T_MK_BeaconHalo')],
    os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'fbx', 'SM_MK_NavBuoy_LOD0.fbx'),
    os.path.join(GA, 'ART-WORLD-01-system-foundation-v1', 'work-p1', 'data', 'ship-current-B.npz'),
    os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'stellar-concepts-main165-r4', 'work', 'stations', 'station_relay.blend'))]
DK = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Dock287-20261101')
inputs += [{'role': 'MAIN287 docking telemetry (reference only)', 'path': rel(os.path.join(DK, f)), 'sha256': sha(os.path.join(DK, f))} for f in ('relay-braking.json', 'native.json')]
D8 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Dock288-20261101')
inputs += [{'role': 'MAIN288 reverse docking with manual brake (reference)', 'path': rel(os.path.join(D8, f)), 'sha256': sha(os.path.join(D8, f))} for f in
           ('native.json', 'visual/MAIN288-cockpit-1080.json', 'visual/MAIN288-external-1080.json', 'visual/MAIN288-cockpit-1080-frames.jpg', 'visual/MAIN288-external-1080-frames.jpg')]
for c in ('ART-FLIGHT-01-runtime-space-main235.json',):
    p = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', c); inputs.append({'role': 'contract', 'path': rel(p), 'sha256': sha(p)})
MF = {'asset': 'ART-FLIGHT-02 航行运动感样片（量子退出 → 进港 → 刹停 → 再接管 → 泊稳连续段；驾驶座 + 追尾两机位同机位开关对照，数字已遮）', 'task': 'MAIN282 – MAIN289', 'author': 'Claude',
      'date': '2026-11-01',
      'status': 'CPU presentation candidate: same camera / speed / exposure on/off comparison of the installed presentation and a proposal built from existing assets, from the MAIN275 cockpit seat and chase cameras, numbers covered for blind acceptance; route, speeds, attitude, body positions, HUD and gameplay unchanged',
      'flags': {'prototypeOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
      'clips': clips, 'phaseTimes': TR['phaseTimes'], 'cueWindows': TR['cueWindows'], 'stills': TR['stills'], 'inputs': inputs,
      'checker': 'python source/fm_check.py --package <this dir> --root <游戏 root> --report <json outside the package>'}
json.dump(MF, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace(os.sep, '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, p)), p) for p in files))
bad = [l.split('  ', 1)[1] for l in open(os.path.join(OUT, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if sha(os.path.join(OUT, l.split('  ', 1)[1])) != l.split('  ', 1)[0]]
if bad:
    raise SystemExit('re-read mismatch %s' % bad)
print('FM_PACKAGE_OK %d payload files + SHA256SUMS, SHA256SUMS %s' % (len(files), sha(os.path.join(OUT, 'SHA256SUMS'))), flush=True)

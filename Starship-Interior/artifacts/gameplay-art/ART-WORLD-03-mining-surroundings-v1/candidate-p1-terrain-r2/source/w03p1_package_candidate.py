# ART-WORLD-03 P1 terrain r2 (Claude): builds the r2 candidate package for resource acceptance (MAIN279) from a passed candidate
# work dir. Not formal LOD packaging, no terrain replacement; flags stay false. Fail-stop:
#   1 guard     the target is new and outside the frozen packages, the kit and the work dir
#   2 frozen    staging-p0, prep-p1, staging-p1-material-sample match their SHA256SUMS and the MAIN277 contract pins
#   3 inputs    the committed results equal the work's reports byte for byte (trial-summary: work path as basename only);
#               far-jump: every setup <= 1 px; route check: every verdict true; trial: every step ok
#   4 copy      fbx/ (24), prep-next/, reports/, previews/ (two captioned renders + camera), source/ (this kit's *.py), README.md
#   5 manifest  per-FBX unit / LOD / triangles / vertices / SHA-256, pins, trial arguments, the worst switch place and camera
#   6 sums      SHA256SUMS over every file, then re-read and re-hashed
# Usage: python w03p1_package_candidate.py --work <work> --results <committed results dir> --previews <captioned dir>
#        --camera <ramp-top-camera.json> --readme <README.md> --out <new package dir>
import sys, os, json, hashlib, shutil, argparse
KIT = os.path.dirname(os.path.realpath(__file__)); M = os.path.dirname(KIT); ROOT = os.path.realpath(os.path.join(M, '..', '..', '..', '..'))
P0, PREP, MAT = (os.path.join(M, d) for d in ('staging-p0', 'prep-p1', 'staging-p1-material-sample'))
CONTRACT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-WORLD-03-terrain-trial-main277.json')
ap = argparse.ArgumentParser()
for a in ('work', 'results', 'previews', 'camera', 'readme', 'out'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); WORK, OUT = os.path.realpath(A.work), os.path.realpath(A.out)
sys.path.insert(0, KIT); sys.dont_write_bytecode = True
import w03p1_fbx_tangents as FT
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
under = lambda d, p: os.path.normcase(os.path.commonpath([os.path.realpath(d), p])) == os.path.normcase(os.path.realpath(d))


def need(ok, what):
    if not ok:
        raise SystemExit('package stopped: %s' % what)
    print('OK', what, flush=True)


def sums(d):
    rows = [l.split('  ', 1) for l in open(os.path.join(d, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
    files = {os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/') for dp, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS'}
    return sha(os.path.join(d, 'SHA256SUMS')), [p for h, p in rows if not os.path.isfile(os.path.join(d, p)) or sha(os.path.join(d, p)) != h], sorted(files - {p for _, p in rows})


# ---- 1 guard, 2 frozen
need(not os.path.exists(OUT) and not any(under(d, OUT) for d in (P0, PREP, MAT, KIT, WORK)), 'target %s is new and outside the frozen packages, the kit and the work' % os.path.basename(OUT))
FZ = {os.path.basename(d): sums(d) for d in (P0, PREP, MAT)}; C77 = json.load(open(CONTRACT, encoding='utf-8'))
need(all(not b and not e for _, b, e in FZ.values()) and C77['frozen'] == {k: FZ[k][0] for k in C77['frozen']}, 'frozen packages unchanged and pinned by MAIN277')
# ---- 3 inputs
R, WR = os.path.realpath(A.results), os.path.join(WORK, 'reports'); S = json.load(open(os.path.join(WR, 'trial-summary.json'), encoding='utf-8'))
S['args']['work'] = os.path.basename(S['args']['work']); same = {}
for f in sorted(os.listdir(R)):
    src = {'trial-lods.json': os.path.join(WORK, 'data', 'trial-lods.json'), 'prep-next-lod-plan.json': os.path.join(WORK, 'prep-next', 'data', 'lod-plan.json')}.get(f, os.path.join(WR, f))
    same[f] = json.load(open(os.path.join(R, f), encoding='utf-8')) == S if f == 'trial-summary.json' else sha(os.path.join(R, f)) == sha(src)
need(all(same.values()), 'committed results equal the work reports (%d files)' % len(same))
FJ, RC = json.load(open(os.path.join(WR, 'far-jump.json'), encoding='utf-8')), json.load(open(os.path.join(WR, 'route-check.json'), encoding='utf-8'))
need(all(s['ok'] for s in S['steps']) and all(v['allWithin1px'] for v in FJ['lods'].values()) and all(RC['verdict'].values()), 'trial steps ok, far jump <= 1 px, route verdicts true')
# ---- 4 copy
for d in ('fbx', 'reports', 'previews', 'source'):
    os.makedirs(os.path.join(OUT, d))
FB = sorted(f for f in os.listdir(os.path.join(WORK, 'fbx')) if f.endswith('.fbx')); need(len(FB) == 24, '24 FBX in the work')
for f in FB:
    shutil.copyfile(os.path.join(WORK, 'fbx', f), os.path.join(OUT, 'fbx', f))
shutil.copytree(os.path.join(WORK, 'prep-next'), os.path.join(OUT, 'prep-next'))
for f in sorted(os.listdir(R)):
    shutil.copyfile(os.path.join(R, f), os.path.join(OUT, 'reports', f))
for f in ('far-jump.json', 'route-check.json'):
    shutil.copyfile(os.path.join(WR, f), os.path.join(OUT, 'reports', f))
for f in ('ramp-top-before.png', 'ramp-top-after.png'):
    shutil.copyfile(os.path.join(A.previews, f), os.path.join(OUT, 'previews', f))
shutil.copyfile(A.camera, os.path.join(OUT, 'previews', 'ramp-top-camera.json'))
for f in sorted(x for x in os.listdir(KIT) if x.endswith('.py')):
    shutil.copyfile(os.path.join(KIT, f), os.path.join(OUT, 'source', f))
shutil.copyfile(A.readme, os.path.join(OUT, 'README.md'))
# ---- 5 manifest
fbx = []
for f in FB:
    g = FT.basis(FT.parse(open(os.path.join(OUT, 'fbx', f), 'rb').read())); st = FT.stats(g); unit, lod = f[:-9], int(f[-5])
    fbx.append({'file': 'fbx/' + f, 'unit': unit, 'lod': lod, 'triangles': len(g['cv']) // 3, 'vertices': len(g['V']), 'zeroTangents': st['zeroTangents'], 'sha256': sha(os.path.join(OUT, 'fbx', f))})
worst = max(((k, r) for k, v in FJ['lods'].items() for r in v['setups']), key=lambda kr: max(kr[1]['projectedPx'], kr[1]['skylinePx']))
MF = {'asset': 'ART-WORLD-03 石脊矿港 P1 terrain r2 candidate (8 chunks x LOD0 / LOD1 / LOD2)', 'task': 'MAIN277 - MAIN279', 'author': 'Claude', 'date': '2026-11-01',
      'status': 'candidate for resource acceptance; not formal LOD packaging, no terrain replacement; geometry of the work %s (tool chain a65e111)' % S['args']['work'],
      'flags': {'candidate': True, 'formalLod': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False},
      'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-03-terrain-trial-main277.json', 'sha256': sha(CONTRACT)},
      'frozen': {k: v[0] for k, v in FZ.items()}, 'trialArgs': {'farCap': S['args']['far_cap'], 'nearCap': S['args']['near_cap'], 'fade': S['args']['fade']},
      'kit': 'source/ = Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1/source-p1terrain-r2/*.py in the commit that adds this package',
      'unchanged': ['sun (MAIN257)', 'pit position', 'collision (NoCollision)', 'port pad', 'routes', 'doors', 'cargo', 'gameplay', 'frozen packages'],
      'farLod': {'thresholdsM': FJ['rule']['base'], 'hysteresis': FJ['rule']['hysteresis'], 'scaling': FJ['rule']['scaling'], 'distance': FJ['rule']['distance'],
                 'worst': {'lod': worst[0], **{k: worst[1][k] for k in ('hfovDeg', 'widthPx', 'at', 'distanceM', 'projectedPx', 'projectedCamera')},
                           'place': FJ['lods'][worst[0]]['projectedPlace']}, 'allWithin1px': True, 'decision': 'candidate thresholds stand (30 / 100 km); nothing pushed out, no LOD kept'},
      'fbx': fbx, 'reports': sorted('reports/' + f for f in os.listdir(os.path.join(OUT, 'reports'))), 'previews': ['previews/ramp-top-before.png', 'previews/ramp-top-after.png', 'previews/ramp-top-camera.json'],
      'rerun': 'python source-p1terrain-r2/w03p1_candidate_rerun.py --package <this dir> --work <new dir outside the packages> --reference trial-p1-terrain/run-09 --report <json outside the packages>'}
json.dump(MF, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
# ---- 6 sums
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace(os.sep, '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, p)), p) for p in files))
h, bad, extra = sums(OUT); need(not bad and not extra, 'SHA256SUMS re-read: %d files, SHA256SUMS %s' % (len(files), h))
print('W03P1_PACKAGE_OK', h, flush=True)

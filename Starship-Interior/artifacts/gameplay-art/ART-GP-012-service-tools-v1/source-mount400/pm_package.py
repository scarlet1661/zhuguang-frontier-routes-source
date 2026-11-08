# ART-GP-012 MAIN400 prep-mount (Claude): freeze prep-mount-main400. Refuses unless the ArtRequests top section is the one read before
# freezing, the MAIN400 contract references match their SHA, the recommended candidate passes every static gate and the mapping matches
# the GP-012 package sums. Writes README (work README.md), placement.json, reports/, previews/ (3 key images), mapping/, source/,
# manifest.json, FILELIST.txt, SHA256SUMS.txt (LF, UTF-8; every file except SHA256SUMS.txt).
# Usage: python pm_package.py <source dir> <work dir> <out dir> <ArtRequests.md> <expected top '## ' prefix> <contract json> <extra refs json>
import sys, os, json, shutil, hashlib
SRC, WORK, OUT, ARQ, TOPH, CONTRACT, EXTRA = sys.argv[1:8]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
top = [l for l in open(ARQ, encoding='utf-8').read().splitlines() if l.startswith('## ')][0]
assert top.startswith(TOPH), ('ArtRequests top changed - re-read before freezing', top)
assert not os.path.exists(OUT), ('output exists; frozen packages are not rewritten', OUT)
C = jl(CONTRACT); refs = [{'path': r['path'], 'sha256': r['sha256'], 'matches': os.path.exists(r['path']) and sha(r['path']) == r['sha256']} for r in C['references']]
assert all(r['matches'] for r in refs), refs
extra = [{'path': p, 'role': role, 'sha256': sha(p)} for role, p in jl(EXTRA).items()]
MC = jl(os.path.join(WORK, 'mount-check.json')); MAP = jl(os.path.join(WORK, 'mapping', 'gp012-unreal-mapping.json')); CFG = jl(os.path.join(SRC, 'pm_config.json'))
R = MC['candidates']['B_front']; rob = min(v['exactMinToKitCm'] for v in R['robotClips'].values())
blocked = sum(v['blockedByKit'] for s in R['sightLines'].values() for v in s.values()); rays = sum(v['rays'] for s in R['sightLines'].values() for v in s.values())
gates = {'closed 0 overlaps': R['closed']['overlaps'] == 0, 'lid sweep 0 overlaps': R['lidSweep']['worst']['overlaps'] == 0,
         'tool lift 0 overlaps': R['toolLift']['worst']['overlaps'] == 0, 'robot >= 5 cm': rob >= 5.0, 'outside route capsule': R['routeCapsule']['clearanceCm'] > 0,
         'no point in capsule AABB': R['routeCapsule']['kitPointsInsideCapsuleAABB'] == 0, 'locker zone >= 10 cm': R['lockerZone']['minDistanceCm'] >= 10,
         'sight lines unblocked': blocked == 0, 'mapping matches GP-012 sums': MAP['allReferencedFilesMatchPackageSums'],
         'three key images': len(os.listdir(os.path.join(WORK, 'key'))) == 3}
bad = [k for k, v in gates.items() if not v]; assert not bad, bad
PZ = R['poseUE']; A = MAP
PD = jl(os.path.join(WORK, 'plan-data.json')); BZ = min(s['zmin'] for s in PD['station'] if s['label'][:10] in ('part_01626', 'part_01627', 'part_01628'))   # 供电 B lowest part
placement = {
 'task': 'MAIN400 NEED-03 diagnostic-station placement candidate (assembly only)', 'contract': {'path': CONTRACT, 'sha256': sha(CONTRACT)}, 'artRequestsTopAtFreeze': top,
 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gameplayChanges': False,
 'conclusion': 'one usable position: the floor in front of 供电 B, hinge to the wall. No bench top qualifies (the service units are wall-hung canisters; their tops carry caps, bolts and a duct right under the 系统诊断 screen).',
 'recommended': {'actorRoot': 'SM_ServiceTools_CaseBase (pivot = bottom-face centre, skid soles)', 'locationUE': [PZ['x'], PZ['y'], PZ['z']],
                 'rotationUE': {'pitch': 0.0, 'yaw': PZ['yawDeg'], 'roll': 0.0}, 'scale': 1.0,
                 'facing': 'hinge (case local -Y) toward the wall (+Y UE); handle and latches toward the room (-Y UE)',
                 'floorTopZ': round(MC['floorTopZ'], 4), 'floorGapCm': CFG['floorGap'], 'floorGapReason': 'no coplanar contact with the floor top (as GP-011 placement)',
                 'components': {'lid': A['lid'], 'tools': A['tools']}},
 'checks': {'closed': R['closed'], 'lidSweep': R['lidSweep']['worst'], 'toolLift': {'worst': R['toolLift']['worst'], 'at12cm': R['toolLift']['last'],
            'note': 'the nearest surface during the lift is the floor under the case base (2.07 cm with the tools still seated); no other obstacle'},
            'sweptVolumeUE': R['sweptBoundsUE'], 'sweptBoxCaseLocal': R['sweptBoxCaseLocal'], 'robotClips': R['robotClips'], 'routeCapsule': R['routeCapsule'],
            'lockerDrawerZone': R['lockerZone'], 'sightLines': {'rays': rays, 'blockedByKit': blocked, 'detail': R['sightLines'], 'eyes': len(CFG['eyes']),
                                                                  'targets': {k: len(v) for k, v in CFG['sightTargets'].items()}}},
 'rejectedCandidates': {k: {'poseUE': v['poseUE'], 'robotExactMinCm': min(c['exactMinToKitCm'] for c in v['robotClips'].values()),
                            'routeCapsuleClearanceCm': v['routeCapsule']['clearanceCm'], 'pointsInCapsuleAABB': v['routeCapsule']['kitPointsInsideCapsuleAABB']}
                        for k, v in MC['candidates'].items() if k != 'B_front'},
 'interference': [
  {'with': 'floor part_00760', 'state': 'closed', 'gapCm': R['closed']['minGapCm'], 'kind': 'designed 0.02 cm lift'},
  {'with': 'lowest rail part_00244 (z 25.7-32.2)', 'state': 'lid 105 deg', 'gapCm': R['lidSweep']['worst']['minGapCm'], 'kind': 'nearest station surface of the whole sweep'},
  {'with': '供电 B lowest band (z %.2f)' % BZ, 'state': 'any', 'gapCm': round(BZ - R['sweptBoundsUE'][1][2], 2), 'kind': 'vertical, above the swept volume'},
  {'with': 'robot A_bench_* clips (1239 frames)', 'state': 'closed and open', 'gapCm': rob, 'kind': 'author clips, arrival frame 48'},
  {'with': 'MAIN325 route capsule r 32', 'state': 'swept', 'gapCm': R['routeCapsule']['clearanceCm'], 'kind': 'horizontal'},
  {'with': 'GP-011 drawer pull-out zone', 'state': 'swept', 'gapCm': R['lockerZone']['minDistanceCm'], 'kind': '3D box distance'}],
 'missingReferences': [
  'current WayfarerPlay.umap triangles after MAIN333 (map 508aace0...): only the Inset333 replacement meshes exist as triangles; part_00240 / part_00241 kept as a conservative union',
  'player passage and interaction stand points at 供电 A / B and the 系统诊断 screen (walkway width, pawn capsule paths)',
  'robot travel beyond the MAIN325 wait point -> work root segment',
  'engine-side robot arm integration (MAIN328: arm engine integration checked separately); only the frozen author clips were swept',
  'dynamic pawn test (station-capsule dynamicPawnTest = false)'],
 'pendingEngineering': [
  '通道待工程: the swept footprint reaches y 165.1, about 22 cm in front of the 供电 B front face (y 187.1); closed height 9.94 cm above the floor, open up to 31.7 cm; the kit has no collision - a pawn blocker and the walkway judgement are engineering decisions. The static gaps above are not a passage pass.',
  'robot sweep in engine (arm integration) and native import / GPU look', 'final install position is decided by Codex in the running game'],
 'references': refs + extra, 'gp012Package': A['package']}
os.makedirs(OUT)
def put(src, rel):
    d = os.path.join(OUT, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)
put(os.path.join(WORK, 'README.md'), 'README.md'); jd(placement, os.path.join(OUT, 'placement.json'))
put(os.path.join(WORK, 'mount-check.json'), 'reports/mount-check.json'); put(os.path.join(WORK, 'plan-data.json'), 'reports/plan-data.json')
for f in sorted(os.listdir(os.path.join(WORK, 'key'))): put(os.path.join(WORK, 'key', f), 'previews/' + f)
put(os.path.join(WORK, 'mapping', 'gp012-unreal-mapping.json'), 'mapping/gp012-unreal-mapping.json')
for f in ('pm_config.json', 'pm_refs.json', 'pm_check.py', 'pm_plan.py', 'pm_map.py', 'pm_package.py'): put(os.path.join(SRC, f), 'source/' + f)
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
man = {'id': 'ART-GP-012 prep-mount-main400', 'contract': placement['contract'], 'artRequestsTopAtFreeze': top, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
       'gates': gates, 'references': refs + extra, 'keyImages': [f for f in files if f.startswith('previews/')],
       'files': [{'path': f, 'bytes': os.path.getsize(os.path.join(OUT, f)), 'sha256': sha(os.path.join(OUT, f))} for f in files]}
jd(man, os.path.join(OUT, 'manifest.json')); files.append('manifest.json')
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(OUT, f))) for f in sorted(files)))
files.append('FILELIST.txt')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in sorted(files)))
print('PM_PACKAGE', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))

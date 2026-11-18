# MAIN619 packaging: re-check ArtRequests / contract, build candidate-rim-p0.building, write derived data, SHA256SUMS, rename; then the handoff.
import os, sys, json, shutil, hashlib, datetime
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from q1_common import *
EXPECT_MTIME = sys.argv[1]; W = os.path.join(HERE, 'w'); C6 = os.path.join(W, 'c6')
AR = os.path.join(LAB, 'Docs', 'ArtRequests.md'); mt = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt == EXPECT_MTIME, ('ArtRequests changed', mt)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-rim-main619.json'); assert sha(CONP).startswith('58c83366a55a'); txt = open(AR, encoding='utf-8').read(); assert '## MAIN619 · 砾环洞口上沿尖片' in txt
DST = os.path.join(W14, 'candidate-rim-p0'); BLD = DST + '.building'; assert not os.path.exists(DST) and not os.path.exists(BLD)
for d in ('fbx', 'views', 'diagnosis', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
cp = lambda a, b: shutil.copyfile(a, os.path.join(BLD, *b.split('/')))
cp(os.path.join(C6, 'fbx', 'SM_W14_MotherRock.fbx'), 'fbx/SM_W14_MotherRock.fbx')
for f in ('rim_approach-far_before_720.png', 'rim_approach-far_after_720.png', 'rim_crop-pair_3x.png', 'rim_section_upper-right.png'): cp(os.path.join(W, 'frames', f), 'views/' + f)
for f in os.listdir(os.path.join(W, 'pkgdiag')): cp(os.path.join(W, 'pkgdiag', f), 'diagnosis/' + f)
for f in ('build-report.json', 'check-report.json', 'check-bvh.json', 'section-upper-right.json'): cp(os.path.join(C6, 'data', f), 'data/' + f)
cp(os.path.join(W, 'frames', 'render-report.json'), 'data/render-report.json')
for f in ('q1_common.py', 'q1_trace_bl.py', 'q1_diag.py', 'r2_build.py', 'r2_beds.py', 'beds.json', 'r3_check_bl.py', 'r3_check.py', 'r4_frames_bl.py', 'r4_crops.py', 'r5_section.py', 'r6_package.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(os.path.join(HERE, 'README.md'), 'README.md')
# derived: changed-face list and binding
rep = jl(os.path.join(C6, 'data', 'build-report.json')); ck = jl(os.path.join(C6, 'data', 'check-report.json'))
runs = [{'strip': 'profiles %d-%d' % (r['profile'], r['profile'] + 1), 'stationsOfTheLowerProfile': r['stations'], 'wholeLoop': r['wholeLoop'], 'cluster': r['cluster'], 'triangles': r['triangles'], 'meanCrossEdgeOldM': r['meanCrossEdgeOldM'], 'meanCrossEdgeNewM': r['meanCrossEdgeNewM'], 'ordinals': r['ordinals']} for r in rep['runs']]
bedset = set(rep['changedTriangles']['byKind']['bed']['ordinals'])
CF = {'task': 'MAIN619', 'base': {'path': rel(SRC), 'sha256': sha(SRC), 'triangles': rep['source']['triangles'], 'vertices': rep['source']['vertices']}, 'candidate': {'fbx': 'fbx/SM_W14_MotherRock.fbx', 'sha256': rep['candidate']['sha256'], 'triangles': rep['candidate']['triangles'], 'vertices': rep['candidate']['vertices']},
      'grid': 'triangle ordinals of the FBX; vertex id = station * 71 + profile for ids below 7100 (ids 7100-7138 are the 39 pocket vertices of MAIN613; ids from 7139 are new)',
      'rejoinedRuns': runs, 'rejoinedThenCutByABed': sorted(f for r in rep['runs'] for f in r['ordinals'] if f in bedset),
      'beds': [{k: b[k] for k in ('name', 'profile', 'upper', 'stationsOfChainA', 'depthsM', 'oldTrianglesReplaced', 'trianglesNow') if k in b} for b in rep['beds']['blocks']],
      'byKind': {k: {'count': v['count'], 'ordinals': v['ordinals']} for k, v in rep['changedTriangles']['byKind'].items()}, 'appendedTriangles': {'count': rep['candidate']['triangles'] - rep['source']['triangles'], 'firstOrdinal': rep['source']['triangles']},
      'neighbourTrianglesNormalsOnly': rep['neighbourTrianglesWithRecomputedCornerNormals'], 'newVertices': rep['beds']['vertices'], 'untouchedTriangles': ck['checks']['untouchedTriangles']['count']}
json.dump(CF, open(os.path.join(BLD, 'data', 'changed-faces.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ASM = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'); A = jl(ASM); row = [p for p in A['pieces'] if p['id'] == 'belt_mine/foundation574/rock00'][0]
BIND = {'task': 'MAIN619', 'readFrom': {'path': rel(ASM), 'sha256': sha(ASM), 'note': 'read only, not changed'},
        'row': {'id': row['id'], 'asset': row['asset'], 'forcedLod': row['forcedLod'], 'visualAsset': row.get('visualAsset')},
        'proposal': {'visualAsset': '/Game/World428/Rim619/SM_W14_MotherRock_Rim619', 'from': 'fbx/SM_W14_MotherRock.fbx', 'asset': 'unchanged: queries and collision stay on the installed mother rock', 'materials': 'the two slots, material instances, textures and lights of the installed mother rock; new faces are in slot 0 (natural)', 'forcedLod': 'unchanged (%s); the candidate has one LOD' % row['forcedLod']},
        'rollback': 'remove visualAsset from row %s (it has none now)' % row['id'], 'independence': 'touches no other row; the gantry (MAIN618), C00 rocks and frozen packages are not involved'}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = sorted(os.path.relpath(os.path.join(dp, f), BLD).replace(os.sep, '/') for dp, _, fs in os.walk(BLD) for f in fs); assert not any('__pycache__' in f for f in files)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, *f.split('/'))), f) for f in files))
mt2 = datetime.datetime.fromtimestamp(os.path.getmtime(AR)).strftime('%Y-%m-%dT%H:%M:%S'); assert mt2 == EXPECT_MTIME, ('ArtRequests changed during packaging', mt2)
os.rename(BLD, DST); S = sha(os.path.join(DST, 'SHA256SUMS.txt')); print('PKG', rel(DST), 'files', len(files) + 1, 'SHA256SUMS', S)
H = {'schema': 'main619-handoff/1', 'task': 'MAIN619 ART-WORLD-14 mine-mouth upper rim: source diagnosis of the two fan-shaped spike clusters and one visual candidate of the mother rock', 'author': 'Claude', 'date': '2026-11-18',
     'contract': {'path': rel(CONP), 'sha256Prefix': '58c83366a55a'}, 'alsoFollowed': {'artRequestsSection': 'MAIN619 (read last at file time %s, with the shape reference note and the MAIN619 release receipt for the gantry); MAIN620 now on top: north wall handed to an engineering greybox, see README' % EXPECT_MTIME},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'deliver': {'package': rel(DST), 'sha256sums': S, 'files': len(files) + 1, 'fbx': {'path': 'fbx/SM_W14_MotherRock.fbx', 'sha256': rep['candidate']['sha256'], 'base': '5184fc03 (installed mother rock); only 11 geometry arrays differ'}, 'editableSource': 'source/ (q1_*, r2_build + r2_beds + beds.json, r3_check*, r4_*, r5_section, r6_package)', 'attempts': 'one version'},
     'diagnosis': 'geometric: the spikes are fans of long thin triangles of sheared grid quads (71 x 100 meridian grid; neighbouring profiles shifted by up to 12 stations at steps); they already show in uniform grey shaded by face normals without shadow; capture luma follows face-normal Lambert (r 0.844 left / 0.926 right), stored normals change nothing (0.854 / 0.930), cast shadow lowers it; no back faces, no stored normal more than 40 deg off its face',
     'repair': {'rejoined': rep['changedTriangles']['byKind']['rejoined']['count'], 'bedTriangles': rep['changedTriangles']['byKind']['bed']['count'], 'appended': CF['appendedTriangles']['count'], 'newVertices': rep['addedVertices']['count'], 'beds': [b['name'] for b in rep['beds']['blocks']]},
     'frames': {'before': 'views/rim_approach-far_before_720.png', 'after': 'views/rim_approach-far_after_720.png', 'crops': 'views/rim_crop-pair_3x.png', 'sliverPixels': {'left': [611, 37], 'right': [1848, 219]}, 'light': 'CPU design light, rock alone'},
     'outcome': 'fans removed in both clusters in the same-camera grey frame; the rock beds read only as thin dark lines (1-3 px) at 720p because the star stands nearly behind the camera; judgement left to the ordinary-client capture',
     'forEngineering': {'E619-01': 'import: 14336 triangles, 7171 vertices, two slots unchanged, one LOD', 'E619-02': 'collision stays the installed mesh; visual and collision differ by up to about 12 m at the rim, far from the lane; no ship sweep run', 'E619-03': 'UV0 seams of the box projection on the changed faces at 1080p', 'E619-04': 'left cluster lies on the north rim that MAIN620 hands to an engineering greybox', 'E619-05': 'not in the frames: gantry, facilities, environment rocks, ship, HUD, photo material, second light, game exposure', 'E619-06': 'beds read as thin lines only; give a target pose and pixel width if they must read more'},
     'backup': {'section': 'views/rim_section_upper-right.png', 'data': 'data/section-upper-right.json', 'bedThicknessM': [22, 22], 'setBackM': [5.4, 6.1, 9.9], 'distanceToApproachKeepClearM': 141.1},
     'notDone': ['no engine import, no GPU frame, no ship sweep', 'one version only', 'no material or texture work']}
HP = os.path.join(W14, 'handoff-main619-rim.json'); assert not os.path.exists(HP); json.dump(H, open(HP, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('HANDOFF', rel(HP))

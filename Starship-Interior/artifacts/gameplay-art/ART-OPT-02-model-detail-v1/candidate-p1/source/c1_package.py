# ART-OPT-02 candidate-p1 (Claude): freezes the candidate. Re-reads ArtRequests first (top must be MAIN380, which keeps OPT-02 as MAIN379
# granted it; the MAIN379 Claude permission must be unchanged), checks the MAIN379 review receipt, that proposal-p0 is still frozen, that
# data/checks.json and data/raycast.json passed for the current FBX and that the after stills are newer than it, then writes manifest.json
# (verification flags false) and SHA256SUMS.txt. If a newer MAIN appears: read it, then update this check.
# Usage: python c1_package.py <游戏 root> <candidate dir>
import sys, os, json, hashlib
ROOT, C = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); AR = os.path.join(UL, 'Docs', 'ArtRequests.md'); art = open(AR, encoding='utf-8').read()
heads = [l for l in art.splitlines() if l.startswith('## ')]
assert heads[0].startswith('## MAIN380') and heads[1].startswith('## MAIN379'), heads[:2]
top = art[art.index(heads[0]):art.index(heads[1])]; ask = art[art.index(heads[1]):art.index(heads[2])]
assert 'OPT-02已许可局部候选，见MAIN379及回执；两项不互相扩大' in top, 'MAIN380 changed: read it first'
for w in ('现在可以另目录candidate-p1制作OPT-02的C截面候选', '只替换part_01838左70–71、右68–69四面，并按顶点位置核对', '背宽3.7cm、朝驾驶员深1cm、倒角0.5cm、两端封口',
          '亮边未定位前不纳入范围', '原生导入由Codex负责，作者不覆盖工程/存档/冻结包，标记false'):
    assert w in ask, ('MAIN379 ask changed: read it first', w)
REV = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-OPT-02-struts-main379-review.json'); RV = json.load(open(REV, encoding='utf-8'))
assert RV['task'] == 'MAIN379' and RV['candidate']['directory'].endswith('candidate-p1') and RV['candidate']['maxTriangles'] >= 142 and RV['installed'] is False
PROP = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-OPT-02-model-detail-v1', 'proposal-p0')
assert sha(os.path.join(PROP, 'SHA256SUMS.txt')) == 'aa4146f515f4e51abcf3dd23970d3347628877ee744a4a2714c8d1f057fe3a28'
K = json.load(open(os.path.join(C, 'data', 'checks.json'), encoding='utf-8')); FBX = os.path.join(C, 'fbx', 'batch_010_part_01838.fbx')
assert K['pass'] and K['inputs']['candidate.fbx'] == sha(FBX) and K['inputs']['batch_010.fbx'] == sha(os.path.join(UL, 'SourceData', 'FBX', 'batch_010.fbx'))
RC = json.load(open(os.path.join(C, 'data', 'raycast.json'), encoding='utf-8')); assert RC['summary']['pass'] and RC['inputs']['candidate.fbx'] == sha(FBX)
AC = json.load(open(os.path.join(C, 'data', 'raycast-approvedC.json'), encoding='utf-8'))['summary']; byrow = {}   # approved C built as specified (evidence)
for sd, at, s_, b_, a_ in AC['objectChanges']:
    r_ = byrow.setdefault((sd, at), [0, 0])
    if b_ == 'part_01838' and a_ == 'part_02460': r_[0] += 1
    elif a_ == 'part_01838': r_[1] += 1
assert not AC['pass'] and len(byrow) == 6 and all(v[0] > 0 for v in byrow.values()); seam = [v[0] for v in byrow.values()]; outw = [v[1] for v in byrow.values()]
assert 'C1_RIM 1080 hide-02460 left' in open(os.path.join(C, 'logs', 'rim-native.log'), encoding='utf-8-sig').read()
for r in ('1080', '720'): assert os.path.getmtime(os.path.join(C, 'previews', 'seat_after_%s.png' % r)) > os.path.getmtime(FBX), r
assert 'C1_STILLS_OK' in open(os.path.join(C, 'logs', 'stills.log'), encoding='utf-8', errors='replace').read()
G = json.load(open(os.path.join(C, 'data', 'candidate-geometry.json'), encoding='utf-8')); E = K['E_newStruts']; Fi = K['F_interference']
k2460 = [k for k in Fi['newStruts'] if k.startswith('part_02460')][0]
MAN = {'item': 'OPT-02', 'stage': 'candidate-p1', 'permission': 'ArtRequests MAIN379 给Claude（先行制作许可）; MAIN380 top keeps it', 'artRequestsSha256': sha(AR),
       'review': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-OPT-02-struts-main379-review.json', 'sha256': sha(REV)},
       'proposal': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/proposal-p0', 'SHA256SUMS': 'aa4146f515f4e51abcf3dd23970d3347628877ee744a4a2714c8d1f057fe3a28', 'frozen': True},
       'replaces': {'sourceFbx': 'Starship-Unreal-Lab/SourceData/FBX/batch_010.fbx', 'sourceFbxSha256': K['inputs']['batch_010.fbx'], 'model': 'part_01838', 'sourceId': 'n01826',
                    'name': 'Kestrel/HullArmor/Finish_canopy_inner', 'nativeAsset': 'Content/Wayfarer/Meshes/batch_010_part_01838.uasset',
                    'nativeAssetSha256': RV['nativeAssets'][0]['sha256'] if RV['nativeAssets'][0]['id'] == 'part_01838' else None},
       'deliverable': {'fbx': 'fbx/batch_010_part_01838.fbx', 'sha256': sha(FBX), 'triangles': 142, 'maxTriangles': RV['candidate']['maxTriangles'], 'material': 'mat_0202',
                       'uvLayers': ['UVMap', 'SourceProjection'], 'units': 'UnitScaleFactor 100 (cm), raw FBX metres; UE = (x, -y, z) * 100, as batch_010',
                       'lcl': K['B_identity']['lcl'], 'collision': 'none (no UCX); visual part as before; cast shadow as the original component',
                       'editableSource': 'source/OPT02_C1_part_01838.blend'},
       'change': {'removedRawFaces': G['removedRawFaces'], 'keptTriangles': 102, 'newTriangles': 40,
                  'section_cm_u_alongEndEdge_v_towardPilot': G['section_cm'], 'approvedC_cm': G['approvedC_cm'],
                  'sectionChange': 'back kept at 4.5 cm on the original strip plane (its corners are the original strip corners), depth 1.0, sides drawn in '
                                   '(break at 0.5 cm, 3.3 wide; front 2.0); both ends capped',
                  'whyNotApprovedC': 'the original strip covers the cabin-side opening of the exterior mullion channel part_02460. The approved C built as '
                                     'specified (back 3.7 centred, depth 1.0, chamfer 0.5, front 2.7, capped, outward normals; scratch build, not delivered) '
                                     'and probed the same way (data/raycast-approvedC.json): along the inner edge of each strut %d-%d samples of 0.5 px per '
                                     'probed row turn from the strut into back-facing part_02460 faces (see-through with one-sided materials) = a new '
                                     'seam; its outer side wall covers %d-%d new samples per row (Codex: max outward shift 0.8374 px)' % (min(seam), max(seam), min(outw), max(outw))},
       'evidence': {'seatWidth_px': {res: {sd: [(r['width_old'], r['width_new']) for r in K['G_seatView'][res][sd]['rows']] for sd in ('left', 'right')} for res in ('1080', '720')},
                    'newlyCoveredPx_seat': {res: {sd: K['G_seatView'][res][sd]['newlyCovered'] for sd in ('left', 'right')} for res in ('1080', '720')},
                    'rayProbe': {'strutSamples': RC['summary']['strutHits']['after'], 'objectChanges': len(RC['summary']['objectChanges']),
                                 'strutHitsFacingAway': RC['summary']['strutHitsFacingAway']['after']},
                    'part02460EndTabs': {'touchingOnly': Fi['newStruts'][k2460]['touchingOnly'], 'crossing': Fi['newStruts'][k2460]['crossing'],
                                         'coplanarOverlap_mm2': Fi['newStruts'][k2460]['coplanarOverlap_mm2']},
                    'wholeStrutInfo': {sd: {'newlyCovered': K['G_fullLengthInfo']['struts'][sd]['newlyCovered'], 'along_0top_1bottom': K['G_fullLengthInfo']['struts'][sd]['newlyCoveredAlong_0top_1bottom'],
                                            'capFacesEye': K['G_fullLengthInfo']['struts'][sd]['capFacesEye']} for sd in ('left', 'right')},
                    'eyeOffsetMaxNewlyCoveredPx': max(max(v.values()) for v in K['G_eyeOffsetInfo']['newlyCoveredPx_bothStruts'].values()),
                    'approvedCProbe': {'file': 'data/raycast-approvedC.json', 'seamSamplesPerRow': [min(seam), max(seam)], 'outwardSamplesPerRow': [min(outw), max(outw)],
                                       'strutSamples': AC['strutHits']}},
       'notIncluded': 'the bright edge beside each strut = batch_013 part_02460 (Cockpit_n01815), located by Codex MAIN379; not deleted, hidden or re-materialled. '
                      'Native hide-02460 differences (logs/rim-native.log) and the scene probe put it on the side of each strut toward the frame centre '
                      '(left strut: upper right; right strut: upper left)',
       'forCodex': ['import as an isolated replacement of batch_010_part_01838 (winding, normals, UVs, one slot, no collision, cast shadow)',
                    'seat camera 720p / 1080p before / after: width not above baseline, no new cover, intersection or seam',
                    'full visible length, head turn, glass gap, top / bottom joints (top cap faces the eye when looking up), exterior view',
                    'section differs from the approved C numbers (see change.whyNotApprovedC)'],
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'checksPassed': True}
json.dump(MAN, open(os.path.join(C, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(dp, f), C).replace('\\', '/') for dp, _, fs in os.walk(C) for f in fs if f != 'SHA256SUMS.txt')
assert not [f for f in files if f.endswith(('.pyc', '.blend1'))], files
open(os.path.join(C, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(C, f)), f) for f in files))
print('C1_PACKAGE files', len(files) + 1, 'SHA256SUMS', sha(os.path.join(C, 'SHA256SUMS.txt'))); print('\n'.join(files))

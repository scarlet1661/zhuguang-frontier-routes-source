# ART-WORLD-13 candidate-rockc-p1 (Claude, MAIN579): freeze once - the UV0-only RockC FBX, the one 1K macro map, instance-recipe / bindings / identity / provenance,
# the build / Blender / render / metrics reports, the one 720p CPU approach pair and the read-only reuse map (backup). The MAIN578 photo maps, parent recipe and the
# ordinary capture are referenced by path / SHA, never copied.
# Usage: python c9_package.py <build dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
BD = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-rockc-material-main579.json'); CT = jl(CONP); MAIN = CT['main']; PKG = MAIN['outputPackage']; MATC = MAIN['material']
assert os.path.normcase(MAIN['outputSource']) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN579'])
REP = jl(os.path.join(BD, 'build-report.json')); CHK = jl(os.path.join(BD, 'check-blender.json')); RR = jl(os.path.join(BD, 'views', 'C9A-render-report.json')); RU = jl(os.path.join(BD, 'backup', 'reuse-scope.json')); INST = jl(os.path.join(BD, 'data', 'instance-recipe.json'))
assert REP['contract']['sha256'] == sha(CONP) == RU['contract']['sha256'] and CHK['allPass'] and all(REP['invariantArrays'].values()) and len(REP['protection']['recordsWithChangedBytes']) == 4
assert sha(os.path.join(BD, REP['fbx']['file'])) == REP['fbx']['sha256'] and sha(MAIN['source']['path']) == MAIN['source']['sha256']
for r_ in REP['references']: assert sha(os.path.join(GAME, *r_['path'].split('/'))) == r_['sha256'], r_['path']
MNAME = [k for k in REP['textures']][0]; assert sha(os.path.join(BD, 'textures', MNAME)) == REP['textures'][MNAME]['sha256'] and REP['textures'][MNAME]['size'] == [1024, 1024]
# ---- metrics on the visible pixels of belt_mine/005 (object mask rendered with the same camera), plus the ordinary capture those pixels correspond to
V = [x for x in jl(CT['views']['path'])['views'] if x['height'] == 720 and x.get('requiredCapture')][0]; assert sha(V['image']['path']) == V['image']['sha256']
rgb = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float); lum = lambda a: a @ np.array([0.299, 0.587, 0.114])
MK = np.asarray(Image.open(os.path.join(BD, 'views', 'C9A_near-exterior_mask.png')).convert('L')) > 127; ys, xs = np.where(MK); BOX = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
def stats(a):
    L = lum(a); c = a[..., 0] - a[..., 2]; x0, y0, x1, y1 = BOX; out = {'meanLuminance': round(float(L[MK].mean()), 1), 'redMinusBlueStd': round(float(c[MK].std()), 2)}
    for k, nm in ((8, 'localStd8'), (24, 'blockStd24')):
        loc, blk = [], []
        for y in range(y0, y1 - k + 1, k):
            for x in range(x0, x1 - k + 1, k):
                if MK[y:y + k, x:x + k].all(): loc.append(L[y:y + k, x:x + k].std()); blk.append(L[y:y + k, x:x + k].mean())
        out[nm] = round(float(np.mean(loc)) if nm == 'localStd8' else float(np.std(blk)), 2); out[nm + 'Blocks'] = len(loc)
    return out
MET = {'schema': 'c9-metrics/1', 'rule': 'pixels of the object mask of belt_mine/005 (same camera, occluders removed) in the 1280 x 720 frames; localStd8 = mean luminance std inside fully covered 8 px blocks (fine structure), blockStd24 = std of fully covered 24 px block means (broad regions incl. the sun terminator), redMinusBlueStd = spread of R - B (the blue-grey / beige band colours)',
       'maskPixels': int(MK.sum()), 'maskBox': BOX, 'cpuBefore': stats(rgb(os.path.join(BD, 'views', 'C9A_near-exterior_before.png'))), 'cpuAfter': stats(rgb(os.path.join(BD, 'views', 'C9A_near-exterior_after.png'))),
       'ordinaryCaptureSamePixels': dict(stats(rgb(V['image']['path'])), image={'path': rel(V['image']['path']), 'sha256': V['image']['sha256']}, note='MAIN578 accepted ordinary 720 capture (the state this task starts from); the CPU mask is applied to it, edges may differ by a pixel')}
MET['cpuToOrdinary'] = {'meanLuminanceFactor': round(MET['ordinaryCaptureSamePixels']['meanLuminance'] / MET['cpuBefore']['meanLuminance'], 3), 'note': 'CPU before vs the ordinary capture on the same pixels: the CPU preview reproduces the band layout and is a few percent brighter'}
MET['reading'] = 'mean luminance kept (no overall brightening); the band colour spread (R - B) drops; fine structure stays in the same range without a band grid. Numbers support, not replace, looking at the pair.'
MET['cpuCaveat'] = 'Cycles CPU preview with box-reduced mip stand-ins for the photo detail and a flat sky colour; not native / GPU evidence'
json.dump(MET, open(os.path.join(BD, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
if '--dry' in sys.argv: print('DRY', json.dumps({k: MET[k] for k in ('maskPixels', 'cpuBefore', 'cpuAfter', 'ordinaryCaptureSamePixels', 'cpuToOrdinary')}, ensure_ascii=False)); sys.exit(0)       # metrics only, nothing frozen
bind ={'schema': 'c9-bindings/1', 'instance': MAIN['instance'], 'componentTag': MAIN['componentTag'],
        'mesh': {'fbx': REP['fbx']['file'], 'sha256': REP['fbx']['sha256'], 'suggestedAsset': MAIN['suggestedAsset'], 'replacesForThisInstanceOnly': '%s (uasset %s) - the shared asset itself is not overwritten' % (MAIN['activeVisualAsset'], MAIN['native']['sha256'][:12]),
                 'import': 'import the existing normals (by-vertex, keep them), recompute MikkTSpace tangents from UV0 (or import the FBX ones), full precision UVs, keep the slot name, no collision / material creation; one LOD'},
        'slots': [{'index': 0, 'slotName': MAIN['geometry']['slots'][0] + ' (name kept)', 'material': INST['instance']}],
        'material': {'parent': MATC['parent'], 'scalarOverrides': INST['scalarOverrides'], 'scalarsKeptAtParentDefault': INST['scalarsKeptAtParentDefault'], 'fixedGraphConstants': INST['fixedGraphConstants'],
                     'textures': {'Macro': {'file': 'textures/' + MNAME, 'sha256': REP['textures'][MNAME]['sha256'], 'settings': 'linear (no sRGB), BC7 with alpha kept, clamp, 1024; mip chain about %.2f MiB' % INST['budget']['newTextureMipChainMiB_BC7']},
                                  'DetailBC / DetailN / DetailORM': 'the three installed MAIN578 photo textures, unchanged (parent defaults)'}},
        'recipe': 'data/instance-recipe.json', 'physicalScale': dict(INST['physicalScale'], uvMetresPerUnit=INST['uvMetresPerUnit']),
        'runtime': 'AWayfarerWorld::ConfigureMineRock568: select the new private mesh for id belt_mine/005 only; every other id keeps /Game/World428/Finish568/Meshes/<name>. The original query component and its collision stay; the visible component stays NoCollision with the original transform, shadow flag and forced LOD',
        'untouched': ['/Game/World428/Finish568/Meshes/SM_W04_Mine_RockC (still used by 14 environment instances)', 'MI_W13_RockMass', 'MI_W13_RockLoose', 'T_W13_BeltRock page', 'M_W14_RockTwoScale graph', 'MI_W14_RockPhoto (mother rock)', 'the three photo textures'],
        'rollback': 'ConfigureMineRock568 loads /Game/World428/Finish568/Meshes/SM_W04_Mine_RockC for belt_mine/005 again (MI_W13_RockMass); delete the RockC579 mesh, instance and macro texture. Nothing shared was changed, so nothing else needs restoring'}
json.dump(bind, open(os.path.join(BD, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ident = {'schema': 'c9-identity/1', 'source': REP['source'], 'candidate': REP['fbx'], 'allowedRecords': ['LayerElementUV[UV0].UV', 'LayerElementUV[UV0].UVIndex', 'LayerElementTangent[UV0].Tangents', 'LayerElementBinormal[UV0].Binormals'],
         'recordsWithChangedBytes': REP['protection']['recordsWithChangedBytes'], 'everyOtherRecordByteIdentical': {'value': True, 'recordsCompared': REP['protection']['recordCount'], 'rule': 'every FBX node of the candidate has the same name, child count and raw property bytes as the source, except the four records above; version and footer id equal'},
         'invariantArrays': REP['invariantArrays'], 'uv0': {k: REP['protection'][k] for k in ('uvInsideUnitSquare', 'minUvTriangleArea', 'tangentUnit', 'binormalUnit', 'tangentOrthogonalToNormalMaxAbsDot')},
         'changedFaces': REP['changedFaces'], 'addedTriangles': 0, 'blenderReadBack': CHK['checks'], 'engineeringTool': 'Tools/RockC579/check_scope.py applies the same record rule (not run by the author: it writes engineering evidence)'}
json.dump(ident, open(os.path.join(BD, 'identity.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
prov = {'schema': 'c9-provenance/1', 'references': REP['references'], 'copied': False,
        'reusedByPathAndSha': {'photos': INST['reusedPhotos'], 'parentRecipe': INST['parentRecipe'], 'uePort': INST['uePort'], 'ordinaryCapture': {'path': rel(V['image']['path']), 'sha256': V['image']['sha256']}},
        'photoOrigin': 'Poly Haven Rock Face 03 (CC0), processed once in MAIN578 candidate-material-rebuild-p0 (see its provenance.json); nothing photographic is added or re-processed here',
        'derived': {MNAME: 'procedural (no photo): 3D height / tone / groove fields of data/instance-recipe.json macroHeightField, evaluated on this rock'}}
json.dump(prov, open(os.path.join(BD, 'provenance.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_W04_Mine_RockC.fbx': os.path.join(BD, 'fbx', 'SM_W04_Mine_RockC.fbx'), 'textures/' + MNAME: os.path.join(BD, 'textures', MNAME), 'data/instance-recipe.json': os.path.join(BD, 'data', 'instance-recipe.json'),
         'bindings.json': os.path.join(BD, 'bindings.json'), 'identity.json': os.path.join(BD, 'identity.json'), 'provenance.json': os.path.join(BD, 'provenance.json'), 'reports/build-report.json': os.path.join(BD, 'build-report.json'),
         'reports/check-blender.json': os.path.join(BD, 'check-blender.json'), 'reports/render-report.json': os.path.join(BD, 'views', 'C9A-render-report.json'), 'reports/metrics.json': os.path.join(BD, 'metrics.json'), 'backup/reuse-scope.json': os.path.join(BD, 'backup', 'reuse-scope.json')}
for s in ('before', 'after'): files['views/C9A_near-exterior_%s_720.png' % s] = os.path.join(BD, 'views', 'C9A_near-exterior_%s.png' % s)
SRC = ['c9_build.py', 'c9_render.py', 'c9_mips.py', 'c9_check_bl.py', 'c9_reuse.py', 'c9_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'c9_README_rockc.md']
assert sorted(os.listdir(HERE)) == sorted(SRC), sorted(os.listdir(HERE))
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-13-belt-mine-rocks-v1/candidate-rockc-p1', 'task': 'MAIN579 (Claude): belt_mine/005 RockC - UV0 metric atlas + one private instance of the MAIN578 two-scale parent + one 1K macro map; read-only reuse map', 'versions': '1 of 2 used',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-13-belt-mine-rocks-v1/source-rockc-p1',
       'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'metrics': MET, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n =WF.freeze(PKG, files, man, os.path.join(HERE, 'c9_README_rockc.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)

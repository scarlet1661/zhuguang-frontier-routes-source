# ART-WORLD-13 candidate-rockmain-p1 (Claude, MAIN583): freeze once - the UV0-only RockMain FBX, the one 1K macro map, instance-recipe / bindings / identity / provenance,
# the build / Blender / render / metrics reports, the one 720p CPU approach pair and the read-only RockB visibility note (backup). The MAIN578 photo maps, parent recipe,
# the accepted RockC package and the ordinary captures are referenced by path / SHA, never copied.
# Usage: python m9_package.py <build dir> [--dry]
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF, k6_fbxio as F
BD = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-rockmain-material-main583.json'); CT = jl(CONP); MAIN = CT['main']; PKG = MAIN['outputPackage']; MATC = MAIN['material']; BK = CT['backup']
assert os.path.normcase(MAIN['outputSource']) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN583'])
REP = jl(os.path.join(BD, 'build-report.json')); CHK = jl(os.path.join(BD, 'check-blender.json')); RR = jl(os.path.join(BD, 'views', 'M9A-render-report.json')); RB = jl(os.path.join(BD, 'views', 'M9A-rockb-raycast.json')); INST = jl(os.path.join(BD, 'data', 'instance-recipe.json'))
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and all(REP['invariantArrays'].values()) and len(REP['protection']['recordsWithChangedBytes']) == 4
assert sha(os.path.join(BD, REP['fbx']['file'])) == REP['fbx']['sha256'] and sha(MAIN['source']['path']) == MAIN['source']['sha256'] and sha(BK['source']['path']) == BK['source']['sha256']
for r_ in REP['references']: assert sha(os.path.join(GAME, *r_['path'].split('/'))) == r_['sha256'], r_['path']
MNAME = [k for k in REP['textures']][0]; assert sha(os.path.join(BD, 'textures', MNAME)) == REP['textures'][MNAME]['sha256'] and REP['textures'][MNAME]['size'] == [1024, 1024]
RCP = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rockc-p1'); RCSUM = sha(os.path.join(RCP, 'SHA256SUMS.txt')); assert RCSUM.startswith('cdcb2ea0')
# ---- metrics on the pixels whose first hit is belt_mine/007 (ray-cast mask, same camera), plus the ordinary capture those pixels correspond to
VS = jl(CT['views']['path'])['views']; V = [x for x in VS if x['height'] == 720 and x.get('requiredCapture')][0]
for x in VS: assert sha(x['image']['path']) == x['image']['sha256'], x['image']['path']
rgb = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float); lum = lambda a: a @ np.array([0.299, 0.587, 0.114]); maskof = lambda p: np.asarray(Image.open(p).convert('L')) > 127
MK = maskof(os.path.join(BD, 'views', 'M9A_near-exterior_mask.png')); assert int(MK.sum()) == RR['targetFootprint']['visiblePixels']
def stats(a, mk):
    L = lum(a); c = a[..., 0] - a[..., 2]; ys, xs = np.where(mk); x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1; out = {'meanLuminance': round(float(L[mk].mean()), 1), 'redMinusBlueStd': round(float(c[mk].std()), 2)}
    for k, nm in ((8, 'localStd8'), (16, 'blockStd16')):
        loc, blk = [], []
        for y in range(y0, y1 - k + 1, k):
            for x in range(x0, x1 - k + 1, k):
                if mk[y:y + k, x:x + k].all(): loc.append(L[y:y + k, x:x + k].std()); blk.append(L[y:y + k, x:x + k].mean())
        out[nm] = (round(float(np.mean(loc)) if nm == 'localStd8' else float(np.std(blk)), 2) if loc else None); out[nm + 'Blocks'] = len(loc)
    return out
# whole-rock base colour (not a render): area-weighted mean linear luminance of the old T_W13 region vs the photo mean times the macro tone
s2l = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); WL = np.array([0.2126, 0.7152, 0.0722]); T13P = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'textures', 'T_W13_BeltRock_BC.png')
def old_albedo():
    bc = s2l(np.asarray(Image.open(T13P).convert('RGB')).astype(float) / 255); n = bc.shape[0]; rng = np.random.default_rng(1); ar = lambda nd: F.value(nd.props[0])
    g = [k for k in [x for x in F.read(MAIN['source']['path'])['top'] if x.name == 'Objects'][0].kids if k.name == 'Geometry'][0]
    Vv = ar(g.one('Vertices')).reshape(-1, 3); I = ar(g.one('PolygonVertexIndex')).copy(); I[2::3] = -I[2::3] - 1; T = Vv[I].reshape(-1, 3, 3); Aa = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    U = g.one('LayerElementUV'); uv = ar(U.one('UV')).reshape(-1, 2)[ar(U.one('UVIndex'))].reshape(-1, 3, 2); k = 64; r1, r2 = rng.random((len(T), k)), rng.random((len(T), k)); fl = r1 + r2 > 1; r1 = np.where(fl, 1 - r1, r1); r2 = np.where(fl, 1 - r2, r2)
    p = uv[:, None, 0] * (1 - r1 - r2)[..., None] + uv[:, None, 1] * r1[..., None] + uv[:, None, 2] * r2[..., None]; x = np.clip((p[..., 0] * n).astype(int), 0, n - 1); y = np.clip(((1 - p[..., 1]) * n).astype(int), 0, n - 1)
    return float(((bc[y, x].mean(1) * Aa[:, None]).sum(0) / Aa.sum()) @ WL)
PHL = float(s2l(np.asarray(Image.open(MATC['photos'][0]['path']).convert('RGB')).astype(float) / 255).reshape(-1, 3).mean(0) @ WL); MM = np.asarray(Image.open(os.path.join(BD, 'textures', MNAME)).convert('RGBA')).astype(float) / 255
MB = float(MM[..., 2][(np.abs(MM[..., :3] - 0.5).sum(-1) > 1e-3) | (MM[..., 3] > 0)].mean()); OLDL = old_albedo(); NEWL = PHL * (1 + 2 * (MB - 0.5))
MET = {'schema': 'm9-metrics/1', 'rule': 'pixels whose first hit is belt_mine/007 (ray-cast mask, same camera) in the 1280 x 720 frames; localStd8 = mean luminance std inside fully covered 8 px blocks, blockStd16 = std of fully covered 16 px block means, redMinusBlueStd = spread of R - B (the blue-grey / beige band colours)',
       'maskPixels': int(MK.sum()), 'footprint': {k: RR['targetFootprint'][k] for k in ('footprintPixels', 'visiblePixels', 'occluderPixels', 'visibleBox')}, 'visibleShareOfFrame': round(float(MK.sum()) / (1280 * 720), 5),
       'cpuBefore': stats(rgb(os.path.join(BD, 'views', 'M9A_near-exterior_before.png')), MK), 'cpuAfter': stats(rgb(os.path.join(BD, 'views', 'M9A_near-exterior_after.png')), MK),
       'ordinaryCaptureSamePixels': dict(stats(rgb(V['image']['path']), MK), image={'path': rel(V['image']['path']), 'sha256': V['image']['sha256']}, note='MAIN582 accepted ordinary 720 capture (the state this task starts from); the CPU mask is applied to it, edges may differ by a pixel')}
MET['cpuToOrdinary'] = {'meanLuminanceFactor': round(MET['ordinaryCaptureSamePixels']['meanLuminance'] / MET['cpuBefore']['meanLuminance'], 3), 'note': 'the CPU preview reproduces the band layout of the visible patch but lights it brighter than the game (the patch sits in softer light there); the before / after pair shares the CPU light, so only the relative change is used'}
MET['wholeRockBaseColour'] = {'oldAreaWeightedLinearLuminance': round(OLDL, 4), 'newPhotoMeanTimesMacroTone': round(NEWL, 4), 'ratioNewOverOld': round(NEWL / OLDL, 3), 'macroMeanB': round(MB, 3),
                              'note': 'not a render: mean base colour over the whole rock. The new base colour is lighter than the old page by this ratio while the rendered approach luminance is equal (the old material shades darker); the accepted RockC measures 1.12 the same way'}
MET['reading'] = 'visible patch: mean luminance kept (no overall brightening), the band colour spread (R - B) drops to about a third; the patch is %d px of the 720 frame, so the gain is local. Numbers support, not replace, looking at the pair.' % int(MK.sum())
MET['cpuCaveat'] = 'Cycles CPU preview with box-reduced mip stand-ins for the photo detail and a flat sky colour; not native / GPU evidence'
json.dump(MET, open(os.path.join(BD, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---- backup: RockB (belt_mine/006) visibility at the two supplied ordinary views, from the per-pixel first-hit ray casts + the supplied images at the visible pixels
rbv = {}
for key, r_ in RB['views'].items():
    img = [x for x in VS if x['height'] == 720 and x['state'] == r_['view']][0]['image']; mk = maskof(os.path.join(BD, 'views', 'M9A_rockb_%s_mask.png' % key)); assert int(mk.sum()) == r_['visiblePixels']
    e = {'view': r_['view'], 'image': {'path': rel(img['path']), 'sha256': img['sha256']}, 'imageNote': [x for x in VS if x['height'] == 720 and x['state'] == r_['view']][0].get('use', 'MAIN582 ordinary capture'),
         'footprintPixels720': r_['footprintPixels'], 'visiblePixels720': r_['visiblePixels'], 'visibleShareOfFootprint': round(r_['visiblePixels'] / max(r_['footprintPixels'], 1), 4), 'visibleShareOfFrame': round(r_['visiblePixels'] / (1280 * 720), 5),
         'estimatedVisiblePixels1080': int(round(r_['visiblePixels'] * 2.25)), 'visibleBox720': r_['visibleBox'], 'occluderPixels720': r_['occluderPixels']}
    if r_['visiblePixels']: e['ordinaryImageAtVisiblePixels'] = stats(rgb(img['path']), mk)
    rbv[key] = e
nb, bb = rbv['near-exterior'], rbv['berth-wide']
RBO = {'schema': 'm9-rockb-visibility/1', 'task': 'MAIN583 backup (read-only)', 'instance': BK['instance'], 'source': {'path': rel(BK['source']['path']), 'sha256': BK['source']['sha256']}, 'native': {'path': rel(BK['native']['path']), 'sha256': BK['native']['sha256']},
       'method': RB['method'] + '. The ordinary images are only read at the resulting pixels. Bounding boxes are not used as evidence.', 'views': rbv,
       'reading': {'approach': 'RockB is not visible: every one of its %d footprint pixels is covered by the mother rock.' % nb['footprintPixels720'],
                   'berth': 'Only %d of %d footprint pixels (%.1f %%, %.2f %% of the frame) show RockB: one thin sliver above the roof of a berth-side module, box %s. In the supplied capture that sliver reads as an even grey lens; no band is readable in it (R - B spread %.2f, against %.2f on the striped RockMain patch).' % (
                       bb['visiblePixels720'], bb['footprintPixels720'], 100 * bb['visibleShareOfFootprint'], 100 * bb['visibleShareOfFrame'], bb['visibleBox720'], bb.get('ordinaryImageAtVisiblePixels', {}).get('redMinusBlueStd', 0.0), MET['ordinaryCaptureSamePixels']['redMinusBlueStd']),
                   'occluders': 'approach: mother rock. berth: the berth-side modules and pad, worksite equipment, the north deck, the docked ship and the mother rock (pixel counts per object in views.berth-wide.occluderPixels720).'},
       'conclusion': 'No work proposed for RockB from these two ordinary views: nothing of it is seen on approach and the berth sliver is too small and too even for a material change to read. This says nothing about other camera positions.',
       'limits': ['CPU scene: installed meshes placed from the assembly data; the pad and ship are reference boxes / the reference hull, so their silhouettes can differ from the client by a few pixels', 'the berth image is the MAIN578 capture (RockB unchanged since), not a MAIN582 capture', 'two fixed poses only'],
       'flags': {'newResources': False, 'imageRendered': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
os.makedirs(os.path.join(BD, 'backup'), exist_ok=True); json.dump(RBO, open(os.path.join(BD, 'backup', 'rockb-visibility.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
if '--dry' in sys.argv: print('DRY', json.dumps({k: MET[k] for k in ('maskPixels', 'cpuBefore', 'cpuAfter', 'ordinaryCaptureSamePixels', 'cpuToOrdinary', 'wholeRockBaseColour')}, ensure_ascii=False)); print(json.dumps(RBO['reading'], ensure_ascii=False)); print(json.dumps(bb.get('ordinaryImageAtVisiblePixels'), ensure_ascii=False)); sys.exit(0)       # metrics / backup only, nothing frozen
bind = {'schema': 'm9-bindings/1', 'instance': MAIN['instance'], 'componentTag': MAIN['componentTag'],
        'mesh': {'fbx': REP['fbx']['file'], 'sha256': REP['fbx']['sha256'], 'suggestedAsset': MAIN['suggestedAsset'], 'replacesForThisInstanceOnly': '%s (uasset %s) - the shared asset itself is not overwritten' % (MAIN['activeVisualAsset'], MAIN['native']['sha256'][:12]),
                 'import': 'import the existing normals (per corner, keep them), recompute MikkTSpace tangents from UV0 (or import the FBX ones), full precision UVs, keep the slot name, no collision / material creation; one LOD'},
        'slots': [{'index': 0, 'slotName': MAIN['geometry']['slots'][0] + ' (name kept)', 'material': INST['instance']}],
        'material': {'parent': MATC['parent'], 'scalarOverrides': INST['scalarOverrides'], 'scalarsKeptAtParentDefault': INST['scalarsKeptAtParentDefault'], 'fixedGraphConstants': INST['fixedGraphConstants'],
                     'textures': {'Macro': {'file': 'textures/' + MNAME, 'sha256': REP['textures'][MNAME]['sha256'], 'settings': 'linear (no sRGB), BC7 with alpha kept, clamp, 1024; mip chain about %.2f MiB' % INST['budget']['newTextureMipChainMiB_BC7']},
                                  'DetailBC / DetailN / DetailORM': 'the three installed MAIN578 photo textures, unchanged (parent defaults)'}},
        'recipe': 'data/instance-recipe.json', 'physicalScale': dict(INST['physicalScale'], uvMetresPerUnit=INST['uvMetresPerUnit']),
        'runtime': 'AWayfarerWorld::ConfigureMineRock568: select the new private mesh for id %s only (as already done for belt_mine/005); every other id keeps its current mesh. The original query component and its collision stay; the visible component stays NoCollision with the original transform, shadow flag and forced LOD' % MAIN['instance'],
        'untouched': ['/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain (still used by 8 environment instances)', 'MI_W13_RockMass', 'MI_W13_RockLoose', 'T_W13_BeltRock page', 'M_W14_RockTwoScale graph', 'MI_W14_RockPhoto (mother rock)', 'the RockC579 mesh / instance / macro', 'the three photo textures'],
        'rollback': 'ConfigureMineRock568 loads /Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain for %s again (MI_W13_RockMass); delete the RockMain583 mesh, instance and macro texture. Nothing shared was changed, so nothing else needs restoring' % MAIN['instance']}
json.dump(bind, open(os.path.join(BD, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ident = {'schema': 'm9-identity/1', 'source': REP['source'], 'candidate': REP['fbx'], 'allowedRecords': ['LayerElementUV[UV0].UV', 'LayerElementUV[UV0].UVIndex', 'LayerElementTangent[UV0].Tangents', 'LayerElementBinormal[UV0].Binormals'],
         'recordsWithChangedBytes': REP['protection']['recordsWithChangedBytes'], 'everyOtherRecordByteIdentical': {'value': True, 'recordsCompared': REP['protection']['recordCount'], 'rule': 'every FBX node of the candidate has the same name, child count and raw property bytes as the source, except the four records above; version and footer id equal'},
         'invariantArrays': REP['invariantArrays'], 'uv0': {k: REP['protection'][k] for k in ('uvInsideUnitSquare', 'minUvTriangleArea', 'tangentUnit', 'binormalUnit', 'tangentOrthogonalToNormalMaxAbsDot')},
         'changedFaces': REP['changedFaces'], 'addedTriangles': 0, 'blenderReadBack': CHK['checks'], 'engineeringTool': 'the MAIN579 record rule (Tools/RockC579/check_scope.py) applies unchanged; not run by the author because it writes engineering evidence'}
json.dump(ident, open(os.path.join(BD, 'identity.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
prov = {'schema': 'm9-provenance/1', 'references': REP['references'], 'copied': False,
        'reusedByPathAndSha': {'photos': INST['reusedPhotos'], 'parentRecipe': INST['parentRecipe'], 'uePort': INST['uePort'], 'ordinaryCaptures': [{'state': x['state'], 'height': x['height'], 'path': rel(x['image']['path']), 'sha256': x['image']['sha256']} for x in VS if x['height'] == 720],
                               'acceptedRockCPackage': {'path': rel(os.path.join(RCP, 'SHA256SUMS.txt')), 'sha256': RCSUM, 'use': 'CPU scene only (both states)'}, 'rockBSource': {'path': rel(BK['source']['path']), 'sha256': BK['source']['sha256'], 'use': 'backup ray casts only'}},
        'photoOrigin': 'Poly Haven Rock Face 03 (CC0), processed once in MAIN578 candidate-material-rebuild-p0 (see its provenance.json); nothing photographic is added or re-processed here',
        'derived': {MNAME: 'procedural (no photo): 3D height / tone / groove fields of data/instance-recipe.json macroHeightField, evaluated on this rock'}}
json.dump(prov, open(os.path.join(BD, 'provenance.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
FBXN = os.path.basename(REP['fbx']['file'])
files = {'fbx/' + FBXN: os.path.join(BD, 'fbx', FBXN), 'textures/' + MNAME: os.path.join(BD, 'textures', MNAME), 'data/instance-recipe.json': os.path.join(BD, 'data', 'instance-recipe.json'),
         'bindings.json': os.path.join(BD, 'bindings.json'), 'identity.json': os.path.join(BD, 'identity.json'), 'provenance.json': os.path.join(BD, 'provenance.json'), 'reports/build-report.json': os.path.join(BD, 'build-report.json'),
         'reports/check-blender.json': os.path.join(BD, 'check-blender.json'), 'reports/render-report.json': os.path.join(BD, 'views', 'M9A-render-report.json'), 'reports/rockb-raycast.json': os.path.join(BD, 'views', 'M9A-rockb-raycast.json'),
         'reports/metrics.json': os.path.join(BD, 'metrics.json'), 'backup/rockb-visibility.json': os.path.join(BD, 'backup', 'rockb-visibility.json')}
for s in ('before', 'after'): files['views/M9A_near-exterior_%s_720.png' % s] = os.path.join(BD, 'views', 'M9A_near-exterior_%s.png' % s)
SRC = ['m9_build.py', 'm9_render.py', 'm9_mips.py', 'm9_check_bl.py', 'm9_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'm9_README_rockmain.md']
assert sorted(os.listdir(HERE)) == sorted(SRC), sorted(os.listdir(HERE))
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-13-belt-mine-rocks-v1/candidate-rockmain-p1', 'task': 'MAIN583 (Claude): belt_mine/007 RockMain - UV0 metric atlas + one private instance of the MAIN578 two-scale parent + one 1K macro map; read-only RockB visibility note', 'versions': '1 of 2 used',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-13-belt-mine-rocks-v1/source-rockmain-p1',
       'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'metrics': MET, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'm9_README_rockmain.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)

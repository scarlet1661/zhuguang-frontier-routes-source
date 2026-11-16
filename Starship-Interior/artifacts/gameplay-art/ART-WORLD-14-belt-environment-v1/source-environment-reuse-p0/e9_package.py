# ART-WORLD-14 candidate-environment-reuse-p0 (Claude, MAIN585): freeze once - the 22-instance binding table, its check report, the one 720p CPU approach pair with its
# render / ray-cast / metrics reports and the read-only visibility note for the 39 remaining RockB / Boulder instances (backup). No mesh, texture or other asset is in the
# package: the accepted RockC / RockMain packages, the MAIN578 photo maps and the ordinary capture are referenced by path / SHA only.
# Usage: python e9_package.py <build dir> [--dry]
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
BD = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-environment-material-reuse-main585.json'); CT = jl(CONP); PKG = os.path.join(CT['authorRoot'], CT['outputDirectory'])
assert os.path.normcase(os.path.join(CT['authorRoot'], CT['sourceDirectory'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN585'])
BIND = jl(os.path.join(BD, 'data', 'reuse-bindings.json')); CHK = jl(os.path.join(BD, 'reports', 'check.json')); RR = jl(os.path.join(BD, 'views', 'E9A-render-report.json')); RC = jl(os.path.join(BD, 'views', 'E9A-environment-raycast.json'))
assert CHK['contract']['sha256'] == sha(CONP) and CHK['allPass'] and sorted(BIND) == ['instances', 'task'] and BIND['task'] == 'MAIN585' and len(BIND['instances']) == 22
assert all(sorted(r) == ['DetailTiling', 'SecondTiling', 'id', 'material', 'mesh', 'rollback', 'visualAsset'] and sorted(r['rollback']) == ['material', 'visualAsset'] for r in BIND['instances'])
for k in ('inputs', 'views', 'baselineReview'): assert sha(CT[k]['path']) == CT[k]['sha256'] == CHK['inputs'][k]['sha256'], k
V = [x for x in jl(CT['views']['path'])['views'] if x['height'] == 720][0]; assert sha(V['image']['path']) == V['image']['sha256']
IDM = np.load(os.path.join(BD, 'views', 'E9A_near-exterior_idmap.npy')); INST = {r['id']: r for r in RC['instances']}; assert len(INST) == 61 and sum(r['bound'] for r in INST.values()) == 22
rgb = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float); lum = lambda a: a @ np.array([0.299, 0.587, 0.114])
BEF, AFT, CAP = rgb(os.path.join(BD, 'views', 'E9A_near-exterior_before.png')), rgb(os.path.join(BD, 'views', 'E9A_near-exterior_after.png')), rgb(V['image']['path'])
def st(a, mk): return {'pixels': int(mk.sum()), 'meanLuminance': round(float(lum(a)[mk].mean()), 1), 'luminanceStd': round(float(lum(a)[mk].std()), 1), 'redMinusBlueStd': round(float((a[..., 0] - a[..., 2])[mk].std()), 2)} if mk.sum() else {'pixels': 0}
HUD = np.zeros(IDM.shape, bool); HUD[0:60, 0:300] = True                                 # the F1 / F2 / F3 tab row of the client covers this part of the frame in the ordinary capture
bound = [r for r in RC['instances'] if r['bound']]; TM = np.zeros(IDM.shape, bool); perb = []
for r in bound:
    e = {k: r[k] for k in ('id', 'mesh', 'layer', 'scale', 'distanceM', 'pixelsPerMetre720', 'footprintPixels', 'visiblePixels', 'visibleBox', 'occluderPixels')}
    e['state'] = 'visible' if r['visiblePixels'] else ('in frame but fully covered' if r['footprintPixels'] else 'outside the frame')
    if r['visiblePixels']:
        mk = IDM == r['idIndex']; TM |= mk; lit = mk & (lum(BEF) > 70) & (lum(AFT) > 70); sh = mk & (lum(BEF) < 45) & (lum(AFT) < 45)
        e['cpu'] = {'all': {'before': st(BEF, mk), 'after': st(AFT, mk)}, 'sunlit (luminance > 70 in both)': {'before': st(BEF, lit), 'after': st(AFT, lit)}, 'shadow (luminance < 45 in both)': {'before': st(BEF, sh), 'after': st(AFT, sh)}}
        e['ordinaryCaptureSamePixels'] = {'sunlit, right of the tab row': st(CAP, lit & ~HUD), 'note': 'part of this rock lies under the F1 / F2 / F3 tab row in the client frame; only the %d sunlit pixels right of it are compared' % int((lit & ~HUD).sum())}
        e['cpuToOrdinarySunlitFactor'] = round(e['ordinaryCaptureSamePixels']['sunlit, right of the tab row']['meanLuminance'] / st(BEF, lit & ~HUD)['meanLuminance'], 2) if (lit & ~HUD).sum() else None
    perb.append(e)
vis = [e for e in perb if e['visiblePixels']]; other = ~TM; dl = np.abs(lum(AFT) - lum(BEF))
MET = {'schema': 'e9-metrics/1', 'view': RC['view'], 'size': RC['size'],
       'rule': 'pixels whose first hit is the instance (full-frame ray-cast id map, same camera) in the 1280 x 720 CPU frames; redMinusBlueStd = spread of R - B (the blue-grey / beige band colours); sunlit / shadow split by CPU luminance so the terminator does not mask the band change',
       'boundInstances': {'total': len(bound), 'visible': [e['id'] for e in vis], 'inFrameButCovered': [e['id'] for e in perb if e['state'] == 'in frame but fully covered'], 'outsideFrame': [e['id'] for e in perb if e['state'] == 'outside the frame'],
                          'visiblePixelsTotal': int(TM.sum()), 'visibleShareOfFrame': round(float(TM.sum()) / IDM.size, 5)},
       'perBoundInstance': perb,
       'restOfFrame': {'meanAbsLuminanceDifference': round(float(dl[other].mean()), 2), 'insideBoundPixels': round(float(dl[TM].mean()), 2) if TM.sum() else None, 'note': 'pixels not showing a bound instance differ only by render noise / denoising between the two states'},
       'reading': 'This pair shows %d of the 22 bound instances (%s, %d px = %.2f %% of the frame). On its sunlit part the band colour spread drops and the mean luminance stays; the other %d instances are outside the frame or covered here, so the pair does not show them.' % (
           len(vis), ', '.join(e['id'] for e in vis), int(TM.sum()), 100 * TM.sum() / IDM.size, len(bound) - len(vis)),
       'cpuCaveat': 'Cycles CPU preview with box-reduced mip stand-ins for the photo detail and a flat sky colour; the CPU lights the visible rock about twice as bright as the client does, so the band contrast removed in the game is smaller than in this pair; not native / GPU evidence'}
os.makedirs(os.path.join(BD, 'reports'), exist_ok=True); json.dump(MET, open(os.path.join(BD, 'reports', 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---- backup: the 39 remaining RockB / Boulder environment instances at the same view (site belt_mine/006 excluded: closed in MAIN583)
rest = []
for r in RC['instances']:
    if r['bound']: continue
    e = {k: r[k] for k in ('id', 'mesh', 'layer', 'scale', 'distanceM', 'footprintPixels', 'visiblePixels', 'visibleBox', 'occluderPixels')}; e['state'] = 'visible' if r['visiblePixels'] else ('in frame but fully covered' if r['footprintPixels'] else 'outside the frame')
    e['visibleShareOfFrame'] = round(r['visiblePixels'] / IDM.size, 5); e['estimatedVisiblePixels1080'] = int(round(r['visiblePixels'] * 2.25))
    if r['visiblePixels'] >= 100: mk = IDM == r['idIndex']; e['ordinaryCaptureAtVisiblePixels'] = st(CAP, mk & ~HUD); e['underTabRowPixels'] = int((mk & HUD).sum())
    rest.append(e)
rv = sorted((e for e in rest if e['visiblePixels']), key=lambda e: -e['visiblePixels']); assert len(rest) == 39
BKO = {'schema': 'e9-remaining-visibility/1', 'task': 'MAIN585 backup (read-only)', 'view': RC['view'], 'image': {'path': rel(V['image']['path']), 'sha256': V['image']['sha256']}, 'scope': 'the 39 RockB / Boulder instances of environment571; site belt_mine/006 excluded',
       'method': RC['method'] + '. The ordinary capture is only read at the resulting pixels. Bounding boxes are not used as evidence.',
       'summary': {'instances': len(rest), 'byMesh': {m: sum(1 for e in rest if e['mesh'] == m) for m in ('RockB', 'Boulder')}, 'visible': [{'id': e['id'], 'mesh': e['mesh'], 'visiblePixels720': e['visiblePixels'], 'visibleBox': e['visibleBox']} for e in rv],
                   'inFrameButCovered': [e['id'] for e in rest if e['state'] == 'in frame but fully covered'], 'outsideFrame': sum(1 for e in rest if e['state'] == 'outside the frame'), 'visiblePixelsTotal': sum(e['visiblePixels'] for e in rest),
                   'visibleShareOfFrame': round(sum(e['visiblePixels'] for e in rest) / IDM.size, 5)},
       'reading': ['%s %s: %d px (%.2f %% of the frame) at the top edge, box %s; its old bands are readable in the capture (R - B spread %.2f).' % (e['id'], e['mesh'], e['visiblePixels'], 100 * e['visibleShareOfFrame'], e['visibleBox'], e['ordinaryCaptureAtVisiblePixels']['redMinusBlueStd'])
                   if e['visiblePixels'] >= 1000 else '%s %s: %d px, a small blob at the top edge%s.' % (e['id'], e['mesh'], e['visiblePixels'], ' (%d px under the tab row)' % e.get('underTabRowPixels', 0) if e.get('underTabRowPixels') else '') for e in rv],
       'conclusion': 'At this ordinary approach view %d of the 39 remaining instances show at all, together %d px (%.2f %% of the frame), all at the top edge. Only the RockB %s is large enough for its bands to read. A RockB or Boulder change needs what RockC / RockMain already have: one UV-only mesh and one <= 1024 macro map per mesh type (none exists for these two types), so it is new production, not reuse. From this view alone the value is low; no work is proposed here, and the choice stays with the next real capture.' % (
           len(rv), sum(e['visiblePixels'] for e in rest), 100 * sum(e['visiblePixels'] for e in rest) / IDM.size, ', '.join(e['id'] for e in rv if e['mesh'] == 'RockB' and e['visiblePixels'] >= 1000) or '(none)'),
       'limits': ['one fixed pose; other approach angles or closer passes are not covered', 'CPU scene: installed meshes placed from the layout data; the ship is the reference hull, so silhouettes can differ from the client by a few pixels', 'the client tab row covers part of the top-left of the frame'],
       'instances': rest, 'flags': {'newResources': False, 'imageRendered': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
os.makedirs(os.path.join(BD, 'backup'), exist_ok=True); json.dump(BKO, open(os.path.join(BD, 'backup', 'remaining-environment-visibility.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
if '--dry' in sys.argv:
    print('DRY', json.dumps(MET['boundInstances'], ensure_ascii=False)); print(json.dumps([{k: e[k] for k in ('id', 'cpu', 'ordinaryCaptureSamePixels', 'cpuToOrdinarySunlitFactor', 'occluderPixels')} for e in vis], ensure_ascii=False)); print(json.dumps(MET['restOfFrame'], ensure_ascii=False))
    print(json.dumps(BKO['summary'], ensure_ascii=False)); print(json.dumps(BKO['reading'], ensure_ascii=False)); print(BKO['conclusion']); sys.exit(0)                    # reports only, nothing frozen
files = {'data/reuse-bindings.json': os.path.join(BD, 'data', 'reuse-bindings.json'), 'reports/check.json': os.path.join(BD, 'reports', 'check.json'), 'reports/metrics.json': os.path.join(BD, 'reports', 'metrics.json'),
         'reports/render-report.json': os.path.join(BD, 'views', 'E9A-render-report.json'), 'reports/environment-raycast.json': os.path.join(BD, 'views', 'E9A-environment-raycast.json'),
         'backup/remaining-environment-visibility.json': os.path.join(BD, 'backup', 'remaining-environment-visibility.json')}
for s in ('before', 'after'): files['views/E9A_near-exterior_%s_720.png' % s] = os.path.join(BD, 'views', 'E9A_near-exterior_%s.png' % s)
SRC = ['e9_bindings.py', 'e9_render.py', 'e9_mips.py', 'e9_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'e9_README_environment_reuse.md']
assert sorted(os.listdir(HERE)) == sorted(SRC), sorted(os.listdir(HERE))
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-environment-reuse-p0', 'task': 'MAIN585 (Claude): binding table that reuses the accepted RockC / RockMain private looks on 22 environment instances + one CPU approach pair; read-only visibility of the 39 remaining instances', 'attempts': '1 of 2 used',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-environment-reuse-p0',
       'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'newMeshes': 0, 'newTextures': 0, 'addedTriangles': 0, 'boundInstances': MET['boundInstances'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'e9_README_environment_reuse.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)

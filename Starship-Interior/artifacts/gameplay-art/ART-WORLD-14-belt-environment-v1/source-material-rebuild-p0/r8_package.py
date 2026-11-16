# ART-WORLD-14 candidate-material-rebuild-p0 (Claude, MAIN578): freeze once - the UV0-only FBX, the four textures, material-recipe / bindings / identity / provenance,
# the build / Blender / render / metrics reports, the two 720p CPU pairs and the read-only scale audit (backup). The photo originals are referenced by path / SHA, never copied.
# Usage: python r8_package.py <build dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
BD = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-rock-material-main578.json'); CT = jl(CONP); MAIN = CT['main']; PKG = MAIN['candidateDir']
assert os.path.normcase(MAIN['sourceDir']) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN578'])
REP = jl(os.path.join(BD, 'build-report.json')); CHK = jl(os.path.join(BD, 'check-blender.json')); RR = jl(os.path.join(BD, 'views', 'R8A-render-report.json')); SA = jl(os.path.join(BD, 'backup', 'scale-audit.json')); BASE = jl(CT['geometry']['path'])
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and all(v for v in REP['protection'].values() if isinstance(v, bool)) and all(REP['invariantNodes'].values())
assert REP['protection']['cutCornerUV0SHA256'] == BASE['protectedCutCornerUV0SHA256'] and sha(os.path.join(BD, REP['fbx']['file'])) == REP['fbx']['sha256']
# ---- metrics: rock-only regions of the CPU frames (mean luminance, 8 px local std, 32 px block std)
REG = {'near-exterior': {'left rock': (250, 300, 440, 600), 'right rock': (800, 250, 1150, 600), 'lower rock': (300, 600, 1100, 690)}, 'berth-wide': {'north rock wall': (560, 70, 1000, 210)}}
def stats(X):
    def blk(k, f): h, w = (X.shape[0] // k) * k, (X.shape[1] // k) * k; Y = X[:h, :w].reshape(h // k, k, w // k, k); return float(f(Y))
    return {'mean': round(float(X.mean()), 1), 'localStd8': round(blk(8, lambda Y: Y.std(axis=(1, 3)).mean()), 2), 'blockStd32': round(blk(32, lambda Y: Y.mean(axis=(1, 3)).std()), 2)}
MET = {'schema': 'r8-metrics/1', 'rule': 'luminance (PIL L) inside rock-only rectangles of the 720 CPU frames; localStd8 = mean std inside 8 px blocks (fine structure), blockStd32 = std of 32 px block means (broad regions)', 'views': {}}
for v, regs in REG.items():
    a = np.asarray(Image.open(os.path.join(BD, 'views', 'R8A_%s_before.png' % v)).convert('L')).astype(float); b = np.asarray(Image.open(os.path.join(BD, 'views', 'R8A_%s_after.png' % v)).convert('L')).astype(float)
    MET['views'][v] = {k: {'rectPx': list(r), 'before': stats(a[r[1]:r[3], r[0]:r[2]]), 'after': stats(b[r[1]:r[3], r[0]:r[2]])} for k, r in regs.items()}
MET['reading'] = 'mean luminance kept within ~4 % (no brightness trick); fine-structure std up 30-75 %; broad block std about the same - the gain is in regions / scarps / grain, not in overall contrast or exposure'
MET['cpuCaveat'] = 'the CPU before shows the installed T_W13 page with stronger crumpled facet shading than the r11 ordinary capture (lighting / AO differ); the photo detail uses box-reduced mip stand-ins per view (r8_mips.py); not native / GPU evidence'
json.dump(MET, open(os.path.join(BD, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
RC = jl(os.path.join(BD, 'data', 'material-recipe.json'))
bind = {'schema': 'r8-bindings/1', 'asset': MAIN['assetId'], 'mesh': {'fbx': REP['fbx']['file'], 'sha256': REP['fbx']['sha256'], 'replaces': '/Game/World428/Foundation574/Meshes/SM_W14_MotherRock (uasset %s)' % [s['sha256'] for s in CT['sources'] if s['path'].endswith('SM_W14_MotherRock.uasset')][0][:12],
        'import': 'Import Normals (keep the source normals), import tangents or recompute MikkTSpace from UV0; no material / collision creation; isolated path suggested /Game/World428/RockMaterial578/'},
        'slots': [{'index': 0, 'slotName': 'MI_W13_RockMass (name kept)', 'material': 'MI_W14_RockPhoto (private instance of the private parent M_W14_RockTwoScale, built natively by engineering from data/material-recipe.json)'},
                  {'index': 1, 'slotName': 'MI_W11_CutFace', 'material': '/Game/World428/Finish563/MI_W11_CutFace (shared, unchanged)'}],
        'textures': {'T_W14_RockMacro_M': {'file': 'textures/T_W14_RockMacro_M.png', 'settings': 'linear (no sRGB), BC7 with alpha kept, clamp, 1024 (uncompressed RGBA8 would exceed the ~12 MiB budget; per engineering N578-02)'}, 'T_W14_RockPhoto_BC': {'file': 'textures/T_W14_RockPhoto_BC.png', 'settings': 'sRGB / Default BC1, wrap, 2048'},
                     'T_W14_RockPhoto_N': {'file': 'textures/T_W14_RockPhoto_N.png', 'settings': 'Normal BC5, DirectX (no green flip), wrap, 2048'}, 'T_W14_RockPhoto_ORM': {'file': 'textures/T_W14_RockPhoto_ORM.png', 'settings': 'Masks linear BC1, wrap, 2048 (R AO, G roughness, B metal 0)'}},
        'recipe': 'data/material-recipe.json',
        'ueCoordinatePort': {'note': 'the recipe is written in the author (Blender, UV v up, DirectX maps) frame; engineering N578-02 normal-convention.json gives the UE port: UE UV = (u, 1 - v), normal samples already decoded, macro RG needs 2*RG - 1, secondary XY rotated by +theta in UE; FlipGreenChannel stays false',
                             'path': 'Starship-Unreal-Lab/Automation/Evidence/RockMaterial578/normal-convention.json', 'sha256': sha(os.path.join(LAB, 'Automation', 'Evidence', 'RockMaterial578', 'normal-convention.json'))},
        'physicalScale': {'uvMetresPerUnit': RC['uvMetresPerUnit'], 'macroMetresPerTexel': REP['uv0']['macroMetresPerTexel'], 'detailPeriodM': REP['uv0']['detailPeriodM'], 'secondPeriodM': REP['uv0']['secondPeriodM'], 'photoWidthMetres': REP['photoWidthMetres']},
        'rollback': 'point belt_mine/foundation574/rock00 back to /Game/World428/Foundation574/Meshes/SM_W14_MotherRock with MI_W13_RockMass / MI_W11_CutFace (both shared, untouched); delete the RockMaterial578 assets'}
json.dump(bind, open(os.path.join(BD, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
ident = {'schema': 'r8-identity/1', 'source': REP['source'], 'candidate': REP['fbx'], 'changedArraysOnly': REP['changedArrays'], 'arrays': REP['arrays'],
         'changedFaces': {'rule': 'every natural slot-0 triangle (UV0 + its UV0 tangent / binormal corners); no other face changes', 'count': REP['changedFaces']['natural slot 0'], 'cutFacesUnchanged': REP['changedFaces']['cut slot 1']},
         'protection': REP['protection'], 'baselineProtectedCutCornerUV0SHA256': BASE['protectedCutCornerUV0SHA256'], 'invariantNodesMatchBaseline': REP['invariantNodes'], 'blenderReadBack': CHK['checks']}
json.dump(ident, open(os.path.join(BD, 'identity.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
PH = jl(CT['photoSource']['path'])
prov = {'schema': 'r8-provenance/1', 'photo': {'asset': PH['asset'], 'sourcePage': PH['sourcePage'], 'license': PH['license'], 'licensePage': PH['licensePage'], 'authors': PH['authors'], 'widthMetres': PH['widthMetres'],
        'maps': {k: {'path': rel(m['path']), 'sha256': m['sha256']} for k, m in PH['maps'].items()}, 'copied': False, 'sourceJson': {'path': rel(CT['photoSource']['path']), 'sha256': CT['photoSource']['sha256']}},
        'derived': {'T_W14_RockPhoto_BC': 'from Diffuse: lichen specks replaced by their 8 px surroundings, chroma x0.35 to neutral dry grey-brown, tile-scale photo shading flattened, mean = installed T_W13 target', 'T_W14_RockPhoto_N': 'from nor_dx: renormalised, DirectX kept',
                    'T_W14_RockPhoto_ORM': 'from arm: R AO, G roughness, B 0', 'T_W14_RockMacro_M': 'procedural (no photo): 3D height / tone / groove fields, see material-recipe.json macroHeightField'},
        'context': {'path': rel(CT['references']['path']), 'sha256': CT['references']['sha256'], 'note': 'NASA text is context only; no NASA image used'}}
json.dump(prov, open(os.path.join(BD, 'provenance.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_W14_MotherRock.fbx': os.path.join(BD, 'fbx', 'SM_W14_MotherRock.fbx'), 'data/material-recipe.json': os.path.join(BD, 'data', 'material-recipe.json'), 'bindings.json': os.path.join(BD, 'bindings.json'),
         'identity.json': os.path.join(BD, 'identity.json'), 'provenance.json': os.path.join(BD, 'provenance.json'), 'reports/build-report.json': os.path.join(BD, 'build-report.json'), 'reports/check-blender.json': os.path.join(BD, 'check-blender.json'),
         'reports/render-report.json': os.path.join(BD, 'views', 'R8A-render-report.json'), 'reports/metrics.json': os.path.join(BD, 'metrics.json'), 'backup/scale-audit.json': os.path.join(BD, 'backup', 'scale-audit.json')}
for t in ('T_W14_RockMacro_M', 'T_W14_RockPhoto_BC', 'T_W14_RockPhoto_N', 'T_W14_RockPhoto_ORM'): files['textures/%s.png' % t] = os.path.join(BD, 'textures', t + '.png')
for v in ('near-exterior', 'berth-wide'):
    for s in ('before', 'after'): files['views/R8A_%s_%s_720.png' % (v, s)] = os.path.join(BD, 'views', 'R8A_%s_%s.png' % (v, s))
SRC = ['r8_build.py', 'r8_render.py', 'r8_mips.py', 'r8_check_bl.py', 'r8_scale.py', 'r8_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'r8_README_material_rebuild.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0', 'task': 'MAIN578 (Claude): measured-photo rock material, version 1 of 2 + read-only scale audit', 'versions': '1 of 2 used', 'artRequestsTop': TOP,
       'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'metrics': MET, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'r8_README_material_rebuild.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)

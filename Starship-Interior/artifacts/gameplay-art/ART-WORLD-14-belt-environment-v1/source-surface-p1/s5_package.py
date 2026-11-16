# ART-WORLD-14 candidate-surface-p1 (Claude, MAIN577 main): freeze once - the p1 SM_W14_MotherRock FBX, the T_W14_RockFace texture set, binding.json
# (replacement / slot binding / reuse / rollback / memory / collision), the build / Blender / coplanar / texture / render reports and the two native CPU pairs.
# Usage: python s5_package.py <work dir>   (textures in <work dir>/tex)
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'); CT = jl(CONP); O = CT['main']['output']
PKG = os.path.join(O['root'], O['candidate']); assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577'])
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); COP = jl(os.path.join(WORK, 'coplanar-report.json')); TX = jl(os.path.join(WORK, 'tex', 'texture-report.json'))
RR = jl(os.path.join(WORK, 'views', 'render-report.json')); M = REP['mesh']; B = CT['main']['geometry']['budget']
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and COP['overlapsOver1mm2'] == 0 and sha(os.path.join(WORK, *M['fbx'].split('/'))) == M['sha256']
assert M['triangles'] <= B['lod0TrianglesMax'] and len(M['slots']) <= B['slotsMax'] and REP['checks']['outsideTrianglesIdentical'] and set(RR['views']) == {'near-exterior', 'berth-wide'}
TEX = ['T_W14_RockFace_BC.png', 'T_W14_RockFace_N.png', 'T_W14_RockFace_ORM.png']; ISO = '/Game/World428/Surface577/'
binding = {'schema': 's5-binding/1', 'task': 'MAIN577 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
           'replace': {'row': CT['main']['row'], 'installedAsset': CT['main']['installedAsset'], 'candidateAsset': ISO + 'Meshes/' + M['name'], 'fbx': M['fbx'], 'fbxSha256': M['sha256'],
                       'transform': 'unchanged (row location / axes / scale and the FBX node transform are the MAIN576 ones)', 'import': 'same units / axes / node transform as MAIN576, Import Normals'},
           'slots': [{'index': 0, 'slot': 'MI_W14_RockFace', 'material': ISO + 'Materials/MI_W14_RockFace', 'new': True, 'parent': CT['materials']['parent'],
                      'parameters': 'the MI_W13_RockMass interface with its three textures swapped for T_W14_RockFace; tint 1 / 1 / 1, roughness scale 1',
                      'textures': {t: {'file': 'textures/' + t, 'sha256': sha(os.path.join(WORK, 'tex', t)), 'compression': c} for t, c in zip(TEX, ['Default (BC1), sRGB', 'Normalmap (BC5), DirectX green', 'Masks (BC1), linear'])},
                      'scale': '40 m per tile, 51.2 px/m (UV0 in metres / 40)'},
                     {'index': 1, 'slot': 'MI_W11_CutFace', 'material': CT['materials']['cut'], 'new': False, 'note': 'shared MI unchanged; UV0 of every cut triangle kept exactly (16 m, 128 px/m)'}],
           'privateMaterialInstances': '1 / 2 used', 'newTextures': '1 set (3 x 2048)', 'memoryBytesWithMips': TX['memoryBytesWithMips'],
           'collision': 'the closed render mesh stays the complex-as-simple query geometry; protection distances unchanged (approach 85.93 cm, pad 345.92 cm, runtime pad 316 cm); NoCollision is not clearance evidence',
           'changeDomain': {'sourceTriangleIds': REP['domain']['sourceTriangleIds'], 'sourceTriangles': REP['domain']['sourceTriangles'], 'outsideTrianglesIdentical': REP['checks']['outsideTriangles']},
           'rollback': 're-point %s to %s (MAIN576 r3) and delete the %s mesh / MI / textures; nothing else changes' % (CT['main']['row'], CT['main']['installedAsset'], ISO)}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'binding.json': os.path.join(WORK, 'binding.json'), M['fbx']: os.path.join(WORK, *M['fbx'].split('/'))}
for t in TEX: files['textures/' + t] = os.path.join(WORK, 'tex', t)
for v in ('near-exterior', 'berth-wide'):
    for s in ('before', 'after'): files['views/S5M_%s_%s.png' % (v, s)] = os.path.join(WORK, 'views', 'S5M_%s_%s.png' % (v, s))
for f in ('build-report.json', 'check-blender.json', 'coplanar-report.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/texture-report.json'] = os.path.join(WORK, 'tex', 'texture-report.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['s5_scene.py', 's5_build.py', 's5_texture.py', 's5_render.py', 's5_check_bl.py', 's5_package.py', 'k6_fbxio.py', 'w6_freeze.py', 's5_README_surface.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-surface-p1', 'task': 'MAIN577 main (Claude)', 'attempt': '1 of 2 (stopped: clear near-exterior gain)', 'artRequestsTop': TOP,
       'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': REP['source'],
       'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-surface-p1', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': {'meshes': '1 / %d' % B['meshesMax'], 'lod0Triangles': '%d / %d' % (M['triangles'], B['lod0TrianglesMax']), 'slots': '%d / %d' % (len(M['slots']), B['slotsMax']), 'textures': '1 set <= 2048'},
       'cpuPairs720': '2 / %d' % CT['stops']['mainCpuPairs720Max'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 's5_README_surface.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)

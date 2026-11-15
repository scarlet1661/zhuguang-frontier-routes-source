# ART-K01-01 candidate-identity-p0 (Claude, MAIN547): independent byte comparison, binding / rollback and freeze.
# Usage: python i547_package.py <work root: a1/ (i547_tex + views), cand/data/candidate.json, ownership.json> "<accepted top heading prefix>"
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
TOP = F.guard_top(LAB, (ACCEPT,))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-identity-main547.json'); CT = jl(CONP); CON_SHA = sha(CONP)
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['sources']]; assert all(s['matchesContract'] for s in srcs), [s for s in srcs if not s['matchesContract']]
BASE = os.path.join(GA, 'ART-K01-01-exterior-refinement-v1', 'candidate-starboard-hull-p0'); A1 = os.path.join(R, 'a1'); D = os.path.join(R, 'data'); os.makedirs(D, exist_ok=True)
TR = jl(os.path.join(A1, 'tex-report.json')); MET = jl(os.path.join(A1, 'views', 'render-metrics.json'))
# ---- independent byte comparison (base page vs new page, against the written decal mask) ----
b0 = np.asarray(Image.open(os.path.join(BASE, 'textures', 'T_K01StarboardHullFore_BC.png')).convert('RGB')); b1 = np.asarray(Image.open(os.path.join(A1, 'T_K01StarboardHullFore_BC.png')).convert('RGB'))
mk = np.asarray(Image.open(os.path.join(A1, 'decal-mask.png')).convert('RGB')); inmask = (mk[..., 0] > 0) | (mk[..., 1] > 0); ch = np.any(b0 != b1, -1)
assert b0.shape == b1.shape == (1024, 1024, 3) and not (ch & ~inmask).any()
cmp_ = {'basePage': {'file': 'candidate-starboard-hull-p0/textures/T_K01StarboardHullFore_BC.png', 'sha256': sha(os.path.join(BASE, 'textures', 'T_K01StarboardHullFore_BC.png'))},
        'newPage': {'file': 'textures/T_K01StarboardHullFore_BC.png', 'sha256': sha(os.path.join(A1, 'T_K01StarboardHullFore_BC.png'))}, 'size': [1024, 1024],
        'maskTexels': int(inmask.sum()), 'changedTexels': int(ch.sum()), 'changedOutsideMask': int((ch & ~inmask).sum()), 'identicalTexelsOutsideMask': int((~inmask).sum()), 'outsideMaskBytesIdentical': True,
        'mask': 'data/changed-mask.png: R = K-01 coverage, G = band coverage (0..255)', 'orm': {'changed': False, 'installedPngSha256': sha(os.path.join(BASE, 'textures', 'T_K01StarboardHullFore_ORM.png'))}}
json.dump(cmp_, open(os.path.join(D, 'byte-comparison.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
bind = {'schema': 'i547-binding/1', 'part': 'part_02484', 'slot': 'mat_k01starboardhull (index 4)', 'instance': '/Game/Exterior417/Materials/MI_K01StarboardHullFore (unchanged)',
        'replace': {'texture': '/Game/Exterior417/Textures/T_K01StarboardHullFore_BC', 'from': 'textures/T_K01StarboardHullFore_BC.png', 'sha256': cmp_['newPage']['sha256'], 'settings': 'sRGB on, TC_DEFAULT, 1024, same as the installed page (MAIN416 materials.json)'},
        'unchanged': ['FBX / UVs / mesh batch_013_part_02484 (Exterior417)', 'T_K01StarboardHullFore_ORM', 'MI_K01StarboardHullFore parameters', 'every other slot, part, texture, shared material, light and exposure'],
        'private': 'MI_K01StarboardHullFore and both its textures are referenced only by part_02484 slot 4 (backup/k01-material-ownership.json, whole Content scan)',
        'rollback': {'reimport': 'candidate-starboard-hull-p0/textures/T_K01StarboardHullFore_BC.png (SHA %s)' % cmp_['basePage']['sha256'], 'installedUassetSha256': sha(os.path.join(LAB, 'Content', 'Exterior417', 'Textures', 'T_K01StarboardHullFore_BC.uasset'))},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(bind, open(os.path.join(D, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-01-identity-main547.json', 'sha256': CON_SHA}, 'sources': srcs}, open(os.path.join(D, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
V = os.path.join(A1, 'views'); files = {'textures/T_K01StarboardHullFore_BC.png': os.path.join(A1, 'T_K01StarboardHullFore_BC.png'), 'data/changed-mask.png': os.path.join(A1, 'decal-mask.png'),
        'data/tex-report.json': os.path.join(A1, 'tex-report.json'), 'data/byte-comparison.json': os.path.join(D, 'byte-comparison.json'), 'data/binding.json': os.path.join(D, 'binding.json'), 'data/sources.json': os.path.join(D, 'sources.json'),
        'data/render-metrics.json': os.path.join(V, 'render-metrics.json'), 'data/render-candidate.json': os.path.join(R, 'cand', 'data', 'candidate.json'),
        'views/K01ID_starboard-oblique_before-after_720.png': os.path.join(V, 'K01ID_starboard-oblique_before-after_720.png'), 'views/K01ID_starboard-rear_before-after_720.png': os.path.join(V, 'K01ID_starboard-rear_before-after_720.png'),
        'backup/k01-material-ownership.json': os.path.join(R, 'ownership.json')}
for k in ('views/K01ID_starboard-oblique_before-after_720.png', 'views/K01ID_starboard-rear_before-after_720.png'): assert Image.open(files[k]).size == (2560, 720)
files |= {'source/' + f: os.path.join(HERE, f) for f in ('i547_tex.py', 'i547_params.json', 'i547_scene.py', 'i547_board.py', 'i547_ownership.py', 'i547_package.py', 'k1_fbx.py', 'k1_mat.py', 'k6_views.json', 'w6_freeze.py', 'README-i547.md')}
man = {'package': 'ART-K01-01-exterior-refinement-v1/candidate-identity-p0', 'task': 'MAIN547 K-01 identity mark + warm-ochre band on the installed starboard fore page (BC only)', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP,
       'change': {'texels': cmp_['changedTexels'], 'outsideMask': 0, 'ormChanged': False, 'newTriangles': 0, 'newTextures': 0}, 'views': {k: {kk: MET[k][kk] for kk in ('changed>6', 'markHeightPx', 'markWidthPx')} for k in MET},
       'attempt': '1 of 2', 'images': 2, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(os.path.join(GA, 'ART-K01-01-exterior-refinement-v1', 'candidate-identity-p0'), files, man, os.path.join(HERE, 'README-i547.md')); print('I547_PACKAGE_OK', n, 'files SHA256SUMS', s)

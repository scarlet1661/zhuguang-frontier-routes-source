# TL26 helm seat B8 formal material A (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename) with fbx/ (SM_TL26_HelmSeat.fbx, B8 geometry, new UV0, one slot
# MI_TL26_HelmSeat), textures/ (BC / ORM / N 2048), views/ (figures) + views/raw/ (unannotated frames), data/ (bindings, check, uv and texture reports, render report, shots, material),
# source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B t3_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-b8-helm-seat-material-a', 'source-b8-helm-seat-material-a', 'handoff-b8-helm-seat-material-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'textures', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
B8 = j(ART, 'candidate-b8-helm-seat-grey'); b8sum = sha(j(B8, 'SHA256SUMS.txt')); assert b8sum.startswith('46e24361'), b8sum
PV = j(ART, 'preview-b8-helm-seat-materials'); pvsum = sha(j(PV, 'SHA256SUMS.txt')); assert pvsum.startswith('c1d4149e'), pvsum
for P in (B8, PV):
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed'], CK['ok']
shutil.copy2(j(WORK, 'fbx', 'SM_TL26_HelmSeat.fbx'), j(BLD, 'fbx', 'SM_TL26_HelmSeat.fbx'))
TEXF = ['T_TL26_HelmSeat_BC.png', 'T_TL26_HelmSeat_ORM.png', 'T_TL26_HelmSeat_N.png']
for f in TEXF: shutil.copy2(j(WORK, 'textures', f), j(BLD, 'textures', f))
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f == 'render-report-formal.json': REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('T3_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(REN) == 3 and len(os.listdir(j(BLD, 'views', 'raw'))) == 3
for f in ('T3_pair_walkin.png', 'T3_pair_close.png', 'T3_textures.png', 'T3_uv_layout.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'uv-report.json', 'texture-stats.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
SH2 = json.load(open(j(S, 't2_shots.json'), encoding='utf-8')); MA = SH2['matsets']['A']['materials']
T = {f[:-4]: {'file': 'textures/' + f, 'sha256': sha(j(WORK, 'textures', f)), 'size': [2048, 2048]} for f in TEXF}
T['T_TL26_HelmSeat_BC'].update({'sRGB': True, 'compression': 'TC_Default'}); T['T_TL26_HelmSeat_ORM'].update({'sRGB': False, 'compression': 'TC_Masks', 'channels': 'R ambient occlusion (seat alone, floor 0.35), G roughness, B metallic'})
T['T_TL26_HelmSeat_N'].update({'sRGB': False, 'compression': 'TC_Normalmap', 'convention': 'DirectX tangent space (+Y down), MikkTSpace on UV0 with the FBX normals; import without green flip'})
for v in T.values(): v.update({'mips': 'default (FromTextureGroup); a unique UV0 atlas, so mipmaps stay on', 'filter': 'default', 'addressing': 'clamp or wrap (UV0 stays inside 0..1)'})
B = {'schema': 'tl26-bindings/1', 'rule': 'one private instance for the helm seat; no shared material is edited; every other TL-26 part keeps MI_TL26_Surface',
     'instances': {'MI_TL26_HelmSeat': {'parentSuggested': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior', 'why': 'the parent MI_TL26_Surface already uses (BaseColor + ORM + Normal on UV0, neutral scalars)',
                                        'textures': {'BaseColor': 'T_TL26_HelmSeat_BC', 'ORM': 'T_TL26_HelmSeat_ORM', 'Normal': 'T_TL26_HelmSeat_N'}, 'parameters': 'neutral (Tint 1, RoughnessScale 1, MetallicScale 1, NormalStrength 1)',
                                        'uv': 'UV0 = UVMap (unique atlas, %d islands, %.3f..%.3f); UV1 = box projection in metres, unchanged from B8' % (CK['uv0']['islands'], min(CK['uv0']['min']), max(CK['uv0']['max']))}},
     'textures': T, 'slots': {'SM_TL26_HelmSeat': ['MI_TL26_HelmSeat']}, 'rollback': 'candidate-b8-helm-seat-grey/fbx/SM_TL26_HelmSeat.fbx (b2b24eb2...) with MI_TL26_Surface',
     'suggestedIsolationPath': '/Game/Wayfarer/InspectionTL26/{Meshes,Textures,Materials}', 'collision': 'none on the display mesh (helm_seat box of the collision proposal, unchanged)', 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(B, open(j(BLD, 'data', 'bindings.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-material/1', 'version': 'A', 'chosenFrom': REL + 'preview-b8-helm-seat-materials (c1d4149e..., players chose A)', 'groups': {g: len(fs) for g, fs in SH2['matsets']['A']['groups'].items()}, 'materials': MA,
           'baked': {'colour': 'group swatch (sRGB) x (1 + k (h - 0.5)), h = the preview A pattern; k fabric 0.10, composite 0.04, rubber 0.06, metal and seals 0', 'roughness': 'group value; fabric +-0.02 with the weave', 'metallic': 'alloy 0.9, else 0',
                     'normal': 'Cycles tangent-space bake of the preview A bump (weave 0.3 cm on the pads, noise elsewhere), OpenGL -> DirectX', 'ao': 'Cycles AO of the seat alone, distance 8 cm, 64 samples', 'notInEngine': 'the preview fabric sheen (0.45): the parent has no sheen input, so the formal renders leave it out too'}},
          open(j(BLD, 'data', 'material-a.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX; author renders, not client captures. Each frame repeats the camera, pose, light and exposure of the preview A frame of the same name (preview-b8-helm-seat-materials/views/raw).'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
shutil.copy2(j(S, 't3_shots.json'), j(BLD, 'data', 't3_shots.json'))
SCRIPTS = ['t3_bake_bl.py', 't3_tex.py', 't3_check.py', 't3_shots.py', 't3_build_bl.py', 'runjob_t3.py', 't3_figs.py', 't3_package.py', 'b2_kit.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b8-material-a.md'), j(SRCD, 'README-b8-material-a.md')): shutil.copy2(j(S, 'README-b8-material-a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm seat B8: formal material, version A (chosen by the players)', 'author': 'Claude',
     'request': {'userMessage': '2026-11-30: players chose A (reply "A" to the B8 material previews; the preview brief: formal material after the choice, keep the B8 geometry, reuse swivel and sight)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'geometry': {'package': REL + 'candidate-b8-helm-seat-grey', 'sha256sums': b8sum, 'unchanged': True}, 'preview': {'package': REL + 'preview-b8-helm-seat-materials', 'sha256sums': pvsum},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'replace': {'fbx/SM_TL26_HelmSeat.fbx': 'replaces the B8 grey file (same geometry, new UV0, slot MI_TL26_HelmSeat)'},
                 'add': ['textures/T_TL26_HelmSeat_BC.png', 'textures/T_TL26_HelmSeat_ORM.png', 'textures/T_TL26_HelmSeat_N.png', 'MI_TL26_HelmSeat (data/bindings.json)'], 'figures': ['views/T3_pair_walkin.png', 'views/T3_pair_close.png', 'views/T3_textures.png']},
     'checks': {'ok': CK['ok'], 'geometry': 'polygon for polygon equal to the B8 FBX: positions, normals, UV1 (max diff 0)', 'swivelSight': 'geometry unchanged, so the B8 results stand: 81 swivel poses without contact, station 35.6 cm, sampling-zone sight 78 / 81 (candidate-b8-helm-seat-grey/data/check.json)',
                'b8Finding': '%d small quads of the B8 seat cross themselves in their own plane (largest 0.78 cm2, folded part <= 0.27 cm2); kept, as the brief keeps the B8 geometry; their UV0 folds the same way (1 texel shared with a neighbour)' % len(CK['uv0']['quadsTwistedInOwnPlane'])},
     'engineering': ['import fbx/SM_TL26_HelmSeat.fbx over the B8 file (normals imported, tangents MikkTSpace), the three textures with the settings in data/bindings.json, MI_TL26_HelmSeat on M_C03_Exterior; capture r2-helm-walk-in and a near view of the seat for review',
                     'rollback: the B8 grey FBX with MI_TL26_Surface']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('T3_PACKAGE_OK', S256, len(rows) + 1)

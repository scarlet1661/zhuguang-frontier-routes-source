# TL26-B9 archive cores, formal version A (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (the two reissued sample FBX), textures/ (BC / ORM / N),
# views/ (figures) + views/raw/ (unannotated frames), data/ (bindings, check, low mesh report, texture stats, build and render reports, material, shots), source/ and README.md;
# writes the sibling source directory and the handoff file.
# Usage: python -B k2_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-b9-archive-cores-a', 'source-b9-archive-cores-a', 'handoff-b9-archive-cores-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'textures', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('candidate-b3-g1-core-and-cradle', None), ('candidate-b3-g3-read-and-archive', '591d7cd0'), ('preview-b9-archive-cores', 'c5a43d2d')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert pre is None or s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed'], CK['ok']
PARTS = ['SM_TL26_SampleMain', 'SM_TL26_SampleControl']; TEXF = ['T_TL26_ArchiveCore_BC.png', 'T_TL26_ArchiveCore_ORM.png', 'T_TL26_ArchiveCore_N.png']
for p in PARTS: shutil.copy2(j(WORK, 'fbx', p + '.fbx'), j(BLD, 'fbx', p + '.fbx'))
for f in TEXF: shutil.copy2(j(WORK, 'textures', f), j(BLD, 'textures', f))
RAW = j(WORK, 'views', 'raw'); REN = json.load(open(j(RAW, 'render-report-F.json'), encoding='utf-8'))['renders']
for f in sorted(os.listdir(RAW)):
    if f.startswith('K1_') and f.endswith('_F.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(REN) == 3 and len(os.listdir(j(BLD, 'views', 'raw'))) == 3
for f in ('K2_near_preview_formal.png', 'K2_fracture_preview_formal.png', 'K2_textures.png', 'K2_uv_layout.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'texture-stats.json', 'build-report.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'low', 'low.json'), j(BLD, 'data', 'low-mesh.json'))
SH = json.load(open(j(S, 'k1_shots.json'), encoding='utf-8')); MA = SH['cores']['materials']['A']
T = {f[:-4]: {'file': 'textures/' + f, 'sha256': sha(j(WORK, 'textures', f)), 'size': [2048, 2048], 'mips': 'default (FromTextureGroup)', 'filter': 'default'} for f in TEXF}
T['T_TL26_ArchiveCore_BC'].update({'sRGB': True, 'compression': 'TC_Default'}); T['T_TL26_ArchiveCore_ORM'].update({'sRGB': False, 'compression': 'TC_Masks', 'channels': 'R ambient occlusion (floor 0.35), G roughness, B metallic 0'})
T['T_TL26_ArchiveCore_N'].update({'sRGB': False, 'compression': 'TC_Normalmap', 'convention': 'DirectX tangent space (+Y down), MikkTSpace on UV0 with the FBX normals; import without green flip'})
B = {'schema': 'tl26-bindings/1', 'rule': 'one private instance shared by the two archive cores; no shared material is edited; every other TL-26 part keeps its slot',
     'instances': {'MI_TL26_ArchiveCore': {'parentSuggested': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior', 'why': 'the parent of MI_TL26_Surface and MI_TL26_HelmSeat (BaseColor + ORM + Normal on UV0, neutral scalars)',
                                           'textures': {'BaseColor': 'T_TL26_ArchiveCore_BC', 'ORM': 'T_TL26_ArchiveCore_ORM', 'Normal': 'T_TL26_ArchiveCore_N'}, 'parameters': 'neutral (Tint 1, RoughnessScale 1, MetallicScale 1, NormalStrength 1)',
                                           'uv': 'UV0 = UVMap: one atlas for both cores (side strip, fracture disc, drilled-end disc per core, one scale, 49 px/cm at 2048); UV1 = box projection in metres'}},
     'textures': T, 'slots': {p: ['MI_TL26_ArchiveCore'] for p in PARTS}, 'placements': 'unchanged: the parts keep the authored pose of candidate-b3-g1-core-and-cradle and every state of candidate-b3-g3-read-and-archive/data/placements.json',
     'rollback': 'candidate-b3-g1-core-and-cradle/fbx/SM_TL26_SampleMain.fbx and SM_TL26_SampleControl.fbx with MI_TL26_Surface (both files together)', 'collision': 'none on the samples (unchanged)',
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(B, open(j(BLD, 'data', 'bindings.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-material/1', 'version': 'A', 'chosenFrom': REL + 'preview-b9-archive-cores (c5a43d2d..., chosen A on 2026-12-01)', 'highMeshes': REL + 'preview-b9-archive-cores/data/cores (cores_A_main.npz, cores_A_control.npz, stack_A.png, cores.json)',
           'previewMaterial': MA, 'baked': {'colour': 'Cycles EMIT of the preview shader colour (layer stack x grain x slot tone), high -> low, cage 0.5 cm', 'roughness': 'EMIT of the slot roughness (drilled side 0.58, fresh fracture 0.90, drilled end 0.62)',
           'normal': 'tangent NORMAL bake of the high mesh with its shader bumps (drill scoring on the side, grain on the fracture), OpenGL -> DirectX', 'ao': 'AO of the low meshes, 8 cm, 64 samples', 'notCarried': 'nothing: the preview had no sheen or coat'}},
          open(j(BLD, 'data', 'material-a.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, batch 03 preview lights, exposure 0; author renders, not client captures. Same camera, state, light and exposure as the preview A frames (preview-b9-archive-cores/views/raw/K1_*_mat_A.png).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SHK = json.load(open(j(S, 'k2_shots.json'), encoding='utf-8')); SHK['cores']['spec'] = REL + 'preview-b9-archive-cores/data/cores/cores.json'; SHK['cores']['formal'] = {'low': 'source (k2_low.py output)', 'tex': 'textures/'}
json.dump(SHK, open(j(BLD, 'data', 'k2_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['k1_cores.py', 'k2_low.py', 'k2_bake_bl.py', 'k2_tex.py', 'k2_check.py', 'k2_shots.py', 'k2_build_bl.py', 'runjob_k2.py', 'runjob_t3.py', 'k2_figs.py', 'k2_package.py', 'b2_kit.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-b9-archive-cores-a.md'), j(SRCD, 'README-b9-archive-cores-a.md')): shutil.copy2(j(S, 'README-b9-archive-cores-a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-B9 archive cores: formal private asset, version A (chosen)', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: "选 A" after preview-b9-archive-cores; the B9 brief: formal private assets after the choice; cassette, bars, insert and helm seat stay', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': {k: v for k, v in SUMS.items()},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC,
                 'replace': {'fbx/SM_TL26_SampleMain.fbx': 'replaces candidate-b3-g1-core-and-cradle/fbx/SM_TL26_SampleMain.fbx (same node, pose and export settings; slot MI_TL26_ArchiveCore)', 'fbx/SM_TL26_SampleControl.fbx': 'replaces the g1 file of the same name (likewise)'},
                 'add': TEXF and ['textures/' + f for f in TEXF] + ['MI_TL26_ArchiveCore (data/bindings.json)'], 'figures': ['views/K2_near_preview_formal.png', 'views/K2_fracture_preview_formal.png', 'views/K2_textures.png']},
     'checks': {'ok': CK['ok'], 'main': {k: CK['main'][k] for k in ('candidate', 'beyondG1BoxCm', 'maxRadiusCm', 'nestContactCm2', 'deviationToHighCm')}, 'control': {k: CK['control'][k] for k in ('candidate', 'beyondG1BoxCm', 'maxRadiusCm', 'nestContactCm2', 'deviationToHighCm')},
                'clearances': 'every vertex inside the g1 part box and the drilled radius, so the B3 nest, press, cradle and carrier clearances stay or grow; placements unchanged'},
     'engineering': ['import the two FBX over the g1 files (normals imported, tangents MikkTSpace), the three textures with the settings in data/bindings.json, MI_TL26_ArchiveCore on M_C03_Exterior; capture B2_06_archive_near at archive_full_bars_open and a near view of both broken ends',
                     'rollback: both g1 sample FBX with MI_TL26_Surface']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('K2_PACKAGE_OK', S256, len(rows) + 1)

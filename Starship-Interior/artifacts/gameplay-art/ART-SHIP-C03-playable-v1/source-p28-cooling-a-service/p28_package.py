# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): stage the candidate in <name>.building, write SHA256SUMS, rename (freeze once).
# Usage: python p28_package.py <work dir> <README path>
import sys, os, json, shutil, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p28_tex as T
from PIL import Image, ImageDraw, ImageFont
SHIP = os.path.dirname(HERE); WORK, README = sys.argv[1], sys.argv[2]
D = os.path.join(SHIP, 'candidate-p28-cooling-a-service.building'); assert not os.path.exists(D) and not os.path.exists(D[:-9])
for s in ('fbx', 'textures', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(D, s))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
cp = lambda a, b: shutil.copyfile(a, os.path.join(D, b))
for f in ('SM_C03_Cooling_A.fbx', 'SM_C03_Cooling_A_LOD1.fbx'): cp(os.path.join(WORK, 'fbx', f), 'fbx/' + f)
for n in ('BC', 'N', 'ORM'): cp(os.path.join(WORK, 'textures', 'T_C03_CoolingA_%s.png' % n), 'textures/T_C03_CoolingA_%s.png' % n)
for f in ('check-p28.json', 'fbx-report.json', 'lod1-report.json', 'render-report-final.json'): cp(os.path.join(WORK, f), 'reports/' + f)
for f in ('p28_geo.py', 'p28_tex.py', 'p28_fbx.py', 'p28_lod.py', 'p28_check.py', 'p28_render.py', 'p28_package.py', 'k6_fbxio.py', 'p16_geo.py'): cp(os.path.join(HERE, f), 'source/' + f)
cp(README, 'README.md')
# views: four full frames + two labelled pairs (labels in a strip outside the frames)
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); stats = {}
for v in ('aisle', 'service'):
    a, b = [os.path.join(WORK, 'views', 'C03P28_%s_%s.png' % (v, s)) for s in ('before', 'after')]
    cp(a, 'views/C03P28_%s_before.png' % v); cp(b, 'views/C03P28_%s_after.png' % v)
    A = Image.open(a).convert('RGB'); B = Image.open(b).convert('RGB'); P = Image.new('RGB', (A.width * 2 + 16, A.height + 44), (24, 24, 24)); P.paste(A, (0, 44)); P.paste(B, (A.width + 16, 44))
    dr = ImageDraw.Draw(P); dr.text((12, 9), 'CPU 预览 · 修改前：现装 P16 A 柜（%s 机位）' % ('通道走近' if v == 'aisle' else '检修位斜看'), font=FT, fill=(230, 230, 230))
    dr.text((A.width + 28, 9), 'CPU 预览 · 修改后：P28 候选 A 柜（同机位 / 同灯光 / 同曝光）', font=FT, fill=(255, 200, 90)); P.save(os.path.join(D, 'views', 'C03P28_%s_pair.png' % v))
    x = np.asarray(A, int); y = np.asarray(B, int); dm = np.abs(x - y).sum(2) > 6; ys, xs = np.nonzero(dm)
    lum = lambda im: (np.asarray(im, float) / 255) @ [.2126, .7152, .0722]
    def edges(L): gx = np.abs(np.diff(L, axis=1))[:-1]; gy = np.abs(np.diff(L, axis=0))[:, :-1]; return int(((gx + gy) > 0.08).sum())
    stats[v] = {'changedPixels(>6/765)': int(dm.sum()), 'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                'edgePixelsBefore': edges(lum(A)), 'edgePixelsAfter': edges(lum(B)), 'meanLumBefore': round(float(lum(A).mean()), 4), 'meanLumAfter': round(float(lum(B).mean()), 4)}
json.dump(stats, open(os.path.join(D, 'reports', 'visual-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
shutil.copyfile(os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'data', 'views.json'), os.path.join(D, 'data', 'views.json'))
lay = {'atlas': T.ATLAS, 'swatches': {k: dict(centre=list(v), BC=list(T.SW[k][0]), ORM=list(T.SW[k][1])) for k, v in T.SWATCH.items()}, 'swatchDensityTexelPerCm': T.SDENS,
       'islands': {'door+frame fronts (z 0..80)': dict(T.DOOR_I), 'pull flange / hook / cup / keeper fronts': [dict(d) for d in T.PULL_I], 'nameplate': dict(T.PLATE_I), 'label bands': [dict(d) for d in T.LABEL_I]},
       'note': 'island columns run along -X (screen right seen from the aisle); label bands unwrap with the aisle-facing front in the middle; texels computed from the 3D point'}
json.dump(lay, open(os.path.join(D, 'data', 'uv-layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
F0 = os.path.join(D, 'fbx', 'SM_C03_Cooling_A.fbx'); F1 = os.path.join(D, 'fbx', 'SM_C03_Cooling_A_LOD1.fbx'); TX = {n: sha(os.path.join(D, 'textures', 'T_C03_CoolingA_%s.png' % n)) for n in ('BC', 'N', 'ORM')}
bind = {'schema': 'c03-p28-bindings/1', 'scope': 'SM_C03_Cooling_A only; B cabinet, Interior, shared materials, lights, exposure and frozen packages unchanged',
        'textures': {'T_C03_CoolingA_BC': {'file': 'textures/T_C03_CoolingA_BC.png', 'sha256': TX['BC'], 'sRGB': True, 'compression': 'TC_Default (BC1)', 'size': 1024},
                     'T_C03_CoolingA_N': {'file': 'textures/T_C03_CoolingA_N.png', 'sha256': TX['N'], 'sRGB': False, 'compression': 'TC_Normalmap (BC5)', 'convention': 'DirectX', 'note': 'flat (128,128,255); kept so the parent material keeps its three inputs'},
                     'T_C03_CoolingA_ORM': {'file': 'textures/T_C03_CoolingA_ORM.png', 'sha256': TX['ORM'], 'sRGB': False, 'compression': 'TC_Masks', 'channels': 'R AO, G roughness, B metallic'}},
        'instance': {'MI_C03_CoolingA': {'suggestedPath': '/Game/Wayfarer/Inspection728/C03CoolingA/Materials/MI_C03_CoolingA', 'parent': 'same parent as /Game/Wayfarer/Inspection472/C03Interior/Materials/MI_C03_Interior_mat_0028',
                                         'parameters': 'only the three texture parameters change (BC / N / ORM -> T_C03_CoolingA_*); scalars as MI_C03_Interior_mat_0028', 'usedBy': 'SM_C03_Cooling_A only'}},
        'mesh': {'SM_C03_Cooling_A': {'fbx': 'fbx/SM_C03_Cooling_A.fbx', 'sha256': sha(F0), 'suggestedPath': '/Game/Wayfarer/Inspection728/C03CoolingA/Meshes/SM_C03_Cooling_A',
                                      'slots': [{'index': 0, 'slot': 'mat_0028', 'instance': 'MI_C03_CoolingA', 'faces': 'cabinet'}, {'index': 1, 'slot': 'mat_0003', 'instance': 'MI_C03_CoolingA', 'faces': 'service panel'}],
                                      'LOD1': {'fbx': 'fbx/SM_C03_Cooling_A_LOD1.fbx', 'sha256': sha(F1), 'triangles': 24, 'suggestedScreenSize': 0.12, 'why': 'P8 24-tri box, UV0 moved to the private paint / panel swatches so both LODs use MI_C03_CoolingA'}}},
        'importSettings': 'as P16: Import Normals (MikkTSpace tangents from UV0), do not create materials, keep slot names; UV1 = lightmap (source projection rule)',
        'bindingsJson': 'Content/Vessels/C03/bindings.json: only the SM_C03_Cooling_A mesh path changes (Inspection509 -> the isolated import path); collision box cooling_a, lights, screens (terminal_engineering), markers, robot contact and services unchanged'}
json.dump(bind, open(os.path.join(D, 'data', 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'level1': 'point SM_C03_Cooling_A in Content/Vessels/C03/bindings.json back to /Game/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Cooling_A (installed P16, 2a6233a4...)',
           'level2': 'remove the isolated Inspection728 mesh, MI_C03_CoolingA and the three T_C03_CoolingA textures (used by nothing else)',
           'unchanged': 'B cabinet, Interior, shared MIs (MI_C03_Interior_*, MI_mat_0003), P8 atlas, lights, exposure, collision, screens'},
          open(os.path.join(D, 'data', 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rows = []
for root, _, files in os.walk(D):
    for f in files:
        p = os.path.join(root, f); r = os.path.relpath(p, D).replace('\\', '/'); rows.append((r, sha(p)))
rows.sort(); open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(D, D[:-9]); print('P28_FROZEN', len(rows) + 1, sha(os.path.join(D[:-9], 'SHA256SUMS.txt')), json.dumps(stats))

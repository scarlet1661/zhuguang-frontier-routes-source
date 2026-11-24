# ART-SHIP-TL26 (Claude): package staging-p0 in <pkg>.building, SHA256SUMS, rename (freeze once); also writes the sibling source-p0 directory.
# Adds data/assembly.json and data/bindings.json, and captioned copies of the renders (grey model / material preview stated on every image).
# Usage: python -B tl_package.py <scratch tl26 dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK = sys.argv[1:3]
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; PKG = os.path.join(ART, 'staging-p0'); BLD = PKG + '.building'; SRCD = os.path.join(ART, 'source-p0')
assert not os.path.exists(PKG) and not os.path.exists(SRCD), 'frozen package or source exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'textures', 'data', 'views', 'views/raw', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8'))
LAY = jl(j(WORK, 'data', 'layout.json')); CK = jl(j(WORK, 'data', 'check.json')); MECH = jl(j(WORK, 'data', 'mechanisms.json')); BR = jl(j(WORK, 'data', 'build-report.json')); assert CK['passed'] == CK['total']
for f in sorted(os.listdir(j(WORK, 'fbx'))): shutil.copy2(j(WORK, 'fbx', f), j(BLD, 'fbx', f))
shutil.copy2(j(WORK, 'blend', 'TL26_survey.blend'), j(BLD, 'blend', 'TL26_survey.blend'))
for f in sorted(os.listdir(j(WORK, 'textures'))): shutil.copy2(j(WORK, 'textures', f), j(BLD, 'textures', f))
for f in ('layout.json', 'mechanisms.json', 'collision-proposal.json', 'swatches.json', 'check.json', 'build-report.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
moving = {p: m['id'] for m in MECH['mechanisms'] for p in m['movingParts']}
ASM = {'schema': 'tl26-assembly/1', 'frame': {'ue': 'cm, +X forward, +Y starboard, +Z up, deck Z 0, ground Z %g when resting on the feet' % LAY['groundZ']},
       'rule': 'every part is exported at the ship origin with identity transform; its vertices are final ship-space UE cm. Mechanism parts are drawn at t = 0 (closed / stowed); the landing feet are fixed.',
       'fbxConvention': {'unitScaleFactor': 1, 'nodeLclRotation': [0, 0, 180], 'ueFromFile': '(file x, -file y, file z)', 'sameAs': 'ART-SHIP-C03 parts'},
       'axisWitnesses': [{'name': '+X forward: nose cap', 'ueCm': [1296.7, -270.0, 85.0]}, {'name': '+Y starboard: sample hull axis', 'ueCm': [300.0, 330.0, 105.0]}, {'name': '+Z up: survey sensor on the sample hull roof', 'ueCm': [300.0, 330.0, 413.0]}],
       'overall': LAY['overall'], 'parts': {p: {'fbx': 'fbx/%s.fbx' % p, 'node': p, 'sha256': sha(j(BLD, 'fbx', p + '.fbx')), 'triangles': BR['files'][p]['triangles'], 'slot': BR['files'][p]['slot'], 'parent': 'ship root', 'mechanism': moving.get(p)} for p in sorted(BR['files'])},
       'totalTriangles': BR['totalTriangles']}
json.dump(ASM, open(j(BLD, 'data', 'assembly.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
BIND = {'schema': 'tl26-bindings/1', 'rule': 'one private instance for every part; the glass part uses the installed two-sided glass. No shared material is edited.',
        'instances': {'MI_TL26_Surface': {'parentSuggested': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior', 'why': 'the installed C-03 exterior parent already reads BaseColor + ORM + Normal on UV0 with neutral scalars',
                                           'textures': {'BaseColor': 'T_TL26_Swatch_BC', 'ORM': 'T_TL26_Swatch_ORM', 'Normal': 'T_TL26_Swatch_N'}, 'parameters': 'neutral (Tint 1, RoughnessScale 1, MetallicScale 1, NormalStrength 1)', 'uv': 'UV0 = UVMap (flat swatch patches); UV1 = box projection in metres'},
                      'M_Glass_TwoSided': {'installed': True, 'nativePath': '/Game/Wayfarer/Materials/M_Glass_TwoSided', 'part': 'SM_TL26_Glass'}},
        'textures': {n: {'file': 'textures/%s.png' % n, 'sha256': sha(j(BLD, 'textures', n + '.png')), 'size': [256, 256], 'sRGB': n.endswith('_BC'), 'compression': 'TC_Default' if n.endswith('_BC') else 'TC_Masks' if n.endswith('_ORM') else 'TC_Normalmap',
                         'mips': 'NoMipmaps recommended: 32 px flat cells, every UV patch stays within 10 px of its cell centre', 'filter': 'default'} for n in ('T_TL26_Swatch_BC', 'T_TL26_Swatch_ORM', 'T_TL26_Swatch_N')},
        'slots': {p: [BR['files'][p]['slot']] for p in sorted(BR['files'])}, 'suggestedIsolationPath': '/Game/Wayfarer/InspectionTL26/{Meshes,Textures,Materials}', 'collision': 'none on the display meshes; see collision-proposal.json',
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(BIND, open(j(BLD, 'data', 'bindings.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# views: raw renders + captioned copies
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 24); REN = []
for f in sorted(os.listdir(j(WORK, 'views'))):
    if f.startswith('render-report'): REN += jl(j(WORK, 'views', f))['renders']
TITLE = {'exterior_front_starboard': '整船前斜视（右舷前方）', 'exterior_rear_port': '整船后斜视（左舷后方）', 'pilot_eye_sampling': '驾驶员眼高（坐姿 120 cm，座椅转向右舷）：低看近场采样区', 'pilot_eye_forward': '驾驶员眼高：正前方',
         'handoff_prep_side': '样本交接 · 准备间一侧（站姿眼高 162 cm）', 'handoff_lab_side': '样本交接 · 分析台一侧（站姿眼高 162 cm）', 'receiving_port_inside': '接收口内侧：探头在外口送样', 'probe_service': '探头收回 / 检修位（从叉口前方回看平台）', 'probe_service_eye': '探头收回 / 检修位 · 平台上站姿眼高 162 cm',
         'fork_from_above': '俯看叉口：平台、探头在采样位', 'duty_room_watch': '值班间：值班位与右舷窗', 'neck_from_lobby': '连接厅看过渡舱：样本侧门关闭'}
for r in REN:
    f = r['file']; shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', 'raw', f)); im = Image.open(j(WORK, 'views', f)).convert('RGB'); name = f[len('TL26_'):-4].rsplit('_', 1)[0]; kind = '灰模' if f.endswith('_grey.png') else '材质预览'
    o = Image.new('RGB', (im.width, im.height + 44), (24, 26, 30)); o.paste(im, (0, 44)); ImageDraw.Draw(o).text((12, 7), '听澜 TL-26 · %s · %s · CPU 预览（非客户端实拍）' % (TITLE.get(name, name), kind), fill=(255, 214, 120) if kind == '材质预览' else (230, 230, 230), font=FONT); o.save(j(BLD, 'views', f))
shutil.copy2(j(WORK, 'views', 'TL26_plan_routes.png'), j(BLD, 'views', 'TL26_plan_routes.png'))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU previews, 4 threads, AgX exposure 0, sun + grey world + plain room point lights; captions state grey model or material preview; views/raw holds the unannotated frames'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ('tl_geo.py', 'tl_layout.py', 'tl_tex.py', 'tl_build_bl.py', 'tl_check.py', 'tl_plan.py', 'tl_package.py', 'k6_fbxio.py'); os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-p0.md'), j(SRCD, 'README-p0.md')): shutil.copy2(j(S, 'README-tl26.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('TL_PACKAGE_OK', sha(j(PKG, 'SHA256SUMS.txt')), len(rows) + 1, 'tris', BR['totalTriangles'])

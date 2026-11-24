# ART-SHIP-TL26 TL26-LAB-01 (Claude): package candidate-p1-lab-instruments in <pkg>.building, SHA256SUMS, rename (freeze once); also writes the sibling
# source-p1-lab-instruments directory. Adds data/replacement.json (what replaces what, how to roll back), captioned copies of the renders (model, grey
# model / material preview and "CPU preview" stated on every image), side-by-side P0 | candidate pairs at original size and one sheet of the grey views.
# Usage: python -B lab_package.py <scratch dir with the scripts and README-p1-lab.md> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
S, WORK = sys.argv[1:3]
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; P0 = os.path.join(ART, 'staging-p0'); PKG = os.path.join(ART, 'candidate-p1-lab-instruments'); BLD = PKG + '.building'; SRCD = os.path.join(ART, 'source-p1-lab-instruments')
assert not os.path.exists(PKG) and not os.path.exists(SRCD), 'frozen package or source exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'data', 'views', 'views/raw', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); j = os.path.join; jl = lambda p: json.load(open(p, encoding='utf-8')); PART = 'SM_TL26_Interior_Sample'
CK = jl(j(WORK, 'data', 'check.json')); LAB = jl(j(WORK, 'data', 'lab.json')); BR = jl(j(WORK, 'data', 'build-report.json')); assert CK['passed'] == CK['total']; FB = CK['info']['fbx']
assert sha(j(WORK, 'fbx', PART + '.fbx')) == FB['candidate']['sha256'], 'check.json is not from this FBX'
p0sums = {l.rstrip('\n').split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(j(P0, 'SHA256SUMS.txt'), encoding='utf-8')}; assert p0sums['fbx/%s.fbx' % PART] == FB['p0']['sha256'] == sha(j(P0, 'fbx', PART + '.fbx'))
shutil.copy2(j(WORK, 'fbx', PART + '.fbx'), j(BLD, 'fbx', PART + '.fbx')); shutil.copy2(j(WORK, 'blend', 'TL26_lab_instruments.blend'), j(BLD, 'blend', 'TL26_lab_instruments.blend'))
for f in ('lab.json', 'check.json', 'build-report.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
A0 = jl(j(P0, 'data', 'assembly.json')); tri0 = A0['parts'][PART]['triangles']; tri1 = BR['files'][PART]['triangles']
REP = {'schema': 'tl26-replacement/1', 'baseline': {'package': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/staging-p0', 'commit': '17b844aa', 'sha256sums': sha(j(P0, 'SHA256SUMS.txt'))},
       'replace': [{'part': PART, 'node': PART, 'candidate': {'file': 'fbx/%s.fbx' % PART, 'sha256': FB['candidate']['sha256'], 'triangles': tri1}, 'p0': {'file': 'staging-p0/fbx/%s.fbx' % PART, 'sha256': FB['p0']['sha256'], 'triangles': tri0},
                    'rollback': 'import the P0 file again under the same asset name; nothing else was touched', 'changedPieces': {'removed': LAB['replacedP0Pieces'], 'added': {k: v['pieces'] for k, v in LAB['extents'].items()}},
                    'unchanged': 'the other %d polygons of the part are equal to P0 corner by corner (position, normal, UV0, UV1); node at the ship origin, Lcl Rotation (0, 0, 180), one slot MI_TL26_Surface, UV layers UVMap + UV1' % FB['keptPolygons']}],
       'notReissued': {'otherParts': 'the other 30 FBX of staging-p0 are used as they are', 'textures': 'no new texture, no new swatch: the new faces use existing cells of T_TL26_Swatch_*', 'materials': 'no new material or slot',
                       'mechanisms': 'data/mechanisms.json of P0 unchanged (the analyser hatch is static geometry inside the part, drawn open; hinge axis and angle are in lab.json for a later split)',
                       'collision': 'data/collision-proposal.json of P0 unchanged: every new vertex is inside the P0 boxes "microscope" and "analyser"', 'assembly': 'only the triangle count and the SHA of this part change in data/assembly.json of P0'},
       'triangles': {'part': {'p0': tri0, 'candidate': tri1, 'delta': tri1 - tri0}, 'ship': {'p0': A0['totalTriangles'], 'candidate': A0['totalTriangles'] + tri1 - tri0}}, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(REP, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# views
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report'): REN += jl(j(RAW, f))['renders']
TITLE = {'bench_wide': '分析台全景（任务单机位，窗盖关闭）', 'tray_lids': '第二机位：托盘走满 66 cm、两片窗盖开启', 'operator': '走近 · 站姿眼高 162 cm', 'seated': '走近 · 坐姿眼高 124 cm',
         'front': '正视（操作侧 −X）', 'side_microscope': '侧视（−Y 侧）：显微镜轮廓', 'side_analyser': '侧视（−Y 侧，未画显微镜）：分析仪斜面与舱盖', 'back': '背视（+X 侧，隔壁未画）：耳座、压角、螺栓', 'assembly': '装配斜视：托盘到位、实验侧窗盖开启',
         'microscope_close': '显微镜近看', 'analyser_close': '分析仪进样口近看'}
BAR = 40
def captioned(f):
    name, kind, tag = f[len('LAB_'):-4].rsplit('_', 2); im = Image.open(j(RAW, f)).convert('RGB'); k = '灰模' if kind == 'grey' else '材质预览'; who = 'P0 原件' if tag == 'p0' else '候选'
    o = Image.new('RGB', (im.width, im.height + BAR), (24, 26, 30)); o.paste(im, (0, BAR)); ImageDraw.Draw(o).text((10, 6), '听澜分析台 · %s · %s · %s · CPU 预览（非客户端实拍）' % (TITLE[name], who, k), fill=(255, 214, 120) if kind == 'mat' else (230, 230, 230), font=FONT); return o, name, kind, tag
CAP = {}
for r in REN:
    f = r['file']; shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f)); o, name, kind, tag = captioned(f); o.save(j(BLD, 'views', f)); CAP[(name, kind, tag)] = o
for name in ('bench_wide', 'tray_lids', 'operator', 'seated'):                                    # P0 | candidate at original size
    a, b = CAP[(name, 'mat', 'p0')], CAP[(name, 'mat', 'cand')]; o = Image.new('RGB', (a.width + b.width + 8, a.height), (24, 26, 30)); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(j(BLD, 'views', 'LAB_pair_%s.png' % name))
g = [CAP[(n, 'grey', 'cand')] for n in ('front', 'side_microscope', 'side_analyser', 'back')]; w, h = g[0].size; o = Image.new('RGB', (2 * w + 8, 2 * h + 8), (24, 26, 30))
for k, im in enumerate(g): o.paste(im, ((k % 2) * (w + 8), (k // 2) * (h + 8)))
o.save(j(BLD, 'views', 'LAB_grey_four_views.png'))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU previews, 4 threads, 64 samples, AgX exposure 0; P0 and candidate frames share one script, camera, light set and exposure. Captions state the model, grey model or material preview; views/raw holds the unannotated 1280 x 720 frames. '
           'The grey views show the new faces with the bench, rails, stool and deck faces of the same part (plus the tray and the lab-side lid in the assembly view), nothing else of the ship.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ('lab_layout.py', 'lab_build_bl.py', 'lab_check.py', 'lab_package.py', 'lab_handoff.py', 'tl_geo.py', 'k6_fbxio.py'); os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-p1-lab.md'), j(SRCD, 'README-p1-lab.md')): shutil.copy2(j(S, 'README-p1-lab.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('LAB_PACKAGE_OK', sha(j(PKG, 'SHA256SUMS.txt')), len(rows) + 1, 'tris', tri0, '->', tri1)

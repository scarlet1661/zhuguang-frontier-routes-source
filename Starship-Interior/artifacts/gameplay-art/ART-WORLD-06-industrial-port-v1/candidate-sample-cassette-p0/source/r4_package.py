# ART-WORLD-06 candidate-sample-cassette-p0 (Claude): package build in <pkg>.building, SHA256SUMS, rename (freeze once).
# Usage: python -B r4_package.py <build dir> <fbx out dir> <views dir> <scratch dir with scripts + README>
import sys, os, json, hashlib, shutil
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
BLD_IN, FBXD, VW, SRC = sys.argv[1:5]
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1'
PKG = os.path.join(GA, 'candidate-sample-cassette-p0'); BLD = PKG + '.building'
assert not os.path.exists(PKG), 'frozen package exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
shutil.copy2(os.path.join(FBXD, 'fbx', 'SM_W06I_SampleCassetteRack.fbx'), os.path.join(BLD, 'fbx', 'SM_W06I_SampleCassetteRack.fbx'))
shutil.copy2(os.path.join(BLD_IN, 'W06I_SampleCassetteRack.blend'), os.path.join(BLD, 'blend', 'W06I_SampleCassetteRack.blend'))
for f in ('build-report.json',): shutil.copy2(os.path.join(BLD_IN, f), os.path.join(BLD, 'data', f))
for f in ('fbx-report.json', 'coplanar-check.json'): shutil.copy2(os.path.join(FBXD, f), os.path.join(BLD, 'data', f))
shutil.copy2(os.path.join(VW, 'render-report.json'), os.path.join(BLD, 'data', 'render-report.json'))
for f in ('r1_build_bl.py', 'r2_fbx.py', 'r3_render.py', 'r4_package.py', 'k6_fbxio.py', 'c1_cam.py'): shutil.copy2(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
for v in ('industrial-hall-entry', 'industrial-hall-counter'):
    for s in ('before', 'after'): shutil.copy2(os.path.join(VW, '%s_%s_720.png' % (v, s)), os.path.join(BLD, 'views', '%s_%s_720.png' % (v, s)))
def pair(v, box, scale, out, cap):
    b = Image.open(os.path.join(VW, '%s_before_720.png' % v)).convert('RGB'); a = Image.open(os.path.join(VW, '%s_after_720.png' % v)).convert('RGB')
    if box: b, a = b.crop(box), a.crop(box)
    if scale != 1: b, a = b.resize((b.width * scale, b.height * scale), Image.LANCZOS), a.resize((a.width * scale, a.height * scale), Image.LANCZOS)
    w, h = b.size; o = Image.new('RGB', (w * 2 + 12, h + 40), (24, 26, 30)); o.paste(b, (0, 40)); o.paste(a, (w + 12, 40)); dr = ImageDraw.Draw(o)
    dr.text((10, 6), '现装（Counter716 实拍）· ' + cap, fill=(230, 230, 230), font=FONT); dr.text((w + 22, 6), 'B 样匣架 · CPU 合成预览 · ' + cap, fill=(230, 230, 230), font=FONT)
    o.save(os.path.join(BLD, 'views', out))
pair('industrial-hall-counter', None, 1, 'pair-counter-720.png', '交易站位 720p 原大')
pair('industrial-hall-entry', None, 1, 'pair-entry-720.png', '大厅入口 720p 原大')
pair('industrial-hall-counter', (460, 100, 820, 200), 3, 'crop-counter-3x.png', '交易站位局部放大 3 倍')
pair('industrial-hall-entry', (770, 395, 930, 440), 4, 'crop-entry-4x.png', '大厅入口局部放大 4 倍')
FR = json.load(open(os.path.join(FBXD, 'fbx-report.json'), encoding='utf-8'))
MOUNT = {"id": "industrial_exchange/interior/s01", "status": "proposal-prop", "asset": "/Game/Industrial495/Props/SM_W06I_SampleCassetteRack",
         "locationUeCm": FR['mount']['locationUeCm'], "xAxisUe": [1.0, 0.0, 0.0], "yAxisUe": [0.0, 1.0, 0.0], "zAxisUe": [0.0, 0.0, 1.0],
         "source": "ART-WORLD-06 candidate-sample-cassette-p0/fbx/SM_W06I_SampleCassetteRack.fbx", "sourceSha256": FR['sha256'], "interaction": None,
         "rule": "UE = location + (raw_y, raw_x, raw_z) (identity row axes, as rows 018 / 019)", "collision": "none (no auto collision on import, no contact box)",
         "placement": "back wall of the right counter 018: wall face y 11200 (row 006 SM_W06I_HallWalls), feet 1 mm off the wall; x -405..-227, z -40..0.1, depth <= 17.1 cm"}
json.dump(MOUNT, open(os.path.join(BLD, 'data', 'mount.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
BIND = {"schema": "w06-sample-cassette-binding/1", "brief": {"path": "Starship-Unreal-Lab/Automation/Evidence/IndustrialSampleSelection/claude-brief.md", "sha256": sha(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\IndustrialSampleSelection\claude-brief.md'), "choice": "B"},
        "fbx": {"file": "fbx/SM_W06I_SampleCassetteRack.fbx", "sha256": FR['sha256'], "triangles": FR['triangles'], "byZone": FR['byZone'], "lods": "one (static assembly)",
                "template": FR['template'], "import": "as the installed industrial pieces: import normals and tangents, no material creation, no auto collision; materials by slot name"},
        "slots": [{"index": 0, "slot": "MI_W06_Industrial_Frame", "material": "/Game/Industrial495/Materials/MI_W06_Industrial_Frame", "uv0": "flat patches of T_W06_Industrial: dark structure %s, trim steel %s, warm plate %s" % (FR['uv0']['dark'], FR['uv0']['trim'], FR['uv0']['plate'])},
                  {"index": 1, "slot": "MI_mat_0003", "material": "/Game/Wayfarer/Materials/Instances/MI_mat_0003", "note": "installed metal of the parts-rack props; shaft and clevis"}],
        "newMaterials": 0, "newTextures": 0, "mount": MOUNT, "rollback": "remove assembly row industrial_exchange/interior/s01 and the private mesh; no installed asset is replaced",
        "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False}}
json.dump(BIND, open(os.path.join(BLD, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.copy2(os.path.join(SRC, 'README-sample-cassette.md'), os.path.join(BLD, 'README.md'))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('R4_PACKAGE_OK', sha(os.path.join(PKG, 'SHA256SUMS.txt')), len(rows) + 1)

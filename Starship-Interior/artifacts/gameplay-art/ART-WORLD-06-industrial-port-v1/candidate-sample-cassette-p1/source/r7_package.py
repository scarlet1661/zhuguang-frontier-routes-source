# ART-WORLD-06 candidate-sample-cassette-p1 (Claude): package in <pkg>.building, SHA256SUMS, rename (freeze once).
# Usage: python -B r7_package.py <p1 scratch dir> <selection package dir (fit files)>
import sys, os, json, hashlib, shutil
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
S, SEL = sys.argv[1:3]
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1'
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\IndustrialSample739\720'
PKG = os.path.join(GA, 'candidate-sample-cassette-p1'); BLD = PKG + '.building'
assert not os.path.exists(PKG), 'frozen package exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); j = lambda *a: os.path.join(*a)
shutil.copy2(j(S, 'o1', 'fbx', 'SM_W06I_SampleCassetteRack.fbx'), j(BLD, 'fbx', 'SM_W06I_SampleCassetteRack.fbx'))
shutil.copy2(j(S, 'b1', 'W06I_SampleCassetteRack.blend'), j(BLD, 'blend', 'W06I_SampleCassetteRack.blend'))
for a, b in ((j(S, 'b1', 'build-report.json'), 'build-report.json'), (j(S, 'o1', 'fbx-report.json'), 'fbx-report.json'), (j(S, 'o1', 'coplanar-check.json'), 'coplanar-check.json'),
             (j(S, 'o1', 'contacts.json'), 'contacts.json'), (j(S, 'o1', 'fbx-diff.json'), 'fbx-diff.json'), (j(S, 'v1', 'compose-report.json'), 'compose-report.json'),
             (j(S, 'v1', 'metrics.json'), 'metrics.json'), (j(SEL, 'data', 'fit.json'), 'fit.json'), (j(SEL, 'data', 'fit-report.json'), 'fit-report.json')):
    shutil.copy2(a, j(BLD, 'data', b))
for f in ('r1_build_bl.py', 'r2_fbx.py', 'r5_contacts_bl.py', 'r6_fbxdiff.py', 'k1_common.py', 'k6_compose.py', 'k7_metrics.py', 'r7_package.py', 'k6_fbxio.py', 'c1_cam.py'): shutil.copy2(j(S, f), j(BLD, 'source', f))
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); VN = {'entry': '大厅入口', 'counter': '交易站位'}
def pair(a, b, capl, capr, out, scale=1, box=None):
    if box: a, b = a.crop(box), b.crop(box)
    if scale != 1: a, b = a.resize((a.width * scale, a.height * scale), Image.NEAREST), b.resize((b.width * scale, b.height * scale), Image.NEAREST)
    w, h = a.size; o = Image.new('RGB', (w * 2 + 12, h + 40), (24, 26, 30)); o.paste(a, (0, 40)); o.paste(b, (w + 12, 40)); d = ImageDraw.Draw(o); f = FONT if w >= 900 else FS
    d.text((10, 8), capl, fill=(230, 230, 230), font=f); d.text((w + 22, 8), capr, fill=(255, 214, 120), font=f); o.save(out)
for v in ('entry', 'counter'):
    real = Image.open(j(CAP, 'industrial-hall-%s.png' % v)).convert('RGB'); comp = Image.open(j(S, 'v1', 'p1_added_%s_720.png' % v)).convert('RGB')
    comp.save(j(BLD, 'views', 'p1_%s_720.png' % v))
    pair(real, comp, 'p0 · IndustrialSample739 实拍 · %s 720p 原大' % VN[v], 'p1 托块垫高 · 设计合成（CPU，几何取自本 FBX） · %s 720p 原大' % VN[v], j(BLD, 'views', 'pair-%s-720.png' % v))
    box, sc = ((686, 96, 786, 170), 4) if v == 'counter' else ((860, 392, 910, 430), 8)
    pair(real, comp, 'p0 实拍 · 放大 %d 倍' % sc, 'p1 设计合成 · 放大 %d 倍（仅示意）' % sc, j(BLD, 'views', 'zoom-%s-%dx.png' % (v, sc)), sc, box)
FR = json.load(open(j(S, 'o1', 'fbx-report.json'), encoding='utf-8')); P0 = j(GA, 'candidate-sample-cassette-p0')
MOUNT = json.load(open(j(P0, 'data', 'mount.json'), encoding='utf-8')); MOUNT['source'] = 'ART-WORLD-06 candidate-sample-cassette-p1/fbx/SM_W06I_SampleCassetteRack.fbx'; MOUNT['sourceSha256'] = FR['sha256']
MOUNT['placement'] = MOUNT['placement'].replace('z -40..0.1', 'z -40..7.0 (p1: clevis ear tops)')
json.dump(MOUNT, open(j(BLD, 'data', 'mount.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
B0 = json.load(open(j(P0, 'data', 'binding.json'), encoding='utf-8'))
BIND = {"schema": "w06-sample-cassette-binding/1", "version": "p1", "choice": {"selection": "selection-clevis-pose-p0 option 1 (riser block)", "selectionSha256Sums": sha(j(SEL, 'SHA256SUMS.txt'))},
        "brief": B0['brief'], "fbx": {"file": "fbx/SM_W06I_SampleCassetteRack.fbx", "sha256": FR['sha256'], "triangles": FR['triangles'], "byZone": FR['byZone'], "lods": "one (static assembly)",
        "template": FR['template'], "import": B0['fbx']['import']}, "slots": B0['slots'], "newMaterials": 0, "newTextures": 0, "mount": MOUNT,
        "replaces": {"package": "candidate-sample-cassette-p0", "fbxSha256": B0['fbx']['sha256'], "asset": "/Game/Industrial495/Props/SM_W06I_SampleCassetteRack (same asset, reimport)"},
        "rollback": "reimport candidate-sample-cassette-p0/fbx/SM_W06I_SampleCassetteRack.fbx (%s) to the same asset; or remove assembly row industrial_exchange/interior/s01 and the private mesh" % B0['fbx']['sha256'][:8],
        "flags": {"installed": False, "unrealVerified": False, "gpuVerified": False}}
json.dump(BIND, open(j(BLD, 'data', 'binding.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
shutil.copy2(j(S, 'README-p1.md'), j(BLD, 'README.md'))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('R7_PACKAGE_OK', sha(j(PKG, 'SHA256SUMS.txt')), len(rows) + 1, FR['sha256'][:8])

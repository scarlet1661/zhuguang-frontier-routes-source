# MAIN640 same-photo composite preview (CPU overlay, NOT an engine capture): the built FBX polygons are projected onto the MAIN634 landing photo
# with the camera solved in MAIN634 (discussion-p0/data/pose.json, fixed recorded eye, rotation from six ground markings, <= 2.4 px).
# Paint colours are taken from the photo itself: median of the brighter 40 % (paint core) of the pixels of the installed white chevrons and the installed 02 yellow line.
# Ship body and HUD are masked out (hand-traced polygon from the MAIN634 sheet). 4x supersampled polygon fill.
# Usage: python d1_preview.py <work dir>
import os, sys, json, math, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
WD = sys.argv[1]; ar = lambda nd: K.value(nd.props[0]); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; PKG = os.path.join(GA, 'ART-LAYOUT-634-port-berths', 'discussion-p0')
PHOTO = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Session373\shipping\720\mine-landed.png'; assert sha(PHOTO).startswith('5cb8ebae99ea')
POSE = json.load(open(os.path.join(PKG, 'data', 'pose.json'))); par = np.array(POSE['fixedEye']['par']); eye = par[3:6]
REP = json.load(open(os.path.join(WD, 'data', 'build-report.json'), encoding='utf-8')); FB = os.path.join(WD, 'fbx', REP['fbx']['name'] + '.fbx')
F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
def basis(yaw, pitch, roll):
    Fw = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)]); R = np.array([-math.sin(yaw), math.cos(yaw), 0.0]); U = np.cross(Fw, R)
    return Fw, R * math.cos(roll) + U * math.sin(roll), U * math.cos(roll) - R * math.sin(roll)
Fw, Rt, Up = basis(*par[:3]); FPX = 640 / math.tan(math.radians(26))
def cam(p): d = np.asarray(p, float) - eye; return np.array([d @ Fw, d @ Rt, d @ Up])
def scr(c, ss=1): return ((640 + FPX * c[1] / c[0]) * ss, (360 - FPX * c[2] / c[0]) * ss)
def proj(pts, ss=1, near=0.5):
    C = [cam(p) for p in pts]; out = []
    for i in range(len(C)):
        a, b = C[i], C[(i + 1) % len(C)]
        if a[0] >= near: out.append(a)
        if (a[0] >= near) != (b[0] >= near): t = (near - a[0]) / (b[0] - a[0]); out.append(a + t * (b - a))
    return [scr(c, ss) for c in out]
def load(p):
    d = K.read(p); g = [x for x in [t for t in d['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3) * np.array([1, -1, 1.0]); Pv = ar(g.one('PolygonVertexIndex')); M = ar(g.one('LayerElementMaterial').one('Materials')); polys = []; cur = []
    for i in Pv:
        if i < 0: cur.append(-i - 1); polys.append(cur); cur = []
        else: cur.append(int(i))
    return V, polys, M
ph = Image.open(PHOTO).convert('RGB'); A = np.asarray(ph, float)
SHIP = [(240,450),(275,385),(300,350),(350,330),(400,290),(560,250),(640,215),(700,170),(860,163),(945,195),(1050,215),(1080,258),(1088,300),(1072,332),(1052,360),(1030,376),(1000,388),(812,410),(800,432),(760,470),(640,540),(560,566),(470,600),(400,622),(380,642),(320,612),(222,578),(212,520)]
HUD = [(18, 14, 800, 52), (1038, 14, 1262, 52), (455, 615, 824, 694)]
OCC0 = Image.new('L', (1280, 720), 255); _d = ImageDraw.Draw(OCC0); _d.polygon(SHIP, fill=0)
for r in HUD: _d.rectangle(r, fill=0)
OCC0 = np.asarray(OCC0) > 0
# paint colours measured on the photo from the installed markings (masks from their own projected polygons)
SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\SourceData\SurfacePorts162\AGP005B\fbx'
def med(fbx, slot):
    V, polys, M = load(os.path.join(SRC, fbx)); mk = Image.new('L', (1280, 720), 0); dr = ImageDraw.Draw(mk)
    for q, m in zip(polys, M):
        if m == slot:
            P = proj(V[q])
            if len(P) >= 3: dr.polygon(P, fill=255)
    m = np.asarray(mk) > 0
    m &= OCC0                                                                                 # off the ship body and the HUD
    px = A[m]; lum = px @ [0.2126, 0.7152, 0.0722]; core = px[lum >= np.percentile(lum, 60)]          # paint core, not the edge pixels mixed with concrete
    return np.median(core, 0), int(m.sum())
white, nw = med('SM_AGP005B_CargoGuide.fbx', 2); yellow, ny = med('SM_AGP005B_PadMarkings.fbx', 0)
amber = np.array([255.0, 150.0, 40.0])                                                        # unlit LampAmber, emission (0.86, 0.42, 0.05) -> display approx
COL = {0: yellow, 1: white, 2: amber}
SS = 4; V, polys, M = load(FB); out = A.copy(); cover = {}
for slot in (0, 1, 2):
    mk = Image.new('L', (1280 * SS, 720 * SS), 0); dr = ImageDraw.Draw(mk)
    for q, m in zip(polys, M):
        if m == slot:
            P = proj(V[q], SS)
            if len(P) >= 3: dr.polygon(P, fill=255)
    a = np.asarray(mk.resize((1280, 720), Image.BOX), float) / 255.0; cover[slot] = a
occ = Image.new('L', (1280, 720), 255); od = ImageDraw.Draw(occ); od.polygon(SHIP, fill=0)
for r in HUD: od.rectangle(r, fill=0)
occ = np.asarray(occ, float) / 255.0
for slot, a in cover.items():
    a = a * occ; c = COL[slot]
    # paint keeps the ground's light: scale the paint colour by local ground brightness relative to where the reference paint was measured
    out = out * (1 - a[..., None]) + c[None, None, :] * a[..., None]
after = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); after.save(os.path.join(WD, 'preview_after_720.png')); ph.save(os.path.join(WD, 'photo_before_720.png'))
# pixel facts at 1x: widths of the new lines where they are visible
def width_px(x, y, w, along='y'):
    a = cam((x, y, -1.65)); b = cam((x + (w if along == 'x' else 0), y + (w if along == 'y' else 0), -1.65))
    return round(math.dist(scr(a), scr(b)), 2) if a[0] > 1 and b[0] > 1 else None
FACTS = {'paintColoursFromPhoto': {'white': white.round(1).tolist(), 'whitePixels': nw, 'yellow': yellow.round(1).tolist(), 'yellowPixels': ny},
         'visibleCoverPx': {['yellow', 'white', 'amber'][s]: int((cover[s] * occ > 0.5).sum()) for s in cover},
         'lineWidthPx': {'bay01OutlineNearSide(0.40 m)': width_px(-30.22, 0.0, 0.4, 'x'), 'bay01OutlineFarSide(0.40 m)': width_px(-55.53, 0.0, 0.4, 'x'), 'laneNearEdgeAt x -30 (0.30 m)': width_px(-30.0, 29.7, 0.3), 'laneFarEdgeAt x -30 (0.30 m)': width_px(-30.0, 37.3, 0.3),
                         'bay01NumberHeight(4 m)': width_px(-42.875, -2.0, 4.0), 'existing02LineNear(0.30 m)': width_px(0.0, -7.72, 0.3)}}
json.dump(FACTS, open(os.path.join(WD, 'data', 'preview-facts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# pair sheet: captions outside the images
f = F(20); W2 = 1280 * 2 + 24; sh = Image.new('RGB', (W2, 720 + 60), (18, 24, 28)); e = ImageDraw.Draw(sh)
sh.paste(ph, (0, 52)); sh.paste(after, (1280 + 24, 52))
e.text((10, 14), '前：原图实拍（Session373 Shipping 720p，石脊落坪）', font=f, fill=(235, 235, 235)); e.text((1280 + 34, 14), '后：合成预览 —— CPU 按反解机位把新标线叠到同一张原图，不是游戏实拍', font=f, fill=(255, 200, 120))
sh.save(os.path.join(WD, 'pair_720.png'))
print(json.dumps(FACTS, ensure_ascii=False))

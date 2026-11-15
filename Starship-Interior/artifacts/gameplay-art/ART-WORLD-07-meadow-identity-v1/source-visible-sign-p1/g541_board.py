# ART-WORLD-07 candidate-visible-sign-p0 (Claude, MAIN541): the single 720p CPU three-state layout board. Rows = shortage / restoring / recovered /
# unknown (title + status hidden), columns = the three fixed stands. Each cell is a TRUE-SCALE crop of the 1280 x 720 first-person frame (FOV 76,
# eye feet + 168, aimed at the sign centre), rendered with 4 x 4 supersampling and box-filtered back to 720p pixels - no enlargement, so glyph
# legibility is not overstated. Scene = current meadow parts (w07c_scene) flat-shaded with their manifest material colours; glyphs unlit in the
# installed label colour (originalLayout.color of text_wpart_02322). CPU layout evidence only - not native / GPU readability.
# Usage: python g541_board.py <scene.npz> <gate.json> <build dir> <out png>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
NPZ, GATE, BUILD, OUTP = sys.argv[1:5]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-greenhouse-sign-main541.json')); MT = CT['main']['mount']; C = np.array(MT['centreWorldCm'], float)
MAN = jl(os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'import-manifest.json')); MP = {p['id']: p for p in MAN['parts']}; MAT = {m['id']: m for m in MAN['materials']}
LCOL = np.array([0.7607843279838562, 0.7803921699523926, 0.7490196228027344])                       # contract MAIN534 originalLayout.color of the installed label
Z = np.load(NPZ, allow_pickle=True); TR, OWN = Z['tris'].astype(float), Z['owner']; G = jl(GATE); B = jl(os.path.join(BUILD, 'build-report.json'))
AX = np.diag([100.0, -100.0, 100.0])
def glyph(key):
    doc = K.read(os.path.join(BUILD, B['meshes'][key]['fbx'])); g = [o for o in [n for n in doc['top'] if n.name == 'Objects'][0].kids if o.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(P < 0, -P - 1, P); return (C + V @ AX.T)[cor.reshape(-1, 3)]
GL = {k: glyph(k) for k in B['meshes']}
L = np.array([0.25, -0.55, 0.8]); L /= np.linalg.norm(L)
def col_of(o):
    if o not in MP: return np.array([.5, .5, .5])
    m = MAT.get(MP[o]['slots'][0]); c = m['color'] if m else {'r': .5, 'g': .5, 'b': .5}; return np.array([c['r'], c['g'], c['b']])
SCOL = np.array([col_of(o) for o in OWN]); nrm = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
SHADE = SCOL * (0.45 + 0.55 * np.abs(nrm @ L))[:, None]
W, H, SS, FOV = 1280, 720, 4, 76.0; CW, CH = 412, 150
def cam(eye):
    f = C - eye; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); foc = (W / 2) / math.tan(math.radians(FOV / 2)); return f, r, u, foc
def raster(eye, tris, cols, x0, y0, zb, cb, bias=0.0):
    f, r, u, foc = cam(eye); s = SS; fo = foc * s
    for t, c in zip(tris, cols):
        Cs = np.stack([(t - eye) @ r, (t - eye) @ u, (t - eye) @ f], 1)
        if Cs[:, 2].min() < 10: continue
        X = (W / 2) * s + fo * Cs[:, 0] / Cs[:, 2] - x0 * s; Y = (H / 2) * s - fo * Cs[:, 1] / Cs[:, 2] - y0 * s; Zc = Cs[:, 2] - bias
        a0, a1 = int(max(0, math.floor(X.min()))), int(min(CW * s - 1, math.ceil(X.max()))); b0, b1 = int(max(0, math.floor(Y.min()))), int(min(CH * s - 1, math.ceil(Y.max())))
        if a0 > a1 or b0 > b1: continue
        den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
        if abs(den) < 1e-12: continue
        xs, ys = np.meshgrid(np.arange(a0, a1 + 1) + .5, np.arange(b0, b1 + 1) + .5)
        l1 = ((Y[1] - Y[2]) * (xs - X[2]) + (X[2] - X[1]) * (ys - Y[2])) / den; l2 = ((Y[2] - Y[0]) * (xs - X[2]) + (X[0] - X[2]) * (ys - Y[2])) / den; l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any(): continue
        zz = 1 / (l1 / Zc[0] + l2 / Zc[1] + l3 / Zc[2]); sub = zb[b0:b1 + 1, a0:a1 + 1]; cs = cb[b0:b1 + 1, a0:a1 + 1]; w = m & (zz < sub); sub[w] = zz[w]; cs[w] = c
cells, info = {}, []
STATES = [('Shortage', '等待泵件'), ('Restoring', '配件安装中'), ('Recovered', '生产已恢复'), ('Unknown', '未知：隐藏')]
for vi, v in enumerate(G['views']):
    eye = np.array(v['eyeWorldCm'], float); f, r, u, foc = cam(eye)
    corners = [C + sx * MT['widthCm'] / 2 * np.array(MT['textRightWorld']) + sy * MT['heightCm'] / 2 * np.array([0, 0, 1.0]) for sx in (-1, 1) for sy in (-1, 1)]
    pj = np.array([[W / 2 + foc * ((p - eye) @ r) / ((p - eye) @ f), H / 2 - foc * ((p - eye) @ u) / ((p - eye) @ f)] for p in corners]); cx, cy = pj.mean(0)
    x0, y0 = int(round(cx - CW / 2)), int(round(cy - CH / 2)); bg_z = np.full((CH * SS, CW * SS), np.inf); bg_c = np.zeros((CH * SS, CW * SS, 3)) + [.02, .02, .025]
    near = np.linalg.norm(TR.mean(1) - C, axis=1) < 4000; raster(eye, TR[near], SHADE[near], x0, y0, bg_z, bg_c)
    info.append({'stand': v['stand'], 'cropOriginPx720': [x0, y0], 'signRectPx720': [pj.min(0).round(1).tolist(), pj.max(0).round(1).tolist()]})
    for key, _ in STATES:
        zb, cb = bg_z.copy(), bg_c.copy()
        if key != 'Unknown':
            for k in ('Title', key): raster(eye, GL[k], [LCOL] * len(GL[k]), x0, y0, zb, cb, bias=0.3)
        img = cb.reshape(CH, SS, CW, SS, 3).mean((1, 3)); cells[(vi, key)] = np.clip(img, 0, 1)
board = Image.new('RGB', (1280, 720), (14, 15, 18)); d = ImageDraw.Draw(board); FONT = os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'NotoSansSC.ttf')
fb = ImageFont.truetype(FONT, 15); fs = ImageFont.truetype(FONT, 12)
d.text((8, 4), 'MAIN541 三号温室状态牌 · CPU 三态排版总表（每格为 720p 真实像素裁切，未放大；非原生 / 非 GPU 可读性证明）', font=fb, fill=(230, 230, 230))
for vi, v in enumerate(G['views']):
    x = 4 + vi * (CW + 14); dist = float(np.linalg.norm(C - np.array(v['eyeWorldCm']))) / 100
    d.text((x, 26), '%s · 脚底泊位 (%d, %d) · %.1f m' % (['气闸出口', '气闸到仓库门中途', '仓库门前'][vi], v['feetBerthCm'][0], v['feetBerthCm'][1], dist), font=fs, fill=(200, 200, 200))
    for si, (key, label) in enumerate(STATES):
        y = 44 + si * (CH + 19); board.paste(Image.fromarray((cells[(vi, key)] * 255 + .5).astype(np.uint8)), (x, y + 14)); d.text((x, y), label, font=fs, fill=(255, 210, 120))
board.save(OUTP); json.dump(info, open(os.path.splitext(OUTP)[0] + '.json', 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('BOARD', OUTP, info)

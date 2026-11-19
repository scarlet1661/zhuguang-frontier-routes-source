# MAIN670 same-exposure estimate (Claude). The cover, its seat frame and seams lie on the deck-009 top plane (z -2.05, display 0.5-1 cm proud), so they get
# the deck's own light: after = real x albedo_after / albedo_before per pixel (linear), 4x4 sub-samples per pixel, only where the real frame shows deck 009.
# Albedo before = T_W10_Deck_BC x MI_W13_MineDeck tint at the installed deck UV (candidate-decks-p0 DeckNorth top face, fitted linear map); after: cover =
# the same deck page with the UV turned 90 deg and shifted, frame = W11 page mid-dark grey (MI_W11_MineFrame region), seam / lift slots = W11 dark swatch.
# Usage: python b1_estimate.py <comparison.json> <idmap.npz> <real png> <design json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image
CAMJ, IDM, REAL, DES, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'
cam = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['berth-wide']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
D = json.load(open(DES, encoding='utf-8')); Z = D['deckTopM']
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - 0.055)
DBC = lin(np.asarray(Image.open(os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1', 'candidate-decks-p0', 'textures', 'T_W10_Deck_BC.png')).convert('RGB'), float) / 255) * np.array([1.38, 1.27, 1.12])
# installed deck UV on the 009 top face: fit uv = A [x y 1] from the candidate DeckNorth FBX (row (15, 99.5, -2.05) m, raw (y, x, z) cm)
d = K.read(os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-decks-p0', 'fbx', 'SM_W04_Mine_DeckNorth.fbx')); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; av = lambda n: K.value(n.props[0])
V = av(g.one('Vertices')).reshape(-1, 3); P = av(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3); lu = g.one('LayerElementUV'); UVc = av(lu.one('UV')).reshape(-1, 2)[av(lu.one('UVIndex'))].reshape(-1, 3, 2)
S = (np.array([1500.0, 9950.0, -205.0]) + V[:, [1, 0, 2]]) / 100.0; top = [i for i, t in enumerate(T) if np.allclose(S[t][:, 2], Z, atol=1e-3)]
X = np.concatenate([S[T[i]][:, :2] for i in top]); Yuv = np.concatenate([UVc[i] for i in top]); A_ = np.linalg.lstsq(np.c_[X, np.ones(len(X))], Yuv, rcond=None)[0]; fitErr = float(np.abs(np.c_[X, np.ones(len(X))] @ A_ - Yuv).max())
def tex(img, uv):
    h, w, _ = img.shape; u = (uv[..., 0] % 1) * w; v = (1 - uv[..., 1] % 1) * h; return img[np.clip(v.astype(int), 0, h - 1), np.clip(u.astype(int), 0, w - 1)]
deckUV = lambda xy: np.c_[xy, np.ones(len(xy))] @ A_
cx, cy = D['center']; cw, ch = D['cover']; fw_ = D['frame']; sw = D['seam']
FR, SM, SL = np.array(D['frameAlbedo']), np.array(D['seamAlbedo']), np.array(D['seamAlbedo'])
def region(xy):                                                                  # 0 deck, 1 seat frame, 2 seam, 3 cover, 4 lift slot
    dx, dy = np.abs(xy[:, 0] - cx), np.abs(xy[:, 1] - cy); r = np.zeros(len(xy), np.int8)
    r[(dx <= cw / 2 + sw + fw_) & (dy <= ch / 2 + sw + fw_)] = 1; r[(dx <= cw / 2 + sw) & (dy <= ch / 2 + sw)] = 2; r[(dx <= cw / 2) & (dy <= ch / 2)] = 3
    for sx in D['liftSlotsX']:
        r[(r == 3) & (np.abs(xy[:, 0] - (cx + sx)) <= D['liftSlot'][0] / 2) & (np.abs(xy[:, 1] - cy) <= D['liftSlot'][1] / 2)] = 4
    return r
def albedo(xy, after):
    a = tex(DBC, deckUV(xy))
    if not after: return a
    r = region(xy); c = xy - [cx, cy]; uvc = deckUV(np.c_[cx - c[:, 1], cy + c[:, 0]] + D['coverUvShiftM'])   # cover: deck page turned 90 deg + shifted
    a[r == 3] = tex(DBC, uvc)[r == 3]; a[r == 1] = FR; a[(r == 2) | (r == 4)] = SM; return a
I = np.load(IDM); NM = I['NAME']; X0, Y0, X1, Y1 = I['box']
REALI = np.asarray(Image.open(REAL).convert('RGB'), float) / 255; OUTI = REALI.copy(); n = 4; off = (np.arange(n) + 0.5) / n
# pixel window around the cover
corners = [[cx + sx * (cw / 2 + sw + fw_), cy + sy * (ch / 2 + sw + fw_), Z] for sx in (-1, 1) for sy in (-1, 1)]
def pj(p):
    q = np.asarray(p) - E; z = q @ FW; return 640 + q @ RT / z * FPX, 360 - q @ UP / z * FPX
pc = np.array([pj(p) for p in corners]); bx0, by0 = np.floor(pc.min(0)).astype(int) - 2; bx1, by1 = np.ceil(pc.max(0)).astype(int) + 2
cnt = {}; skipped = 0
for y in range(by0, by1 + 1):
    for x in range(bx0, bx1 + 1):
        if NM[y - Y0, x - X0] != '009': continue
        sub = np.array([[x + a_, y + b_] for b_ in off for a_ in off]); dr = FW[None] + RT[None] * ((sub[:, 0:1] - 640) / FPX) - UP[None] * ((sub[:, 1:2] - 360) / FPX)
        t = (Z - E[2]) / dr[:, 2]; xy = (E[None] + dr * t[:, None])[:, :2]
        rg = region(xy)
        if not rg.any(): continue
        ab = albedo(xy, False).mean(0); aa = albedo(xy, True).mean(0)
        OUTI[y, x] = srgb(lin(REALI[y, x]) * aa / ab); k = int(np.bincount(rg, minlength=5).argmax()); cnt[k] = cnt.get(k, 0) + 1
Image.fromarray(np.round(np.clip(OUTI, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'berth-wide_after_720.png'))
Image.fromarray(np.round(REALI * 255).astype(np.uint8)).save(os.path.join(OUT, 'berth-wide_before_720.png'))
rep = {'deckUvFitMaxErr': fitErr, 'deckUvMap': A_.tolist(), 'pixelWindow': [int(bx0), int(by0), int(bx1), int(by1)], 'dominantRegionPixels': {['deck', 'frame', 'seam', 'cover', 'slot'][k]: v for k, v in sorted(cnt.items())},
       'projectedCorners': np.round(pc, 1).tolist()}
json.dump(rep, open(os.path.join(OUT, 'estimate.json'), 'w'), indent=1); print(json.dumps(rep))
box = (max(0, bx0 - 60), max(0, by0 - 30), bx1 + 60, by1 + 30); w, h = box[2] - box[0], box[3] - box[1]; Zm = 5
sh = Image.new('RGB', (2 * w * Zm + 20, h * Zm + h + 20), (90, 90, 90))
for j, p in enumerate(('berth-wide_before_720.png', 'berth-wide_after_720.png')):
    im = Image.open(os.path.join(OUT, p)).convert('RGB').crop(box); sh.paste(im.resize((w * Zm, h * Zm), Image.NEAREST), (j * (w * Zm + 20), 0)); sh.paste(im, (j * (w + 20), h * Zm + 10))
sh.save(os.path.join(OUT, 'chk.png'))

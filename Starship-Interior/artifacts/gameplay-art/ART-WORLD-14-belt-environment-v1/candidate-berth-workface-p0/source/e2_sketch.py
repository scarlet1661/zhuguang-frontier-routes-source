import json, math, sys, numpy as np
from PIL import Image, ImageDraw
E = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'; C = E + r'\Transfer622\clear'; O = sys.argv[1]
V = []; F = []
for l in open(C + r'\NorthMouth.obj'):
    p = l.split()
    if p and p[0] == 'v': V.append([float(x) for x in p[1:4]])
    if p and p[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in p[1:]])
V = np.array(V); F = np.array(F); J = json.load(open(O + r'\w\data\carve.json', encoding='utf-8')); Z = np.load(O + r'\w\data\carve.npz'); PT = {int(k): p for k, p in zip(Z['keys'], Z['pts'])}; DOM = set(J['domainFaces'])
cam = json.load(open(E + r'\Rim621\comparison.json', encoding='utf-8-sig'))['cameras']['berth-wide']; eye = np.array(cam['eye']); fw, rt, up = [np.array(x) for x in cam['basis']]; fpx = 640 / math.tan(math.radians(26))
L = np.array([0.45, -0.75, 0.5]); L /= np.linalg.norm(L)
def draw(tris, cols, name, x0=640, y0=40, x1=1000, y1=260, sc=3.0):
    im = Image.new('RGB', (int((x1 - x0) * sc), int((y1 - y0) * sc)), (18, 20, 24)); dr = ImageDraw.Draw(im); items = []
    for P, col in zip(tris, cols):
        d = P - eye; z = d @ fw
        if (z < 1).any(): continue
        q = np.stack([640 + fpx * (d @ rt) / z, 360 - fpx * (d @ up) / z], -1); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
        sh = 0.25 + 0.75 * max(0.0, float(n @ L)); items.append((z.mean(), [((a - x0) * sc, (b - y0) * sc) for a, b in q], tuple(int(c * sh) for c in col)))
    for _, pts, col in sorted(items, key=lambda x: -x[0]): dr.polygon(pts, fill=col, outline=tuple(max(0, c - 40) for c in col))
    return im
base = [V[F[f]] for f in range(len(F)) if f not in DOM]; bcol = [(150, 150, 150)] * len(base)
old = [V[F[f]] for f in sorted(DOM)]; ocol = [(120, 160, 210)] * len(old)
new = [np.array([PT[k] for k in t['chart']]) for t in J['triangles']]; ncol = [((210, 180, 130) if t['slot'] == 0 else (120, 160, 210)) if t['cutter'] else (120, 160, 210) for t in J['triangles']]
a = draw(base + old, bcol + ocol, 'before'); b = draw(base + new, bcol + ncol, 'after')
s = Image.new('RGB', (a.width, a.height * 2 + 8)); s.paste(a, (0, 0)); s.paste(b, (0, a.height + 8)); s.save(O + r'\sketch_before_after.png'); print(s.size)

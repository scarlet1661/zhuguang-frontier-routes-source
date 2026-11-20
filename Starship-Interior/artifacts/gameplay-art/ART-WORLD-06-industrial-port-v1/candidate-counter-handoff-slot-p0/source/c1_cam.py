# Industrial port trade counter slot (Claude): cameras of the two Review502 720p frames (fixed observer eye -> target, FOV fitted) and an
# edge overlay of the installed counters (interior/018, /019) + backboard (interior/010) to verify the fit.
# Pieces: UE = location + (raw_y, raw_x, raw_z) (WayfarerStationInterior.cpp pose = MakeFromXZ(X,Z) * 90 deg about Z; identity axes).
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'
CAP = LAB + r'\Automation\Evidence\Review502\client\terminal\shipping\720'
CTR = GA + r'\ART-WORLD-06-industrial-port-v1\candidate-counter-material-p0\fbx\SM_W06I_Counter.fbx'; BKB = GA + r'\ART-WORLD-06-industrial-port-v1\candidate-counter-material-p0\fbx\SM_W06I_CounterBackboard.fbx'
VIEWS = {'entry': dict(file='industrial-hall-entry.png', eye=(0, 9960, 4.5), target=(0, 10905, 54.5)), 'counter': dict(file='industrial-hall-counter.png', eye=(-316, 10710, 4.5), target=(-316, 10940, -65.5))}
ROWS = {'018': (-316.0, 10950.0, -165.0), '019': (316.0, 10950.0, -165.0)}; BROW = (0.0, 11198.0, 120.0)
def readfbx(p):
    d = F_.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; a = lambda nd: F_.value(nd.props[0])
    V = a(g.one('Vertices')).reshape(-1, 3); P = a(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; return V, P.reshape(-1, 3), d, g
def toue(Vraw, loc): return np.asarray(loc) + Vraw[:, [1, 0, 2]]
def basis(eye, tgt):
    f = np.asarray(tgt, float) - eye; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); return f, r, u   # UE left-handed: right = up x forward
def proj(P, eye, tgt, fov):
    f, r, u = basis(eye, tgt); c = np.asarray(P) - eye; z = c @ f; F = 640 / np.tan(np.radians(fov / 2))
    return np.stack([640 + F * (c @ r) / z, 360 - F * (c @ u) / z], -1), z
def scene():
    Vc, Tc, _, _ = readfbx(CTR); Vb, Tb, _, _ = readfbx(BKB)
    return {'018': toue(Vc, ROWS['018'])[Tc], '019': toue(Vc, ROWS['019'])[Tc], '010': toue(Vb, BROW)[Tb]}
if __name__ == '__main__':
    S = scene()
    for name, vw in VIEWS.items():
        im = Image.open(os.path.join(CAP, vw['file'])).convert('RGB'); sheets = []
        for fov in (70, 75, 80, 85, 90):
            c = im.copy(); dr = ImageDraw.Draw(c)
            for k, T in S.items():
                xy, z = proj(T.reshape(-1, 3), np.array(vw['eye'], float), vw['target'], fov); xy = xy.reshape(-1, 3, 2); z = z.reshape(-1, 3)
                for t, zz in zip(xy, z):
                    if (zz > 1).all(): dr.line([tuple(t[0]), tuple(t[1]), tuple(t[2]), tuple(t[0])], fill=(255, 0, 255))
            dr.text((10, 60), 'fov %d' % fov, fill=(255, 0, 0)); sheets.append(c.resize((640, 360)))
        out = Image.new('RGB', (1280, 1080)); [out.paste(s, ((i % 2) * 640, (i // 2) * 360)) for i, s in enumerate(sheets)]; out.save(os.path.join(HERE, 'fov_%s.png' % name))

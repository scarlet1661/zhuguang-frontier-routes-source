# Qinghe service desk (Claude): same-camera composite of the added parts into the MAIN718 c03-surface-arrival 720p frame.
# Camera = the desk-frame pose fitted on the desk's own corners (pose.json, FOV 52, rms < 1 px). Occluders: the installed desk box; the ship
# region (pixels the real frame shows as hull) is protected by a mask drawn from the frame (ship pixels are never painted over).
# Shading = measured real-frame colours per (material family, face orientation) (samples.json): up / +X / -Y faces of the installed desk,
# yellow and teal references on the pad for the painted parts, scaled by the desk's own face-orientation ratios. Faces the camera cannot see
# are culled. 4x4 supersampling; unchanged pixels stay bit-identical.
# Usage: python e2_composite.py <parts npz> <out png>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(os.path.join(HERE, 'pose.json'))); SM = json.load(open(os.path.join(HERE, 'samples.json')))
IMG = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Mechanisms718\normal-r1\shipping\720\c03-surface-arrival.png'
D = np.load(sys.argv[1]); T, S, N = D['T'], D['S'], D['N']; OUT = sys.argv[2]
im = np.asarray(Image.open(IMG).convert('RGB'), float) / 255; LIN = im ** 2.2
yaw, pitch = np.radians(P['yawDeg']), np.radians(P['pitchDeg']); cam = np.array(P['cameraDeskCm'])
f = np.array([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)]); r = np.array([-np.sin(yaw), np.cos(yaw), 0.0]); u = np.cross(f, r); u = u if u[2] > 0 else -u
SS = 4; W, H = 1280 * SS, 720 * SS; FO = 640 / np.tan(np.radians(26)) * SS
# installed desk box as occluder
desk = np.array([[x, y, z] for x in (-35, 35) for y in (-40, 40) for z in (0, 190.5)], float)
def boxtris(v):
    q = [[0, 2, 6, 4], [1, 5, 7, 3], [0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6]]; out = []
    for a, b, c, d in q: out += [v[[a, b, c]], v[[a, c, d]]]
    return np.array(out)
TD = boxtris(desk)
lin = lambda c: (np.array(c) / 255) ** 2.2
top, back, side = lin(SM['deskTop']), lin(SM['deskBackPlusX']), lin(SM['deskSideMinusY'])
rb, rs = back / np.maximum(top, 1e-6), side / np.maximum(top, 1e-6)            # orientation ratios of the installed desk (per channel)
up_col = {0: top, 1: top * 1.15, 4: lin(SM['padYellowLine']), 6: lin(SM['tealMarker'])}
def colour(slot, n):
    base = up_col.get(int(slot), top)
    if n[2] > 0.5: return base
    if n[0] > 0.5: return base * rb
    if n[1] < -0.5: return base * rs
    return base * rs * 0.6
depth = np.full((H, W), np.inf); col = np.zeros((H, W, 3)); own = np.zeros((H, W), np.int8)
def raster(tris, colours, tag):
    for t, cl in zip(tris, colours):
        cpos = t - cam; z = cpos @ f
        if (z <= 1).any(): continue
        xy = np.stack([W / 2 + FO * (cpos @ r) / z, H / 2 - FO * (cpos @ u) / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(0) - .5).astype(int)); hi = np.minimum([W - 1, H - 1], np.floor(xy.max(0) - .5).astype(int))
        if (hi < lo).any(): continue
        a, b, c = xy; uu, vv = b - a, c - a; det = uu[0] * vv[1] - uu[1] * vv[0]
        if abs(det) < 1e-9: continue
        yy, xx = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
        s = (px * vv[1] - py * vv[0]) / det; tt = (uu[0] * py - uu[1] * px) / det; ins = (s >= 0) & (tt >= 0) & (s + tt <= 1)
        dd = np.where(ins, 1 / ((1 - s - tt) / z[0] + s / z[1] + tt / z[2]), np.inf); cur = depth[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]; win = dd < cur
        cur[win] = dd[win]; col[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1][win] = cl; own[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1][win] = tag
raster(TD, [np.zeros(3)] * len(TD), 1)
vis = ((cam - T.mean(1)) * N).sum(1) > 0
raster(T[vis], [colour(s, n) for s, n in zip(S[vis], N[vis])], 2)
# ship mask: hull pixels of the real frame right of the desk (bright hull panels and its dark outline region) - conservative polygon
from PIL import ImageDraw
mask = Image.new('L', (1280, 720), 0); ImageDraw.Draw(mask).polygon([(318, 520), (322, 462), (352, 352), (380, 345), (600, 250), (800, 190), (950, 200), (1000, 280), (920, 380), (760, 450), (560, 535)], fill=255)
ship = np.asarray(mask) > 0
cov = (own == 2).reshape(720, SS, 1280, SS).mean((1, 3)); newc = col.reshape(720, SS, 1280, SS, 3).sum((1, 3)) / np.maximum((own == 2).reshape(720, SS, 1280, SS).sum((1, 3)), 1)[..., None]
cov = np.where(ship, 0, cov)
aft = LIN * (1 - cov[..., None]) + newc * cov[..., None]
disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
A8 = np.where((cov > 0)[..., None], disp(aft), disp(LIN)); Image.fromarray(A8).save(OUT)
B8 = disp(LIN); dd = np.abs(A8.astype(int) - B8.astype(int)).sum(2); yy, xx = np.nonzero(dd > 2)
ys, xs = np.nonzero(cov > 0.5)
print(json.dumps(dict(changedPx=int((dd > 2).sum()), bbox=[int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())] if len(xx) else None,
                      partsBbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, shipMaskedPx=int(((own == 2).reshape(720, SS, 1280, SS).mean((1, 3)) > 0)[ship].sum()))))

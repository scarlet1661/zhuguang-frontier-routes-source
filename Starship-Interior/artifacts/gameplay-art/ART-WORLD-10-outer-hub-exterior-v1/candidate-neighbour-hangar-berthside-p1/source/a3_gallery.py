# MAIN646 berth-side increment for the 北辰 neighbour hangar (Claude): a stair / observation tower at the junction of the east back wall and the short bridge
# (north of the bridge) and a roof-level maintenance gallery running west along the north roof edge with a portal frame every 6 m. Everything sits OUTSIDE
# the locked P0 volume: west ship door, 37 x 20 x 12 m clear, bridge contact and S0 unchanged; one ship entrance. Same W04 kit, slots and pivot as P0
# (opening floor centre (-149, 60, -2.05) m) -> a separate mesh mounted with the P0 transform; P0 stays untouched.
# Also: visibility of every frame from the MAIN646 berth-after eye (ray cast against the installed station + the P0 hangar).
# Usage: python a3_gallery.py <scene dir> <P0 hangar dir> <out dir>
import sys, os, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; W04S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'source'); sys.path.insert(0, W04S); import w04_kit as WK
SCN, HG, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
L0 = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8')); SLOTS = L0['slots']; ST, DK, PN = SLOTS; PIVOT_M = tuple(L0['pivotSiteM']); cm = lambda v: tuple(float(x) * 100.0 for x in v)
X0, X1, Y0, Y1 = L0['dimensions']['outer']; DECK = L0['dimensions']['deckTopM']; ROOF_TOP = L0['dimensions']['roofUndersideM'] + 1.0
PARTS = {}
def part(n, what): p = WK.Piece(n, SLOTS, pivot=cm(PIVOT_M), what=what); PARTS[n] = p; return p
def span(p, lo, hi, s): p.span(cm(lo), cm(hi), s)
TW = (-110.4, -106.4, 68.4, 72.4); TOP = ROOF_TOP + 3.0
p = part('Tower', 'stair / observation tower beside the bridge end, from the deck up to the roof gallery; dark observation windows facing the berth')
span(p, (TW[0], TW[2], DECK), (TW[1], TW[3], TOP), ST)
span(p, (TW[1], TW[2] + 0.6, DECK + 4.5), (TW[1] + 0.05, TW[3] - 0.6, DECK + 6.5), DK); span(p, (TW[0] + 0.6, TW[2] - 0.05, DECK + 4.5), (TW[1] - 0.6, TW[2], DECK + 6.5), DK)
span(p, (TW[1], TW[2] + 0.6, DECK + 10.0), (TW[1] + 0.05, TW[3] - 0.6, DECK + 12.0), DK); span(p, (TW[0] + 0.6, TW[2] - 0.05, DECK + 10.0), (TW[1] - 0.6, TW[2], DECK + 12.0), DK)
p = part('Door_Panel', 'personnel door panel on the back wall at the bridge end (dark, 4 x 4 m, proud 5 cm); P0 wall itself unchanged')
span(p, (X1, 63.0, DECK), (X1 + 0.05, 67.0, DECK + 4.0), DK)
p = part('Gallery_Deck', 'roof-edge maintenance walkway, 2 m wide, from the tower west to above the ship door')
span(p, (X0, 69.0, ROOF_TOP + 0.02), (TW[0], 71.0, ROOF_TOP + 0.3), ST)
FR = [round(X1 - 1.0 - 6.0 * k, 2) for k in range(7)]                                        # -112 ... -148
p = part('Gallery_Frames', 'seven portal frames every 6 m along the hangar depth (posts 0.5 m, beam 0.5 m, 3 m tall above the walkway)')
for x in FR:
    span(p, (x - 0.25, 69.0, ROOF_TOP + 0.3), (x + 0.25, 69.5, ROOF_TOP + 3.3), ST); span(p, (x - 0.25, 70.5, ROOF_TOP + 0.3), (x + 0.25, 71.0, ROOF_TOP + 3.3), ST)
    span(p, (x - 0.25, 69.0, ROOF_TOP + 3.3), (x + 0.25, 71.0, ROOF_TOP + 3.8), ST)
arr = {}
for n, pc in PARTS.items(): V, F, S = pc.arrays(); arr[n + '__V'] = V; arr[n + '__F'] = F; arr[n + '__S'] = S
np.savez_compressed(os.path.join(OUT, 'parts.npz'), **arr); GT = np.concatenate([pc.tris_ue() / 100.0 for pc in PARTS.values()]); np.save(os.path.join(OUT, 'gallery_tris_m.npy'), GT)
# ---------------------------------------------------------------- locks
inner = L0['dimensions']['inner']; gv = GT.reshape(-1, 3)
inside_clear = int(((gv[:, 0] > inner[0] + 1e-6) & (gv[:, 0] < inner[1] - 1e-6) & (gv[:, 1] > inner[2] + 1e-6) & (gv[:, 1] < inner[3] - 1e-6) & (gv[:, 2] > DECK + 1e-6) & (gv[:, 2] < L0['dimensions']['roofUndersideM'] - 1e-6)).sum())
west_door = int(((gv[:, 0] < X0 + 0.5) & (gv[:, 2] < DECK + L0['dimensions']['openingClearM']['height'])).sum())
bridge = (X1, -104.0, 62.0, 68.0); on_bridge = int(((gv[:, 0] > bridge[0] + 0.05) & (gv[:, 0] < bridge[1]) & (gv[:, 1] > bridge[2]) & (gv[:, 1] < bridge[3]) & (gv[:, 2] < DECK + 3.0)).sum())
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); bt, bi = Z['b_tris'] / 100.0, Z['b_inst']
hx0, hx1, hy0, hy1 = gv[:, 0].min(), gv[:, 0].max(), gv[:, 1].min(), gv[:, 1].max(); CLR = {}
for inst in sorted(set(bi.tolist())):
    if inst == 'REF_Pad': continue
    v = bt[bi == inst].reshape(-1, 3); d = np.hypot(np.maximum(0, np.maximum(hx0 - v[:, 0], v[:, 0] - hx1)), np.maximum(0, np.maximum(hy0 - v[:, 1], v[:, 1] - hy1))); CLR[inst] = round(float(d.min()), 2)
twv = (PARTS['Tower'].tris_ue() / 100.0).reshape(-1, 3); tower_clear = {}
for inst in ('outer_hub/reuse00', 'outer_hub/008', 'outer_hub/033'):
    v = bt[bi == inst].reshape(-1, 3); gx = max(0.0, max(v[:, 0].min() - twv[:, 0].max(), twv[:, 0].min() - v[:, 0].max())); gy = max(0.0, max(v[:, 1].min() - twv[:, 1].max(), twv[:, 1].min() - v[:, 1].max())); tower_clear[inst] = round(float(math.hypot(gx, gy)), 2)   # bounding-box gap
# ---------------------------------------------------------------- visibility from the berth-after eye (Hangar646 originals: eye (-3200, 1800, 450) cm, rot P -0.278448 Y 154.680313, fov 62)
EYE = np.array([-32.0, 18.0, 4.5]); P0T = np.load(os.path.join(HG, 'hangar_tris_m.npy')); OCC = np.concatenate([bt[bi != 'REF_Pad'], P0T, GT])
def hit_any(o, dirs, maxd, tris):
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(dirs), bool)
    for i, (dv, md) in enumerate(zip(dirs, maxd)):
        pv = np.cross(dv, e2); det = np.einsum('ij,ij->i', e1, pv); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0); tv = o - v0
        u = np.einsum('ij,ij->i', tv, pv) * inv; qv = np.cross(tv, e1); w = (qv @ dv) * inv; t = np.einsum('ij,ij->i', e2, qv) * inv
        out[i] = bool((ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-3) & (t < md - 0.05)).any())
    return out
yaw, pit = math.radians(154.680313), math.radians(-0.278448); FWD = np.array([math.cos(pit) * math.cos(yaw), math.cos(pit) * math.sin(yaw), math.sin(pit)]); RT = np.array([-math.sin(yaw), math.cos(yaw), 0.0]); UP = np.cross(FWD, RT); FPX = 640 / math.tan(math.radians(31))
proj = lambda p: (640 + FPX * ((p - EYE) @ RT) / ((p - EYE) @ FWD), 360 - FPX * ((p - EYE) @ UP) / ((p - EYE) @ FWD))
VIS = []
for x in FR:
    pts = [np.array([x, y, z]) for y in (69.25, 70.75) for z in np.linspace(ROOF_TOP + 0.4, ROOF_TOP + 3.7, 12)]; pts = np.array(pts)
    dirs = pts - EYE; dist = np.linalg.norm(dirs, axis=1); dirs = dirs / dist[:, None]; occ = hit_any(EYE, dirs, dist, np.concatenate([bt[bi != 'REF_Pad'], P0T]))
    vis_z = sorted({round(float(p[2]), 2) for p, o in zip(pts, occ) if not o}); u, v = proj(np.array([x, 70.0, ROOF_TOP + 3.8]))
    # height of the sight line over the back-wall / roof edge at this frame (the lowest visible point)
    VIS.append({'frameX': x, 'depthFromBackWallM': round(X1 - 1.0 - x, 1), 'horizontalDistanceM': round(float(np.hypot(x - EYE[0], 70 - EYE[1])), 1), 'visibleShare': round(float(1 - occ.mean()), 2),
                'lowestVisibleZ': min(vis_z) if vis_z else None, 'frameTopZ': round(ROOF_TOP + 3.8, 2), 'screenTop720': [round(u, 1), round(v, 1)]})
tw_pts = np.array([[TW[1] + 0.06, y, z] for y in np.linspace(TW[2] + 0.3, TW[3] - 0.3, 5) for z in np.linspace(DECK + 1, TOP - 0.3, 8)]); dd = tw_pts - EYE; dl = np.linalg.norm(dd, axis=1)
tower_vis = round(float(1 - hit_any(EYE, dd / dl[:, None], dl, np.concatenate([bt[bi != 'REF_Pad'], P0T])).mean()), 2)
G = {'what': 'MAIN646 berth-side increment: tower + roof maintenance gallery (appearance greybox)', 'pivotSiteM': PIVOT_M, 'transform': L0['transform'], 'slots': SLOTS,
     'parts': {n: {'what': pc.what, 'triangles': int(len(pc.arrays()[1]))} for n, pc in PARTS.items()}, 'triangles': int(sum(len(pc.arrays()[1]) for pc in PARTS.values())),
     'dimensionsM': {'tower': {'x': TW[:2], 'y': TW[2:], 'zTop': TOP}, 'galleryDeck': {'x': [X0, TW[0]], 'y': [69.0, 71.0], 'z': [ROOF_TOP + 0.02, ROOF_TOP + 0.3]}, 'frameX': FR, 'frameHeightAboveWalkwayM': 3.5, 'doorPanel': {'y': [63.0, 67.0], 'z': [DECK, DECK + 4.0]}},
     'locks': {'verticesInsideP0ClearVolume': inside_clear, 'verticesInWestDoorBelowLintel': west_door, 'verticesOnBridgeBelow3m': on_bridge, 'p0Changed': False, 'shipEntrances': 1},
     'clearanceToInstalledM': CLR, 'towerClearanceM': tower_clear,
     'berthAfterView': {'eye': EYE.tolist(), 'rot': 'P -0.278448 Y 154.680313', 'fov': 62, 'source': 'Automation/Evidence/Hangar646/originals-for-claude.json (berth-after)', 'frames': VIS, 'towerEastFaceVisibleShare': tower_vis}}
json.dump(G, open(os.path.join(OUT, 'gallery.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({'tris': G['triangles'], 'locks': G['locks'], 'towerClear': tower_clear, 'vis': [(v['frameX'], v['visibleShare'], v['lowestVisibleZ'], v['screenTop720']) for v in VIS], 'towerVis': tower_vis}, ensure_ascii=False))

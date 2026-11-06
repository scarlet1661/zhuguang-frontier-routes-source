# ART-OPT-02 candidate-p1 (Claude): read-only ray probe in the v132 scene (no render, nothing saved). For the seat camera at 1920x1080 it
# casts rays through pixels across each strut at 25 / 50 / 75 % of the visible length (0.5 px steps, +-30 px), before and after the mesh
# swap, and records the first non-glass object hit per pixel (glass parts part_01821-01823 are passed through), its face normal, whether
# that face points toward the eye, and the distance. Summary / pass (data/raycast.json "summary"):
#   - no sample changes object between before and after (no new cover, no gap: a narrower back would show the part_02460 channel behind the
#     strip, as data/raycast-approvedC.json does for the approved 3.7 cm back built as specified);
#   - every candidate strut hit is on a face whose normal points toward the eye (winding / normals not inside out).
# Usage: blender -b scene-after-EXT.blend --python c1_raycast.py -- <candidate dir>
import bpy, sys, os, json, math, hashlib
from mathutils import Vector
C = sys.argv[sys.argv.index('--') + 1:][0]
sys.path.insert(0, os.path.join(C, 'source')); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
scn = bpy.context.scene; ob = bpy.data.objects['part_01838']; Mi = ob.matrix_world.inverted()
def to_scene(v): return Vector((-v[1], v[0], v[2]))       # raw FBX -> scene: a proper rotation, so winding (and face normals) carry over
CAND = os.path.join(C, 'fbx', 'batch_010_part_01838.fbx'); cand = model_mesh(CAND, 'part_01838')
me = bpy.data.meshes.new('cand'); me.from_pydata([tuple(Mi @ to_scene(v)) for v in cand['vertices']], [], [tuple(p) for p in cand['polygons']]); me.update()
for s in ob.data.materials: me.materials.append(s)
old = ob.data; G = json.load(open(os.path.join(C, 'data', 'candidate-geometry.json'), encoding='utf-8'))
EYE = Vector((0.0, 7.25, 1.87)); f = 960 / math.tan(math.radians(38))
def ue2s(p): return Vector((p[1] / 100, p[0] / 100, p[2] / 100))
def ray_dir(px, py):                                     # camera looks +Y (scene), right = +X, up = +Z
    return Vector(((px - 960) / f, 1.0, (540 - py) / f)).normalized()
def proj(p):                                             # scene point -> pixel
    d = p - EYE; return (960 + d.x / d.y * f, 540 - d.z / d.y * f)
GLASS = {'part_01821', 'part_01822', 'part_01823'}
def first_hit(dg, px, py):
    o, d = EYE.copy(), ray_dir(px, py); travelled = 0.0; passed = []
    for _ in range(8):
        hit, loc, nrm, idx, obj, _m = scn.ray_cast(dg, o, d, distance=50.0)
        if not hit: return {'object': None, 'passed': passed}
        travelled += (loc - o).length
        if obj.name in GLASS: passed.append(obj.name); o = loc + d * 1e-4; continue
        return {'object': obj.name, 'face': idx, 'normal': [round(x, 3) for x in nrm], 'towardEye': bool(nrm.dot(d) < 0), 'dist_m': round(travelled, 4), 'passed': passed}
    return {'object': 'too many layers', 'passed': passed}
out = {}
for state, data in (('before', old), ('after', me)):
    ob.data = data; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); res = {}
    for side in ('left', 'right'):
        fr = G['struts'][side]; top, bot = proj(ue2s(fr['top_ue'])), proj(ue2s(fr['bottom_ue']))
        vis_y = 705.0; t1 = (vis_y - top[1]) / (bot[1] - top[1]); t0 = 0.0
        for k in range(4000):
            t = k / 4000; x = top[0] + (bot[0] - top[0]) * t; y = top[1] + (bot[1] - top[1]) * t
            if 0 <= x < 1920 and 0 <= y < 1080: t0 = t; break
        ux, uy = bot[0] - top[0], bot[1] - top[1]; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L; nx, ny = -uy, ux
        rows = []
        for frac in (.25, .5, .75):
            t = t0 + (t1 - t0) * frac; cx, cy = top[0] + (bot[0] - top[0]) * t, top[1] + (bot[1] - top[1]) * t; samples = []
            for s in [x * 0.5 for x in range(-60, 61)]:
                h = first_hit(dg, cx + nx * s, cy + ny * s)
                samples.append([s, h.get('object'), h.get('face'), h.get('normal'), h.get('dist_m'), h.get('towardEye')])
            rows.append({'at': frac, 'centre_px': [round(cx, 1), round(cy, 1)], 'perp': [round(nx, 4), round(ny, 4)], 'samples': samples})
        res[side] = rows
    out[state] = res
ob.data = old
summ = {'objectChanges': [], 'strutHits': {'before': 0, 'after': 0}, 'strutHitsFacingAway': {'before': 0, 'after': 0}, 'strutWidthSamples': {}}
for side in ('left', 'right'):
    for i in range(3):
        b, a = out['before'][side][i]['samples'], out['after'][side][i]['samples']
        for sb, sa in zip(b, a):
            if sb[1] != sa[1]: summ['objectChanges'].append([side, out['after'][side][i]['at'], sb[0], sb[1], sa[1]])
        for st, smp in (('before', b), ('after', a)):
            hs = [x for x in smp if x[1] == 'part_01838']; summ['strutHits'][st] += len(hs); summ['strutHitsFacingAway'][st] += sum(1 for x in hs if not x[5])
            summ['strutWidthSamples'].setdefault('%s %.2f' % (side, out[st][side][i]['at']), {})[st] = len(hs)
summ['pass'] = bool(not summ['objectChanges'] and summ['strutHits']['after'] > 0 and summ['strutHitsFacingAway']['after'] == 0)
out['summary'] = summ; out['inputs'] = {'candidate.fbx': hashlib.sha256(open(CAND, 'rb').read()).hexdigest(), 'scene': bpy.data.filepath}
json.dump(out, open(os.path.join(C, 'data', 'raycast.json'), 'w', encoding='utf-8'), indent=0)
def runs(samples):                                       # compress consecutive samples hitting the same object / face normal
    r = []
    for s, obj, face, nrm, dist, fwd in samples:
        key = (obj, tuple(nrm) if nrm else None, fwd)
        if r and r[-1][0] == key: r[-1][2] = s
        else: r.append([key, s, s, face, dist])
    return [(k[0], k[1], k[2], a, b, fc, d) for k, a, b, fc, d in r]
for state in ('before', 'after'):
    for side in out[state]:
        row = out[state][side][1]; print('C1_RAY', state, side, 'at 50%:')
        for obj, nrm, fwd, a, b, fc, d in runs(row['samples']):
            if obj in (None,) and abs(a) > 20: continue
            print('    %6.1f..%6.1f px  %-14s face %-5s normal %s towardEye %s dist %s' % (a, b, obj, fc, nrm, fwd, d))
print('C1_RAY_SUMMARY', json.dumps({k: v for k, v in summ.items() if k != 'strutWidthSamples'}), json.dumps(summ['strutWidthSamples']))
print('C1_RAY_OK' if summ['pass'] else 'C1_RAY_FAIL')

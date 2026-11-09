# ART-K01-01 starboard section (Claude, MAIN412): Hull_EngineCowl_S (part_02479) = the verified port cowl candidate mirrored.
# Reads candidate-port-section-p0/fbx/part_02478.fbx as stored (SHA checked against the params) and, for every vertex, goes through the UE hull
# frame explicitly (never a sign flip on the raw FBX arrays):
#   port file (m, part-local)  --x(100,-100,100) + port origin-->  UE cm  --mirror y -> 2c - y-->  UE cm  --(- starboard origin) x(1,-1,1)/100-->
#   starboard file (m, part-local).  Normals take the same linear maps (unit length kept); each triangle's corner order is reversed (a mirror
#   flips handedness), with its normals and both UV layers carried by corner; Blender writes MikkTSpace tangents of the mirrored mesh on export.
# Polygon order, material indices (the port candidate's: materials follow the port, MAIN412) and slot names / order are kept; per-face role
# = the port candidate's role (p0 data/roles.json). Where the two sources disagree the starboard source wins (MAIN412: contacts and the part's
# own source explicit normals rule):
#   - contacts: each starboard source vertex within contactGap of another part gets the nearest mirrored vertex (<= contactSnapMaxCm) onto it;
#   - orientation: a triangle that matches a starboard source triangle by position but faces the other way is put back in the source order
#     (the port source has one flipped triangle there, inconsistent with its three neighbours; the starboard one is consistent);
#   - normals: at the starboard source's designed twist vertices, at corners the port build had set to the face normal although the source
#     shades otherwise (the E409-01 fallback), and on re-oriented triangles, the corner takes the starboard source explicit normal of the
#     coplanar source face there. Every other corner is the exact mirror of the port candidate.
# Writes data/cowl-mirror.json and data/slot-correspondence.json and adds the part to candidate.json / roles.json of the build directory.
# Usage: blender -b --factory-startup --python k4_cowl.py -- <游戏 root> <source dir> <ART-K01-01 dir> <params json> <out dir>
import bpy, sys, os, json, math, hashlib, time
import numpy as np
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, ART, PARAMS, OUT = argv[:5]; NORESTORE = len(argv) > 5 and argv[5] == 'norestore'   # diagnostic only
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); (sid, MP), = PR['mirrored'].items(); pid = MP['fromPart']
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MANL = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']; MAN = {p['id']: p for p in MANL}
FROM = os.path.join(ART, MP['from'].replace('/', os.sep)); assert hashlib.sha256(open(FROM, 'rb').read()).hexdigest() == MP['sha256'], FROM
C = k1_fbx.batch_models(FROM, wanted={pid})[pid]; SRCM = k1_fbx.batch_models(os.path.join(SD, 'FBX', 'batch_013.fbx'), wanted={sid, pid}); S = SRCM[sid]
assert C['slots'] == S['slots'] == SRCM[pid]['slots'], (C['slots'], S['slots'], SRCM[pid]['slots'])
assert np.all(C['sizes'] == 3) and np.all(S['sizes'] == 3), 'triangles expected'
oP, oS = np.asarray(MAN[pid]['origin'], float), np.asarray(MAN[sid]['origin'], float); cY = float(MP['mirrorPlaneUeY']); FL = np.array([1.0, -1.0, 1.0])
def port_file_to_ue(V): return V * 100.0 * FL + oP
def ue_mirror(P): Q = P.copy(); Q[:, 1] = 2.0 * cY - Q[:, 1]; return Q
def ue_to_starboard_file(P): return (P - oS) * FL / 100.0
def dir_file_to_ue(N): return N * FL                                                     # directions: the same linear part of each map
def dir_ue_mirror(N): return N * FL
def dir_ue_to_file(N): return N * FL
def fnorm(T): n = -np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)   # UE: outward
def ang(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / (np.linalg.norm(a) * np.linalg.norm(b))))))
V = ue_to_starboard_file(ue_mirror(port_file_to_ue(C['V'])))
order = np.concatenate([[s, s + 2, s + 1] for s in C['starts']]).astype(np.int64)        # reversed winding, first corner kept
corners = C['corners'][order]; N = dir_ue_to_file(dir_ue_mirror(dir_file_to_ue(C['N'])))[order]; N /= np.linalg.norm(N, axis=1, keepdims=True)
UV = {k: v[order] for k, v in C['UV'].items()}
# ---------------------------------------------------------------- contacts follow the starboard source
gap = PR['contactGapCm']; snapmax = MP['contactSnapMaxCm']
CV, CF, base = [], [], 0; byfbx = {}
for p in MANL:
    if p.get('fbx') and p.get('slots') and p['id'] != sid: byfbx.setdefault(p['fbx'], []).append(p)
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        CV.append(mm['V'] * 100.0 * FL + np.asarray(p['origin'], float)); CF.append(mm['corners'][k1_fbx.triangles(mm)] + base); base += len(mm['V'])
CV = np.concatenate(CV); CF = np.concatenate(CF)
BVH = BVHTree.FromPolygons([tuple(v) for v in CV], [tuple(f) for f in CF], all_triangles=True)   # UE cm (a mirrored frame: distances only)
SW = S['V'] * 100.0 * FL + oS; CW = V * 100.0 * FL + oS
_, first = np.unique(np.round(S['V'], 7), axis=0, return_index=True)                    # one entry per source position
contact = [int(i) for i in sorted(first) if BVH.find_nearest(tuple(SW[i]), gap)[0] is not None]
snapped, missing, taken = [], [], set()
for i in contact:
    d = np.linalg.norm(CW - SW[i], axis=1); j = int(d.argmin())
    if d[j] <= snapmax and j not in taken:
        taken.add(j); snapped.append({'sourceVertex': i, 'candidateVertex': j, 'movedCm': round(float(d[j]), 5)}); V[j] = S['V'][i]
    else: missing.append({'sourceVertex': i, 'nearestCandidateVertexCm': round(float(d[j]), 4), 'ueCm': [round(float(x), 3) for x in SW[i]]})
CW = V * 100.0 * FL + oS
print('K4_COWL contacts', len(contact), 'snapped', len(snapped), 'max moved cm', max([s['movedCm'] for s in snapped] or [0]), 'missing', len(missing), flush=True)
# ---------------------------------------------------------------- orientation: a position-matched triangle facing the other way takes the source order
TS = SW[S['corners']].reshape(-1, 3, 3); NS = fnorm(TS); cS = TS.mean(1); flipped = []
TC = CW[corners].reshape(-1, 3, 3); NC = fnorm(TC)
for f in range(len(TC)):
    d = np.linalg.norm(cS - TC[f].mean(0), axis=1); g = int(d.argmin())
    if d[g] > 0.05 or not all(np.min(np.linalg.norm(TS[g] - q, axis=1)) <= 0.05 for q in TC[f]) or NC[f] @ NS[g] >= -0.5: continue
    a, b = 3 * f + 1, 3 * f + 2
    for arr in [corners, N] + list(UV.values()): arr[[a, b]] = arr[[b, a]]
    flipped.append({'face': f, 'starboardSourceFace': g, 'why': 'the port source triangle is flipped against its three edge neighbours; the starboard source one is not'})
TC = CW[corners].reshape(-1, 3, 3); NC = fnorm(TC); FLIP = {r['face'] for r in flipped}
print('K4_COWL re-oriented triangles', [r['face'] for r in flipped], flush=True)
# ---------------------------------------------------------------- normals: the starboard source wins at twists, fallback corners and re-oriented faces
SN = S['N'] * FL; NU = N * FL                                                              # UE frame
UP, inv = np.unique(np.round(SW, 5), axis=0, return_inverse=True); inv = inv.ravel(); at_ = {}; twist = set()
for g in range(len(TS)):
    for k in range(3):
        j = int(inv[S['corners'][3 * g + k]]); at_.setdefault(j, []).append((g, k))
        if SN[3 * g + k] @ NS[g] < 0: twist.add(j)
cos1 = math.cos(math.radians(1.0)); restored = []
vmap = []
for p in CW:
    d = np.linalg.norm(UP - p, axis=1); j = int(d.argmin()); vmap.append(j if d[j] <= 0.05 else -1)
def interp(p, f):
    """starboard source normal field at a support-cut vertex p of face f: barycentric in the nearest coplanar source triangle"""
    pool = np.nonzero(NS @ NC[f] > cos1)[0]; pool = pool if len(pool) else np.arange(len(TS)); T = TS[pool]
    A_, B_, C_ = T[:, 0], T[:, 1], T[:, 2]; AB, AC = B_ - A_, C_ - A_; d00, d01, d11 = (AB * AB).sum(-1), (AB * AC).sum(-1), (AC * AC).sum(-1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-18, 1e-18, d00 * d11 - d01 * d01); AP = p - A_; d20, d21 = (AP * AB).sum(-1), (AP * AC).sum(-1)
    v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / den, 0, 1); s = v + w; v = np.where(s > 1, v / s, v); w = np.where(s > 1, w / s, w)
    i = int(np.linalg.norm(A_ + v[:, None] * AB + w[:, None] * AC - p, axis=1).argmin()); g = int(pool[i]); A_, B_, C_ = TS[g]; v0, v1, v2 = B_ - A_, C_ - A_, p - A_
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01; b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den
    n = (1 - b1 - b2) * SN[3 * g] + b1 * SN[3 * g + 1] + b2 * SN[3 * g + 2]; return n / np.linalg.norm(n), g
for f in ([] if NORESTORE else range(len(TC))):
    for k in range(3):
        c = 3 * f + k; j = vmap[corners[c]]
        if j < 0:                                                                          # a support-cut vertex of the port build: only the fallback is undone
            if ang(NU[c], NC[f]) >= 0.01: continue
            sn, g = interp(CW[corners[c]], f); dev = ang(sn, NU[c])
            if dev > 1.0:
                restored.append({'face': f, 'corner': k, 'why': 'faceNormalCut', 'sourceFace': g, 'turnDeg': round(dev, 3), 'sourceDotFace': round(float(sn @ NC[f]), 4),
                                 'pointUeCm': [round(float(x), 2) for x in CW[corners[c]]]}); NU[c] = sn
            continue
        here = at_[j]; cop = [x for x in here if NS[x[0]] @ NC[f] > cos1] or sorted(here, key=lambda x: -(NS[x[0]] @ NC[f]))[:1]
        g, kk = min(cop, key=lambda x: ang(SN[3 * x[0] + x[1]], NU[c])); sn = SN[3 * g + kk] / np.linalg.norm(SN[3 * g + kk]); dev = ang(sn, NU[c])
        why = 'reoriented' if f in FLIP else ('twist' if j in twist else ('faceNormal' if (ang(NU[c], NC[f]) < 0.01 and dev > 1.0) else None))
        if why is None or dev <= 0.01: continue
        restored.append({'face': f, 'corner': k, 'why': why, 'sourceFace': int(g), 'turnDeg': round(dev, 3), 'sourceDotFace': round(float(sn @ NC[f]), 4),
                         'pointUeCm': [round(float(x), 2) for x in CW[corners[c]]]}); NU[c] = sn
N = NU * FL; N /= np.linalg.norm(N, axis=1, keepdims=True)
print('K4_COWL restored corners', len(restored), {w: sum(1 for r in restored if r['why'] == w) for w in ('reoriented', 'twist', 'faceNormal', 'faceNormalCut')}, flush=True)
# ---------------------------------------------------------------- slot / role correspondence with the starboard source and the port source
RL = json.load(open(os.path.join(ART, 'candidate-port-section-p0', 'data', 'roles.json'), encoding='utf-8'))[pid]; assert len(RL) == len(C['starts'])
TPm = ue_mirror((SRCM[pid]['V'] * 100.0 * FL + oP)[SRCM[pid]['corners']]).reshape(-1, 3, 3)[:, ::-1]; NPm = fnorm(TPm)   # port source mirrored, re-wound
CC = TC.mean(1)
def at(p, n, T, Nn):
    A_, B_, C_ = T[:, 0], T[:, 1], T[:, 2]; AB, AC = B_ - A_, C_ - A_; d00, d01, d11 = (AB * AB).sum(-1), (AB * AC).sum(-1), (AC * AC).sum(-1)
    den = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-18, 1e-18, d00 * d11 - d01 * d01); AP = p - A_; d20, d21 = (AP * AB).sum(-1), (AP * AC).sum(-1)
    v = np.clip((d11 * d20 - d01 * d21) / den, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / den, 0, 1); s = v + w; v = np.where(s > 1, v / s, v); w = np.where(s > 1, w / s, w)
    d = np.linalg.norm(A_ + v[:, None] * AB + w[:, None] * AC - p, axis=1); d = np.where((Nn @ n) > 0.5, d, np.inf); j = int(d.argmin()); return j, float(d[j])
rows = []; diff = 0
for f in range(len(TC)):
    js, ds = at(CC[f], NC[f], TS, NS); jp, dp = at(CC[f], NC[f], TPm, NPm)
    cs = C['slots'][int(C['mat'][f])]; ss = S['slots'][int(S['mat'][js])]; ps = SRCM[pid]['slots'][int(SRCM[pid]['mat'][jp])]
    rows.append({'face': f, 'slot': cs, 'role': RL[f], 'starboardSourceFace': js, 'starboardSourceSlot': ss, 'distanceCm': round(ds, 4) if np.isfinite(ds) else None,
                 'portSourceFace': jp, 'portSourceSlot': ps}); diff += int(cs != ss)
swapped_src = sorted({r['starboardSourceFace'] for r in rows if r['slot'] != r['starboardSourceSlot']})
print('K4_COWL faces', len(rows), 'slot differs from the starboard source at its place', diff, 'on starboard source faces', len(swapped_src), flush=True)
# ---------------------------------------------------------------- rebuild exactly and export with the source convention
SC = bpy.context.scene
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
me = bpy.data.meshes.new(sid); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
me.loops.add(len(corners)); me.loops.foreach_set('vertex_index', corners.astype(np.int32))
me.polygons.add(len(C['starts'])); me.polygons.foreach_set('loop_start', C['starts'].astype(np.int32)); me.update(calc_edges=True)
for nm in ('UVMap', 'SourceProjection'): Lr = me.uv_layers.new(name=nm); Lr.data.foreach_set('uv', UV[nm].astype(np.float32).ravel())
for s_ in C['slots']:
    m = bpy.data.materials.get(s_) or bpy.data.materials.new(s_); assert m.name == s_, m.name; me.materials.append(m)
me.polygons.foreach_set('material_index', C['mat'].astype(np.int32))
a = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', N.astype(np.float32).ravel())
me.uv_layers.active = me.uv_layers['UVMap']
ob = bpy.data.objects.new(sid, me); SC.collection.objects.link(ob)
for d in ('fbx', 'data'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
for x in bpy.data.objects: x.select_set(x == ob)
bpy.context.view_layer.objects.active = ob; bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', sid + '.fbx'), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1.0,
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='OFF',
                         use_tspace=True, use_triangles=True, use_mesh_edges=False, use_custom_props=False, add_leaf_bones=False, path_mode='STRIP', embed_textures=False,
                         colors_type='NONE', bake_anim=False, use_subsurf=False)
# ---------------------------------------------------------------- data: mirror record, per-face correspondence, candidate / roles entries
json.dump({'part': sid, 'from': {'part': pid, 'fbx': MP['from'], 'sha256': MP['sha256']}, 'mirrorPlaneUeY': cY,
           'transform': 'starboard file = ((port file x (100, -100, 100) + port origin) mirrored y -> 2c - y - starboard origin) x (1, -1, 1) / 100; '
                        'normals by the same linear maps; corners of every triangle reversed (0, 2, 1) with normals and UVs; polygon order kept',
           'origins': {'port': MAN[pid]['origin'], 'starboard': MAN[sid]['origin']}, 'triangles': len(C['starts']), 'vertices': len(V),
           'contacts': {'gapCm': gap, 'snapMaxCm': snapmax, 'starboardSourceContactVertices': len(contact), 'snapped': len(snapped),
                        'maxMovedCm': max([s['movedCm'] for s in snapped] or [0]), 'missing': missing, 'snappedList': snapped},
           'reoriented': flipped,
           'restoredCorners': restored,
           'restoredRule': 'corner = starboard source explicit normal of the coplanar source face at that vertex, where the vertex is a designed twist of the '
                           'starboard source, where the port build had put the face normal although the source shades otherwise (E409-01 fallback), or on a '
                           're-oriented triangle; on a support-cut vertex the port fallback is undone with the source interpolation there (faceNormalCut); '
                           'every other corner is the exact mirror of the port candidate',
           'slots': {'names': C['slots'], 'facesDifferingFromStarboardSourceAtTheirPlace': diff, 'onStarboardSourceFaces': len(swapped_src),
                     'starboardSourceFacesWithTheOtherSlot': swapped_src,
                     'rule': 'MAIN412: material zoning follows the verified port candidate; both slots bind MI_K01Port, so the slot index carries no role'},
           'seconds': round(time.time() - T0, 1)}, open(os.path.join(OUT, 'data', 'cowl-mirror.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'rule': 'face = zero-based polygon order of fbx/%s.fbx (= the port candidate order); slot / role = this candidate; starboardSourceFace / Slot = the '
                   'starboard source triangle under the face centre (normal within 60 deg), portSourceFace / Slot = the mirrored port source triangle there' % sid,
           'faces': rows}, open(os.path.join(OUT, 'data', 'slot-correspondence.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
CJP = os.path.join(OUT, 'data', 'candidate.json'); CJ = json.load(open(CJP, encoding='utf-8'))
mk = MP['material']['key']
CJ['parts'][sid] = {'fbx': 'fbx/%s.fbx' % sid, 'slotMaterials': {s_: mk for s_ in C['slots']}, 'roles': 'data/roles.json', 'mirroredFrom': MP['from']}
CJ['materials'][mk] = {'instance': MP['material']['instance'], 'reused': True,
                       'bc': os.path.relpath(os.path.join(ART, MP['material']['bc'].replace('/', os.sep)), OUT).replace(os.sep, '/'),
                       'orm': os.path.relpath(os.path.join(ART, MP['material']['orm'].replace('/', os.sep)), OUT).replace(os.sep, '/')}
json.dump(CJ, open(CJP, 'w', encoding='utf-8'), indent=1)
RJ = os.path.join(OUT, 'data', 'roles.json'); R = json.load(open(RJ, encoding='utf-8')); R[sid] = RL; json.dump(R, open(RJ, 'w'))
print('K4_COWL_OK', os.path.join(OUT, 'fbx', sid + '.fbx'), round(time.time() - T0, 1), flush=True)

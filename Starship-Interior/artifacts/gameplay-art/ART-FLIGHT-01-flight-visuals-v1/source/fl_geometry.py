# ART-FLIGHT-01 (Claude): lightweight geometry of the flight visual kit, built from fl_params.json in background Blender (CPU).
# Quantum effect meshes are authored around the ship origin (cm; Blender +X forward, +Y = ship left, +Z up; UE = (x, -y, z)) at the real
# hull size; Codex may rescale them with the SizeCm control. Vertex colour carries per-card data for the materials (R = random phase,
# G = 1 on standard-only cards, B = along-axis fade, A = 1). No collision objects, no lights, no cameras.
#   SM_FX_QuantumSheath   open tube around the hull, rounded bow; UV u around, v bow (0) -> tail (1) for the flow scroll
#   SM_FX_CruiseStreaks   streak cards around the sheath, facing the axis; T_FX_Streak head at the front
#   SM_FX_ChargeRing      one card ahead of the bow facing forward (T_FX_Ring); SM_FX_ChargeMotes: mote cards on a cone into the ring
#   SM_FX_BurstCard       one card at the bow for the exit / interrupted flipbooks
#   SM_MK_NavBuoy_LOD0 / _LOD1 (part-split), SM_MK_BuoyFarCard: reusable navigation buoy (cm, origin at the buoy centre, +Z = buoy axis)
# Usage: blender -b --python fl_geometry.py -- <fl_params.json> <out .blend> <fbx dir> <geometry report json>
import bpy, bmesh, sys, os, json, math, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(argv[0], encoding='utf-8')); OUTB, FBX, REP = argv[1], argv[2], argv[3]; os.makedirs(FBX, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
SHIP = P['ship']; L, Wd, Ht = SHIP['lengthCm'], SHIP['widthCm'], SHIP['heightCm']; XC = SHIP.get('centreOffsetXCm', 0.0)
Q = P['quantum']['geometry']; MK = P['markers']['buoy']


def mesh_obj(name, verts, faces, uvs=None, cols=None, mats=('M_FX',)):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if uvs is not None:
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                uv.data[li].uv = uvs[vi]
    if cols is not None:
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(cols):
            ca.data[i].color = c
    for m in mats:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob


def card(c, n, t, w, h):
    """Quad centred at c, normal n, width along t, height along n x t; returns verts and uvs (v 0 at +h/2 side)."""
    n = Vector(n).normalized(); t = Vector(t).normalized(); b = n.cross(t)
    vs = [c - t * w / 2 + b * h / 2, c + t * w / 2 + b * h / 2, c + t * w / 2 - b * h / 2, c - t * w / 2 - b * h / 2]
    return vs, [(0, 0), (1, 0), (1, 1), (0, 1)]


rep = {}
# --- quantum sheath: open tube around the hull (no bow cap: nothing may sit in the pilot's central view), slight flare at the mouth;
#     v 0 at the front mouth, 1 at the tail; vertex B fades both ends
R = Q['sheathRadiusFactor'] * 0.5 * math.hypot(Wd, Ht); x0, x1 = Q['frontXCm'], Q['tailXCm']; ZC = SHIP['centreZCm']
seg, rings = 24, 14
verts, uvs, cols, faces = [], [], [], []
profile = [(x0 - (x0 - x1) * j / (rings - 1), R * (1.0 + Q['mouthFlare'] * max(0.0, 1 - j / 3.0))) for j in range(rings)]
bow_len = 0.0
total = len(profile)
for j, (px, pr) in enumerate(profile):
    v = j / (total - 1); fade = min(1.0, v / 0.10) * min(1.0, (1 - v) / 0.25)
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        verts.append((px, pr * math.cos(a), ZC + pr * math.sin(a) * Q['sheathVerticalSquash'])); uvs.append((i / seg, v)); cols.append((0.0, 0.0, fade, 1.0))
for j in range(total - 1):
    for i in range(seg):
        a0 = j * (seg + 1) + i; faces.append((a0, a0 + 1, a0 + seg + 2, a0 + seg + 1))
sheath = mesh_obj('SM_FX_QuantumSheath', verts, faces, uvs, cols)
rep['SM_FX_QuantumSheath'] = {'radiusCm': round(R, 2), 'xRangeCm': [round(x1, 1), round(x0, 1)], 'segments': seg, 'rings': total, 'open': True}
# --- cruise streak cards around the sheath, standard = all cards, low = the first streakCountLow cards (vertex G 0)
rnd = random.Random(23311); verts, uvs, cols, faces = [], [], [], []
for k in range(Q['streakCount']):
    a = rnd.uniform(0, 2 * math.pi); rr = R * rnd.uniform(1.04, Q['streakRadiusMaxFactor'])
    lo = SHIP['pilotEyeUE'][0] if rnd.random() < Q['streakForwardShare'] else x1 + Q['streakLengthCm'] / 2   # half the cards stream past the window
    xc = rnd.uniform(lo, x0 - Q['streakLengthCm'] / 2)
    c = Vector((xc, rr * math.cos(a), ZC + rr * math.sin(a) * Q['sheathVerticalSquash'])); nrm = Vector((0, -math.cos(a), -math.sin(a)))
    vs, uv = card(c, nrm, nrm.cross(Vector((1, 0, 0))), Q['streakWidthCm'], Q['streakLengthCm'])
    base = len(verts); verts += [tuple(v) for v in vs]; uvs += uv; faces.append((base, base + 1, base + 2, base + 3))
    cols += [(rnd.random(), 1.0 if k >= Q['streakCountLow'] else 0.0, 1.0, 1.0)] * 4
streaks = mesh_obj('SM_FX_CruiseStreaks', verts, faces, uvs, cols)
rep['SM_FX_CruiseStreaks'] = {'cards': Q['streakCount'], 'lowCards': Q['streakCountLow'], 'cardCm': [Q['streakWidthCm'], Q['streakLengthCm']]}
# --- charge ring at the sheath mouth (its inner band clears the pilot's central ellipse) and motes flowing from beside the hull into it
xr = Q['ringXCm']; S = Q['ringCardHalfCm']; EZ = Q['effectCentreZCm']          # ring / burst centred near the pilot's sight line
vs, uv = card(Vector((xr, 0, EZ)), (1, 0, 0), (0, 1, 0), 2 * S, 2 * S)
ring = mesh_obj('SM_FX_ChargeRing', [tuple(v) for v in vs], [(0, 1, 2, 3)], uv, [(0, 1, 1, 1)] * 4)
rep['SM_FX_ChargeRing'] = {'xCm': round(xr, 1), 'cardHalfCm': S, 'mainBandRadiusCm': round(0.80 * S, 1), 'innerBandRadiusCm': round(0.70 * S, 1)}
verts, uvs, cols, faces = [], [], [], []
for k in range(Q['moteCount']):
    a = rnd.uniform(0, 2 * math.pi); s = rnd.uniform(0.0, 1.0)              # s 0 beside the hull, 1 at the ring (vertex B)
    xc = Q['moteStartXCm'] + (xr - Q['moteStartXCm']) * s; rad = R * (Q['moteStartRadiusFactor'] + (0.80 * S / R - Q['moteStartRadiusFactor']) * s)
    zc = ZC + (EZ - ZC) * s
    c = Vector((xc, rad * math.cos(a), zc + rad * math.sin(a) * Q['sheathVerticalSquash'])); nrm = Vector((-1, 0, 0))
    vs, uv = card(c, nrm, (0, 1, 0), Q['moteSizeCm'], Q['moteSizeCm'])
    base = len(verts); verts += [tuple(v) for v in vs]; uvs += uv; faces.append((base, base + 1, base + 2, base + 3))
    cols += [(rnd.random(), 1.0 if k >= Q['moteCountLow'] else 0.0, s, 1.0)] * 4
motes = mesh_obj('SM_FX_ChargeMotes', verts, faces, uvs, cols)
rep['SM_FX_ChargeMotes'] = {'cards': Q['moteCount'], 'lowCards': Q['moteCountLow'], 'cardCm': Q['moteSizeCm']}
xb = Q['burstXCm']; bs = Q['burstCardHalfCm']
vs, uv = card(Vector((xb, 0, EZ)), (1, 0, 0), (0, 1, 0), 2 * bs, 2 * bs)
burst = mesh_obj('SM_FX_BurstCard', [tuple(v) for v in vs], [(0, 1, 2, 3)], uv, [(0, 1, 1, 1)] * 4)
rep['SM_FX_BurstCard'] = {'xCm': round(xb, 1), 'cardHalfCm': bs}
# --- navigation buoy (part-split), LOD0 / LOD1, far card
def bm_cyl(r0, r1, z0, z1, seg_):
    pb = bmesh.new(); bmesh.ops.create_cone(pb, cap_ends=True, segments=seg_, radius1=r0, radius2=r1, depth=z1 - z0, matrix=Matrix.Translation((0, 0, (z0 + z1) / 2))); return pb


def bm_box(x0_, x1_, y0_, y1_, z0_, z1_):
    pb = bmesh.new(); bmesh.ops.create_cube(pb, size=1.0, matrix=Matrix.Translation(((x0_ + x1_) / 2, (y0_ + y1_) / 2, (z0_ + z1_) / 2)) @ Matrix.Diagonal((x1_ - x0_, y1_ - y0_, z1_ - z0_, 1))); return pb


def part(name, pbs, mat):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for pb in pbs:
        tmp = bpy.data.meshes.new('tmp'); pb.to_mesh(tmp); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp); pb.free()
    bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob


def buoy(lod, seg_):
    h = MK['heightCm']; rc = MK['coreRadiusCm']; rr_ = MK['reflectorRingRadiusCm']; parts = []; e = 2.0       # e: joined pieces sink 2 cm into each other (no coplanar contact caps)
    parts.append(part('SM_MK_NavBuoy_%s_core' % lod, [bm_cyl(rc, rc, -0.22 * h, 0.22 * h, seg_), bm_cyl(rc * 0.7, rc * 0.9, -0.40 * h, -0.22 * h + e, seg_)], 'M_MK_Body'))
    parts.append(part('SM_MK_NavBuoy_%s_mast' % lod, [bm_cyl(rc * 0.18, rc * 0.18, 0.22 * h - e, 0.42 * h + e, max(6, seg_ // 2))], 'M_MK_Body'))
    parts.append(part('SM_MK_NavBuoy_%s_beacon' % lod, [bm_cyl(rc * 0.34, rc * 0.30, 0.42 * h, 0.50 * h, seg_)], 'M_MK_Emissive'))
    parts.append(part('SM_MK_NavBuoy_%s_band' % lod, [bm_cyl(rc * 1.03, rc * 1.03, 0.08 * h, 0.16 * h, seg_)], 'M_MK_Band'))
    ring_parts = []
    for k in range(MK['reflectorPanels']):
        a = 2 * math.pi * k / MK['reflectorPanels']; pb = bm_box(-MK['panelWidthCm'] / 2, MK['panelWidthCm'] / 2, -1.5, 1.5, -MK['panelHeightCm'] / 2, MK['panelHeightCm'] / 2)
        bmesh.ops.transform(pb, matrix=Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, rr_, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z'), verts=pb.verts); ring_parts.append(pb)
    if lod == 'LOD0':
        for k in range(MK['reflectorPanels']):
            a = 2 * math.pi * (k + 0.5) / MK['reflectorPanels']
            pb = bm_box(-1.2, 1.2, rc * 0.95, rr_, -2.0, 2.0); bmesh.ops.transform(pb, matrix=Matrix.Rotation(a, 4, 'Z'), verts=pb.verts); ring_parts.append(pb)
        for k in range(4):
            pb = bm_cyl(rc * 0.12, rc * 0.08, -0.47 * h, -0.40 * h + e, 8); bmesh.ops.transform(pb, matrix=Matrix.Rotation(math.pi / 2 * k, 4, 'Z') @ Matrix.Translation((rc * 0.5, 0, 0)), verts=pb.verts)
            parts.append(part('SM_MK_NavBuoy_%s_nozzle%d' % (lod, k), [pb], 'M_MK_Body'))
    parts.append(part('SM_MK_NavBuoy_%s_reflectors' % lod, ring_parts, 'M_MK_Reflector'))
    root = bpy.data.objects.new('SM_MK_NavBuoy_' + lod, None); SC.collection.objects.link(root)
    for o in parts:
        o.parent = root
    return root, parts


b0, p0 = buoy('LOD0', 16); b1, p1 = buoy('LOD1', 8)
b1.location = (MK['previewSpacingCm'], 0, 0)
fc, fuv = card(Vector((0, 0, 0)), (1, 0, 0), (0, 1, 0), MK['farCardCm'], MK['farCardCm'])
far = mesh_obj('SM_MK_BuoyFarCard', [tuple(v) for v in fc], [(0, 1, 2, 3)], fuv, [(0, 1, 1, 1)] * 4, mats=('M_MK_FarSprite',))
far.location = (2 * MK['previewSpacingCm'], 0, 0)


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == 'MESH')


rep['SM_MK_NavBuoy_LOD0'] = {'parts': [o.name for o in p0], 'triangles': tris(p0)}
rep['SM_MK_NavBuoy_LOD1'] = {'parts': [o.name for o in p1], 'triangles': tris(p1)}
for o in (sheath, streaks, ring, motes, burst):
    rep[o.name]['triangles'] = tris([o])
rep['SM_MK_BuoyFarCard'] = {'triangles': tris([far]), 'sizeCm': MK['farCardCm']}
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True,
          bake_space_transform=False, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=False,
          use_triangles=True, bake_anim=False, colors_type='LINEAR')


def export(objs, name, types=frozenset({'MESH', 'EMPTY'})):
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX, name + '.fbx'), object_types=set(types), **KW)


for o in (sheath, streaks, ring, motes, burst):
    export([o], o.name)
loc1 = b1.location.copy(); b1.location = (0, 0, 0)
export([b0] + p0, 'SM_MK_NavBuoy_LOD0'); export([b1] + p1, 'SM_MK_NavBuoy_LOD1')
b1.location = loc1; lf = far.location.copy(); far.location = (0, 0, 0); export([far], 'SM_MK_BuoyFarCard'); far.location = lf
json.dump(rep, open(REP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# triangulated mesh data (world space, Blender axes) for the CPU view composites and the luminance estimate (fl_view.py)
import numpy as np
NP = {}
for o in [sheath, streaks, ring, motes, burst] + p0 + p1 + [far]:
    me = o.data; mw = o.matrix_world
    V = np.array([tuple(mw @ v.co) for v in me.vertices], dtype=np.float64)
    N = np.array([tuple((mw.to_3x3() @ v.normal).normalized()) for v in me.vertices], dtype=np.float64)
    uvl = me.uv_layers.active; col = me.color_attributes.get('Col')
    T, UV, C = [], [], []
    for p in me.polygons:
        vs = list(p.vertices); ls = list(p.loop_indices)
        for i in range(1, len(vs) - 1):
            T.append((vs[0], vs[i], vs[i + 1]))
            UV.append([tuple(uvl.data[ls[k]].uv) if uvl else (0.0, 0.0) for k in (0, i, i + 1)])
            C.append([tuple(col.data[vs[k]].color) if col else (1, 1, 1, 1) for k in (0, i, i + 1)])
    NP[o.name + '|V'] = V; NP[o.name + '|N'] = N; NP[o.name + '|T'] = np.array(T, dtype=np.int32)
    NP[o.name + '|UV'] = np.array(UV, dtype=np.float64); NP[o.name + '|C'] = np.array(C, dtype=np.float64)
np.savez_compressed(os.path.splitext(REP)[0] + '.npz', **NP)
bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=False)
print('FL_GEOMETRY_OK', json.dumps({k: v.get('triangles') for k, v in rep.items()}), flush=True)

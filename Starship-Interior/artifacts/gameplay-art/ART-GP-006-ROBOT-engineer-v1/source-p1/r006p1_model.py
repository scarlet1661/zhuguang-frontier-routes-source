# ART-GP-006-ROBOT P1 (Claude, MAIN236): production candidate of the wheeled maintenance unit A, built on the frozen P0-fold interface.
# Kept exactly from staging-p0-fold (r006_model.py, copied verbatim below): the 21 bones (names, parents, heads, tails, roll 0 -> identical
# bind), units (native cm, scene scale 0.01), the Fold F mapping, wheel radius 12.1951 cm and the 47.89 cm/s reference. New here:
#   - three LOD meshes SK_RobotA_LOD0 / LOD1 / LOD2 (<= 24000 / 12000 / 4500 triangles), every vertex rigid on one bone (weight 1.0); the
#     mechanical paths and functional envelope of the greybox are kept (fine bevels go inward, no wider wheels or chassis)
#   - one UV atlas for all LODs (p1_geo islands, packed once from LOD0), face attributes zone / paint / part / island for the texture tools
#   - two material slots: M_RobotA_Shell (coated, bare metal, ID colour) and M_RobotA_Dark (rubber, sensor glass), one texture set
#   - SK_RobotA_GreyRef: the frozen greybox mesh rebuilt by the verbatim build_A, used only to compare envelopes under identical frames
#   - demonstration actions driven by F and by actual displacement (wheel angle = accumulated displacement / R, no root motion):
#     A_P1_sequence (parked -> deploy -> ready -> move -> wait -> blocked stop -> resume -> ready -> stow -> parked), A_fold_cycle,
#     A_fold_interrupt (stop mid-way and reverse at the contract rate 0.5 / s), A_move, A_wait, A_work (arm mechanism candidate only)
# Usage: blender -b --python r006p1_model.py -- <out .blend> <meta json> <geometry npz>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p1_geo as G

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, META_JSON, NPZ = argv[0], argv[1], argv[2]
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
SC = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
SC.render.fps = 30; SC.render.fps_base = 1.0

# ======================================================================== frozen P0-fold definitions (verbatim from staging-p0-fold)
FPS, SPEED, CYCLE = 30, 47.89, 1.6
WR = SPEED * CYCLE / (2 * math.pi)                                        # 12.195 cm: one wheel revolution per 1.6 s at 47.89 cm/s
NLOOP = int(round(CYCLE * FPS))                                           # 48 frame steps; frame 48 == frame 0
ZONE_RGB = {0: (0.42, 0.47, 0.46), 1: (0.62, 0.62, 0.60), 2: (0.10, 0.10, 0.10), 3: (0.78, 0.55, 0.12), 4: (0.05, 0.12, 0.14)}
COATED, BARE, RUBBER, IDC, GLASS = 0, 1, 2, 3, 4
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def frame(axis):
    a = axis.normalized()
    f = Vector((1, 0, 0)) - a * a.x
    if f.length < 1e-3:
        f = Vector((0, 0, 1)) - a * a.z
    f.normalize()
    return a, f, a.cross(f)                                              # along, forward-ish, side


def box(p0, p1, w0, d0, w1=None, d1=None, off=(0.0, 0.0), bevel=0.6):
    """Tapered box from p0 to p1: d along the forward-ish axis, w along the side axis; off shifts (forward, side)."""
    w1 = w0 if w1 is None else w1; d1 = d0 if d1 is None else d1
    a, f, s = frame(p1 - p0)
    pb = bmesh.new(); vs = []
    for c, w, d in ((p0, w0, d0), (p1, w1, d1)):
        c = c + f * off[0] + s * off[1]
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(pb.verts.new(c + f * (i * d / 2) + s * (j * w / 2)))
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        pb.faces.new([vs[k] for k in q])
    bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
    if bevel > 0:
        bmesh.ops.bevel(pb, geom=list(pb.edges), offset=bevel, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
    return pb


def abox(x0, x1, y0, y1, z0, z1, bevel=0.6):
    """Axis-aligned box (Blender cm); the bevel is capped at 30 % of the thinnest side so thin walls never collapse to zero-area faces."""
    bevel = min(bevel, 0.3 * min(x1 - x0, y1 - y0, z1 - z0))
    return box(Vector(((x0 + x1) / 2, (y0 + y1) / 2, z0)), Vector(((x0 + x1) / 2, (y0 + y1) / 2, z1)), y1 - y0, x1 - x0, bevel=bevel)


def cyl(p0, p1, r0, r1=None, seg=12, bevel=0.0):
    r1 = r0 if r1 is None else r1
    a, f, s = frame(p1 - p0)
    m = Matrix((f, s, a)).transposed().to_4x4(); m.translation = (p0 + p1) / 2
    pb = bmesh.new()
    bmesh.ops.create_cone(pb, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=(p1 - p0).length, matrix=m)
    bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
    if bevel > 0:
        cap = [e for e in pb.edges if all(abs((v.co - m.translation).dot(a)) > (p1 - p0).length / 2 - 1e-4 for v in e.verts)]
        bmesh.ops.bevel(pb, geom=cap, offset=bevel, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
    return pb


def V(x, y, z):
    return Vector((x, y, z))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ramp(f, f0, f1):
    return smooth((f - f0) / float(f1 - f0)) if f1 > f0 else float(f >= f1)


class Rig:
    """Armature from (name, head, tail, parent) with joints {bone: ('rot', axis) | ('slide', axis)}; the pivot of a rotation is the bone head."""

    def __init__(self, obname, bones, joints):
        ad = bpy.data.armatures.new(obname); ob = bpy.data.objects.new(obname, ad); SC.collection.objects.link(ob)
        for o in SC.objects:
            if o is not None:
                o.select_set(False)
        bpy.context.view_layer.update(); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for name, head, tail, parent in bones:
            eb = ad.edit_bones.new(name); eb.head = head; eb.tail = tail; eb.roll = 0.0
            if parent:
                eb.parent = ad.edit_bones[parent]; eb.use_connect = False
        bpy.ops.object.mode_set(mode='OBJECT')
        self.ob, self.names, self.joints = ob, [b[0] for b in bones], joints
        self.R = {b.name: b.matrix_local.copy() for b in ad.bones}
        self.Ri = {k: v.inverted() for k, v in self.R.items()}
        self.head = {b.name: b.head_local.copy() for b in ad.bones}
        for pb in ob.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        self._q = {}; self.ranges = {}

    def T(self, name, v):
        j = self.joints.get(name)
        if not j or abs(v) < 1e-12:
            return Matrix.Identity(4)
        if j[0] == 'rot':
            p = self.head[name]
            return Matrix.Translation(p) @ Matrix.Rotation(math.radians(v), 4, j[1]) @ Matrix.Translation(-p)
        return Matrix.Translation(j[1].normalized() * v)

    def set_pose(self, vals):
        for n in self.names:
            self.ob.pose.bones[n].matrix_basis = self.Ri[n] @ self.T(n, vals.get(n, 0.0)) @ self.R[n]

    def action(self, name, nframes, fn):
        ad = self.ob.animation_data_create()
        act = bpy.data.actions.new(name); act.use_fake_user = True; ad.action = act; self._q = {}
        for f in range(nframes):
            vals = fn(f); self.set_pose(vals)
            for n, v in vals.items():
                lo, hi = self.ranges.get(n, (0.0, 0.0)); self.ranges[n] = (min(lo, v), max(hi, v))
            for n in self.names:
                pb = self.ob.pose.bones[n]
                if n in self._q and self._q[n].dot(pb.rotation_quaternion) < 0:
                    pb.rotation_quaternion = -pb.rotation_quaternion
                self._q[n] = pb.rotation_quaternion.copy()
                pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f)
        return act

    def table(self):
        out = []
        for n in self.names:
            j = self.joints.get(n); b = self.ob.data.bones[n]
            rg = self.ranges.get(n)
            out.append({'bone': n, 'parent': b.parent.name if b.parent else None, 'pivotCm': [round(b.head_local.x, 3), round(-b.head_local.y, 3), round(b.head_local.z, 3)],
                        'joint': j[0] if j else 'fixed', 'axisUE': [round(j[1].x, 3), round(-j[1].y, 3), round(j[1].z, 3)] if j else None,
                        'demoRange': [round(rg[0], 3), round(rg[1], 3)] if (j and rg) else None, 'unit': ('deg' if j[0] == 'rot' else 'cm') if j else None})
        return out


class GreyBuilder:
    def __init__(self, name, rig):
        self.name, self.rig = name, rig; self.bm = bmesh.new(); self.parts = []
        self.dl = self.bm.verts.layers.deform.verify(); self.zl = self.bm.faces.layers.int.new('zone')

    def add(self, pname, bone, pb, zone):
        vmap = {}
        bi = self.rig.names.index(bone)
        for v in pb.verts:
            nv = self.bm.verts.new(v.co); nv[self.dl][bi] = 1.0; vmap[v] = nv
        n = 0
        for fc in pb.faces:
            nf = self.bm.faces.new([vmap[v] for v in fc.verts]); nf[self.zl] = zone; nf.material_index = 1 if zone in (RUBBER, GLASS) else 0; n += 1
        pb.free()
        self.parts.append({'name': pname, 'bone': bone, 'zone': zone, 'faces': n})

    def finish(self):
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me); self.bm.free()
        ob = bpy.data.objects.new(self.name, me); SC.collection.objects.link(ob)
        for b in self.rig.names:
            ob.vertex_groups.new(name=b)
        ob.parent = self.rig.ob
        mod = ob.modifiers.new('Armature', 'ARMATURE'); mod.object = self.rig.ob
        return ob


def ik2(sx, sz, wx, wz, l1, l2, up=True):
    """Planar two-link IK: elevation angles (deg, from forward toward up) of link 1 and link 2 reaching (wx, wz) from (sx, sz)."""
    dx, dz = wx - sx, wz - sz; d = min(math.hypot(dx, dz), l1 + l2 - 1e-6)
    a = math.atan2(dz, dx); c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); b = math.acos(max(-1.0, min(1.0, c)))
    t1 = a + b if up else a - b
    ex, ez = sx + l1 * math.cos(t1), sz + l1 * math.sin(t1)
    return math.degrees(t1), math.degrees(math.atan2(wz - ez, wx - ex))


A_MOD = 13.0
A_WW = 2.6
A_UZ = 34.6
A_SH = (2.0, A_UZ + 70.4)
A_L1, A_L2, A_L3 = 34.0, 30.0, 14.0
A_MAST = (-6.5, 2.0)
A_FOLD_MAST = -34.5
A_CH = (-11.3, -1.7, -2.8, 6.8)
A_PK = (-11.3, 9.5, -7.0, 11.0, 66.5)
A_SLIDE = (16.0, 10.6)
A_TILT_Z = A_UZ + 111.4
A_WHEELS = [('fl', 1, 1), ('fr', 1, -1), ('bl', -1, 1), ('br', -1, -1)]


def rig_A(name):
    mx, my = A_MAST; u = A_UZ
    bones = [('root', V(0, 0, 0), V(0, 8, 0), None),
             ('chassis', V(0, 0, 8), V(0, 0, 30), 'root')]
    for nm, sx, sy in A_WHEELS:
        x, y = sx * A_MOD, sy * A_MOD
        bones += [('steer_' + nm, V(x, y, 30.6), V(x, y, 22.0), 'chassis'), ('wheel_' + nm, V(x, y + 3.0, WR), V(x, y - 3.0, WR), 'steer_' + nm)]
    bones += [('trunk', V(0, 2, u + 0.4), V(0, 2, u + 76.4), 'chassis'),
              ('drawer_1', V(12, 2, u + 13.2), V(20, 2, u + 13.2), 'trunk'),
              ('drawer_2', V(12, 2, u + 28.2), V(20, 2, u + 28.2), 'trunk'),
              ('drawer_3', V(12, 2, u + 43.2), V(20, 2, u + 43.2), 'trunk'),
              ('mast_1', V(mx, my, u + 40.0), V(mx, my, u + 96.6), 'trunk'),
              ('mast_2', V(mx, my, u + 83.0), V(mx, my, u + 101.9), 'mast_1'),
              ('sensor_pan', V(mx, my, u + 102.3), V(mx, my, u + 105.6), 'mast_2'),
              ('sensor_tilt', V(mx, 9.0, A_TILT_Z), V(mx, -5.0, A_TILT_Z), 'sensor_pan'),
              ('arm_upper', V(A_SH[0], -15.6, A_SH[1]), V(A_SH[0], -15.6, A_SH[1] - A_L1), 'trunk'),
              ('arm_fore', V(A_SH[0], -20.6, A_SH[1] - A_L1), V(A_SH[0], -20.6, A_SH[1] - A_L1 + A_L2), 'arm_upper'),
              ('arm_tool', V(A_SH[0], -21.2, A_SH[1] - A_L1 + A_L2), V(A_SH[0], -21.2, A_SH[1] - A_L1 + A_L2 + 10), 'arm_fore')]
    joints = {'root': ('rot', Z), 'drawer_1': ('slide', X), 'drawer_2': ('slide', X), 'drawer_3': ('slide', X), 'mast_1': ('slide', Z), 'mast_2': ('slide', Z),
              'sensor_pan': ('rot', Z), 'sensor_tilt': ('rot', Y), 'arm_upper': ('rot', Y), 'arm_fore': ('rot', Y), 'arm_tool': ('rot', Y)}
    for nm, _, _ in A_WHEELS:
        joints['steer_' + nm] = ('rot', Z); joints['wheel_' + nm] = ('rot', Y)
    return Rig(name, bones, joints)


def build_A(rig, name):
    B = GreyBuilder(name, rig); u = A_UZ
    B.add('battery_column', 'chassis', cyl(V(0, 0, 8.0), V(0, 0, 27.2), 5.2, seg=14), BARE)
    B.add('deck', 'chassis', cyl(V(0, 0, 26.6), V(0, 0, u), 27.0, seg=16, bevel=0.8), COATED)
    B.add('deck_edge', 'chassis', cyl(V(0, 0, 27.4), V(0, 0, 30.2), 27.6, seg=16), RUBBER)
    B.add('deck_band', 'chassis', cyl(V(0, 0, 32.4), V(0, 0, 33.2), 27.3, seg=16), IDC)
    for k, (cx, cy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        x0, x1 = sorted((cx * 20.6, cx * 26.4)) if cx else (-2.5, 2.5)
        y0, y1 = sorted((cy * 20.6, cy * 26.4)) if cy else (-2.5, 2.5)
        B.add('nose_%d' % k, 'chassis', abox(x0, x1, y0, y1, 12.0, 26.9, bevel=0.5), COATED)
        px0, px1 = sorted((cx * 26.2, cx * 27.5)) if cx else (-2.2, 2.2)
        py0, py1 = sorted((cy * 26.2, cy * 27.5)) if cy else (-2.2, 2.2)
        B.add('nose_pad_%d' % k, 'chassis', abox(px0, px1, py0, py1, 12.6, 21.4, bevel=0.3), RUBBER)
    for nm, sx, sy in A_WHEELS:
        x, y = sx * A_MOD, sy * A_MOD; st, wh = 'steer_' + nm, 'wheel_' + nm
        B.add('steer_motor_' + nm, st, cyl(V(x, y, 26.4), V(x, y, 30.6), 4.0, seg=14), BARE)
        B.add('fork_crown_' + nm, st, abox(x - 2.0, x + 2.0, y - 4.0, y + 4.0, 2 * WR + 0.8, 26.8, bevel=0.3), COATED)
        for s in (1, -1):
            B.add('fork_plate_%s%+d' % (nm, s), st, abox(x - 2.0, x + 2.0, *sorted((y + s * 3.4, y + s * 4.0)), WR - 2.4, 2 * WR + 1.0, bevel=0.2), COATED)
        B.add('tyre_' + nm, wh, cyl(V(x, y + A_WW, WR), V(x, y - A_WW, WR), WR, seg=20, bevel=0.6), RUBBER)
        B.add('rim_' + nm, wh, cyl(V(x, y + 3.0, WR), V(x, y - 3.0, WR), 4.4, seg=12), BARE)
        B.add('axle_' + nm, wh, cyl(V(x, y + 4.0, WR), V(x, y - 4.0, WR), 1.6, seg=10), BARE)
        for s in (1, -1):
            B.add('spoke_%s%+d' % (nm, s), wh, abox(x - 0.9, x + 0.9, *sorted((y + s * 3.05, y + s * 3.3)), WR - 7.6, WR + 7.6, bevel=0.1), IDC if s == sy else BARE)
    B.add('trunk_collar', 'trunk', abox(-14.4, 14.4, -12.4, 16.4, u - 0.6, u + 2.8, bevel=0.8), COATED)
    cx0, cx1, cy0, cy1 = A_CH; px0, px1, py0, py1, pf = A_PK; TX0, TX1, TY0, TY1 = -12.0, 12.0, -10.5, 14.5
    B.add('trunk_front', 'trunk', abox(cx1, TX1, TY0, TY1, u + 0.6, u + pf, bevel=1.0), COATED)
    B.add('trunk_ch_left', 'trunk', abox(TX0, cx1, cy1, TY1, u + 0.6, u + pf, bevel=0.8), COATED)
    B.add('trunk_ch_right', 'trunk', abox(TX0, cx1, TY0, cy0, u + 0.6, u + pf, bevel=0.8), COATED)
    B.add('trunk_ch_back', 'trunk', abox(TX0, cx0, cy0, cy1, u + 0.6, u + pf, bevel=0.3), COATED)
    for nm_, b_, rx in (('front', (px1, TX1, TY0, TY1), 0.15), ('back', (TX0, px0, TY0, TY1), 0.15),
                        ('left', (px0 + 0.2, px1 - 0.2, py1, TY1), -0.4), ('right', (px0 + 0.2, px1 - 0.2, TY0, py0), -0.4)):
        B.add('pocket_' + nm_, 'trunk', abox(*b_, u + pf - 0.5, u + 76.8, bevel=0.5 if rx > 0 else 0.4), COATED)
        B.add('pocket_rim_' + nm_, 'trunk', abox(b_[0] - rx, b_[1] + rx, b_[2] - 0.15, b_[3] + 0.15, u + 76.4, u + 77.6, bevel=0.3), BARE)
    for i, (z0, z1) in enumerate(((6.4, 20.0), (21.4, 35.0), (36.4, 50.0)), 1):
        bn = 'drawer_%d' % i; z0, z1 = u + z0, u + z1; zc = (z0 + z1) / 2
        B.add('drawer_front_%d' % i, bn, abox(11.6, 13.4, -8.0, 12.0, z0, z1, bevel=0.5), COATED)
        B.add('drawer_pull_%d' % i, bn, abox(13.4, 14.9, -2.0, 6.0, zc - 0.9, zc + 0.9, bevel=0.3), IDC)
        B.add('drawer_tray_%d' % i, bn, abox(-1.3, 11.8, -7.2, 11.2, z0 + 0.8, z1 - 2.6, bevel=0.4), BARE)
    B.add('tool_rail', 'trunk', abox(-14.0, -11.6, -6.0, 10.0, u + 12.4, u + 62.4, bevel=0.4), BARE)
    for k, y in enumerate((-3.0, 2.0, 7.0)):
        B.add('tool_holster_%d' % k, 'trunk', cyl(V(-15.4, y, u + 23.4 + 3 * k), V(-15.4, y, u + 51.4 + 3 * k), 1.8, seg=10), RUBBER)
    B.add('status_plate', 'trunk', abox(-6.0, 6.0, 13.6, 15.2, u + 58.4, u + 70.4, bevel=0.4), IDC)
    B.add('status_window', 'trunk', abox(-4.0, 4.0, 15.1, 15.6, u + 61.4, u + 63.8, bevel=0.15), GLASS)
    for nm_, b_ in (('front', (cx1, 12.7, -11.3, 15.3)), ('left', (-12.7, cx1, cy1, 15.3)), ('right', (-12.7, cx1, -11.3, cy0)), ('back', (-12.7, cx0, cy0, cy1))):
        B.add('waist_band_' + nm_, 'trunk', abox(*b_, u + 51.0, u + 53.4, bevel=0.5 if nm_ != 'back' else 0.2), RUBBER)
    B.add('front_strip', 'trunk', abox(11.4, 12.8, -8.0, 12.0, u + 55.0, u + 59.4, bevel=0.3), IDC)
    B.add('front_lamp', 'trunk', abox(12.6, 13.2, -6.0, 10.0, u + 56.2, u + 58.2, bevel=0.15), GLASS)
    for x in (-6.5, 6.5):
        B.add('handle_post_%+d' % int(x), 'trunk', abox(x - 0.9, x + 0.9, 14.0, 17.6, u + 40.2, u + 42.2, bevel=0.2), BARE)
    B.add('handle_bar', 'trunk', abox(-8.4, 8.4, 17.0, 18.6, u + 39.9, u + 42.5, bevel=0.4), RUBBER)
    B.add('status_beacon', 'trunk', cyl(V(10.7, 12.6, u + 77.2), V(10.7, 12.6, u + 79.0), 1.1, 0.9, seg=12), IDC)
    B.add('arm_boss', 'trunk', cyl(V(A_SH[0], -9.4, A_SH[1]), V(A_SH[0], -12.9, A_SH[1]), 5.0, seg=14), BARE)
    mx, my = A_MAST
    B.add('mast_stage1', 'mast_1', cyl(V(mx, my, u + 40.0), V(mx, my, u + 96.6), 4.4, seg=14), BARE)
    B.add('mast_band', 'mast_1', cyl(V(mx, my, u + 93.5), V(mx, my, u + 97.0), 4.7, seg=14), IDC)
    B.add('mast_stage2', 'mast_2', cyl(V(mx, my, u + 83.0), V(mx, my, u + 101.9), 3.3, seg=12), BARE)
    B.add('pan_collar', 'sensor_pan', cyl(V(mx, my, u + 101.5), V(mx, my, u + 104.6), 4.4, seg=14), BARE)
    t = A_TILT_Z
    for s in (1, -1):
        B.add('yoke_plate_%+d' % s, 'sensor_pan', abox(mx - 2.4, mx + 2.4, *sorted((my + s * 7.5, my + s * 8.3)), u + 104.2, t + 1.8, bevel=0.3), BARE)
    B.add('yoke_base', 'sensor_pan', abox(mx - 2.4, mx + 2.4, my - 8.3, my + 8.3, u + 103.4, u + 104.8, bevel=0.3), BARE)
    B.add('sensor_body', 'sensor_tilt', abox(mx - 2.5, mx + 14.0, my - 7.2, my + 7.2, t - 3.4, t + 5.6, bevel=1.0), COATED)
    B.add('sensor_stripe', 'sensor_tilt', abox(mx + 0.5, mx + 10.5, my + 7.0, my + 7.6, t + 2.6, t + 4.4, bevel=0.15), IDC)
    fx = mx + 14.0
    B.add('thermal_bezel', 'sensor_tilt', cyl(V(fx - 0.4, my + 3.6, t + 0.6), V(fx + 0.8, my + 3.6, t + 0.6), 3.6, seg=16), BARE)
    B.add('thermal_lens', 'sensor_tilt', cyl(V(fx + 0.6, my + 3.6, t + 0.6), V(fx + 1.3, my + 3.6, t + 0.6), 2.8, seg=16), GLASS)
    B.add('range_lens', 'sensor_tilt', cyl(V(fx - 0.2, my + 3.6, t + 4.0), V(fx + 0.7, my + 3.6, t + 4.0), 1.2, seg=12), GLASS)
    B.add('lamp_slit', 'sensor_tilt', abox(fx - 0.3, fx + 0.5, my - 5.4, my - 3.6, t - 2.0, t + 4.6, bevel=0.15), GLASS)
    B.add('range_puck', 'sensor_tilt', cyl(V(mx - 2.0, my, t + 5.4), V(mx - 2.0, my, t + 7.6), 2.4, seg=14), BARE)
    sx, sz = A_SH
    B.add('shoulder_hub', 'arm_upper', cyl(V(sx, -12.6, sz), V(sx, -17.8, sz), 4.8, seg=16, bevel=0.4), BARE)
    B.add('upper_link', 'arm_upper', abox(sx - 3.0, sx + 3.0, -17.8, -13.6, sz - A_L1 + 2.0, sz - 2.0, bevel=0.5), COATED)
    ez = sz - A_L1
    B.add('elbow_hub', 'arm_fore', cyl(V(sx, -13.0, ez), V(sx, -23.0, ez), 3.8, seg=14), BARE)
    B.add('fore_link', 'arm_fore', abox(sx - 2.4, sx + 2.4, -22.6, -18.6, ez + 2.0, ez + A_L2 - 2.0, bevel=0.5), COATED)
    B.add('fore_band', 'arm_fore', abox(sx - 2.8, sx + 2.8, -23.0, -18.2, ez + 16.0, ez + 19.0, bevel=0.3), IDC)
    wz = ez + A_L2
    B.add('wrist_hub', 'arm_tool', cyl(V(sx, -18.4, wz), V(sx, -23.4, wz), 3.0, seg=12), BARE)
    B.add('tool_head', 'arm_tool', abox(sx - 3.6, sx + 3.6, -24.0, -18.4, wz + 1.6, wz + 9.6, bevel=0.6), COATED)
    B.add('tool_bit', 'arm_tool', cyl(V(sx, -21.2, wz + 9.0), V(sx, -21.2, wz + 14.0), 1.0, seg=10), BARE)
    for k, x0 in enumerate((sx - 3.2, sx + 1.8)):
        B.add('jaw_pad_%d' % k, 'arm_tool', abox(x0, x0 + 1.4, -23.6, -18.8, wz + 9.2, wz + 13.2, bevel=0.2), RUBBER)
    B.add('tool_lamp', 'arm_tool', abox(sx + 3.5, sx + 3.9, -22.8, -19.6, wz + 3.0, wz + 5.0, bevel=0.1), GLASS)
    return B


def arm_phi(t1, t2, t3):
    pu = -90.0 - t1; pf = 90.0 - pu - t2; pt = 90.0 - pu - pf - t3
    return pu, pf, pt


A_PANEL = (50.0, 124.0)
_w = (A_PANEL[0] - A_L3, A_PANEL[1])
_w0 = (A_SH[0], A_SH[1] - A_L1 + A_L2)


def a_arm(k, dx=0.0):
    wx, wz = _w0[0] + (_w[0] - _w0[0]) * k + dx, _w0[1] + (_w[1] - _w0[1]) * k
    t1, t2 = ik2(A_SH[0], A_SH[1], wx, wz, A_L1, A_L2, up=False)
    return arm_phi(t1, t2, 90.0 * (1.0 - k))


A_WORK = a_arm(1.0)
A_TILT_WORK = math.degrees(math.atan2((A_TILT_Z + sum(A_SLIDE)) - A_PANEL[1], A_PANEL[0] - A_MAST[0]))
A_RC = math.hypot(A_MOD, A_MOD)


def a_wheels(steer=None, spin=0.0):
    out = {}
    for nm, _, _ in A_WHEELS:
        out['steer_' + nm] = steer[nm] if isinstance(steer, dict) else (steer or 0.0)
        out['wheel_' + nm] = spin[nm] if isinstance(spin, dict) else spin
    return out


def a_wait(f):
    keys = [(0, 0.0), (30, 0.0), (60, 35.0), (95, 35.0), (125, -30.0), (160, -30.0), (180, 0.0)]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            pan = v0 + (v1 - v0) * smooth((f - f0) / (f1 - f0)); break
    return {'sensor_pan': pan, 'sensor_tilt': 4.0 * math.sin(2 * math.pi * f / 180.0)}


def a_work(f):
    k_out = ramp(f, 0, 60) * (1 - ramp(f, 150, 205)); k_arm = ramp(f, 10, 70) * (1 - ramp(f, 150, 208))
    k_dr = ramp(f, 30, 60) * (1 - ramp(f, 140, 170))
    hold = ramp(f, 70, 80) * (1 - ramp(f, 140, 150))
    pu, pf, pt = a_arm(k_arm, dx=hold * 1.5 * (math.cos(2 * math.pi * (f - 70) / 40.0) - 1.0))
    return {'mast_1': A_SLIDE[0] * k_out, 'mast_2': A_SLIDE[1] * k_out, 'sensor_tilt': A_TILT_WORK * k_out + 3.0 * hold * math.sin(2 * math.pi * f / 50.0),
            'sensor_pan': -6.0 * hold * math.sin(2 * math.pi * f / 80.0), 'drawer_2': 16.0 * k_dr,
            'arm_upper': pu, 'arm_fore': pf, 'arm_tool': pt}


A_PARK = {'fl': 45.0, 'fr': -45.0, 'bl': -45.0, 'br': 45.0}


def fold_vals(F, base=None):
    base = base or {}; k = 1.0 - smooth(F / 0.2); park = smooth((F - 0.8) / 0.2)
    out = a_wheels({n: v * park for n, v in A_PARK.items()}, 0.0)
    out.update({'sensor_pan': base.get('sensor_pan', 0.0) * k, 'sensor_tilt': base.get('sensor_tilt', 0.0) * k, 'mast_1': A_FOLD_MAST * smooth((F - 0.15) / 0.70)})
    return out


# ======================================================================== P1 production meshes
LOD_TRIS = (24000, 12000, 4500)
PAINTS = ['coat_light', 'coat_dark', 'steel', 'steel_polished', 'alloy', 'rubber', 'tyre', 'amber', 'glass', 'lamp']
SHELL_ZONES = (COATED, BARE, IDC)


def bm_geo(bm, prefer):
    bm.verts.index_update(); bm.faces.ensure_lookup_table()
    Vv = [tuple(v.co) for v in bm.verts]; faces = [[v.index for v in f.verts] for f in bm.faces]
    g = G.Geo(); g.V = Vv
    for f, (key, st) in zip(faces, G.assign_planes(Vv, faces, prefer)):
        g.face(f, key, st)
    bm.free()
    return g


def cbox(x0, x1, y0, y1, z0, z1, b=0.0):
    """chamfered axis-aligned box (bevel capped at 30 % of the thinnest side, like the greybox)"""
    b = min(b, 0.3 * min(x1 - x0, y1 - y0, z1 - z0))
    pb = bmesh.new()
    bmesh.ops.create_cube(pb, size=1.0)
    for v in pb.verts:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
    if b > 1e-6:
        bmesh.ops.bevel(pb, geom=list(pb.edges), offset=b, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
    prefer = (0, 1, 2) if (y1 - y0) >= (x1 - x0) else (1, 0, 2)
    return bm_geo(pb, prefer)


def vox(xs, ys, zs, filled, b=0.0, bevel_edge=None, dissolve=True):
    """Boundary of a union of grid cells (no internal or coplanar duplicate faces), optional bevel of the edges picked by bevel_edge
    (edge midpoint -> bool), coplanar quads merged (limited dissolve). Returns a Geo with plane islands."""
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    F = lambda i, j, k: 0 <= i < nx and 0 <= j < ny and 0 <= k < nz and filled((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2, (zs[k] + zs[k + 1]) / 2)
    pb = bmesh.new(); vmap = {}

    def vert(i, j, k):
        if (i, j, k) not in vmap:
            vmap[(i, j, k)] = pb.verts.new((xs[i], ys[j], zs[k]))
        return vmap[(i, j, k)]
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                if not F(i, j, k):
                    continue
                for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)):
                    n = [i, j, k]; n[ax] += d
                    if F(*n):
                        continue
                    c = [i, j, k]
                    if d > 0:
                        c[ax] += 1
                    o1, o2 = [a for a in range(3) if a != ax]
                    q = []
                    for a1, a2 in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = list(c); p[o1] += a1; p[o2] += a2; q.append(vert(*p))
                    f = pb.faces.new(q); f.normal_update()
                    nn = [0.0, 0.0, 0.0]; nn[ax] = float(d)
                    if f.normal.dot(Vector(nn)) < 0:
                        f.normal_flip()
    pb.normal_update()
    if b > 1e-6 and bevel_edge is not None:
        es = [e for e in pb.edges if bevel_edge(tuple((e.verts[0].co + e.verts[1].co) / 2)) and len(e.link_faces) == 2
              and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5]
        if es:
            bmesh.ops.bevel(pb, geom=es, offset=b, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
        bmesh.ops.dissolve_degenerate(pb, dist=1e-3, edges=list(pb.edges))   # bevel leaves zero-length edges where chains cross grid points
    if dissolve:
        bmesh.ops.dissolve_limit(pb, angle_limit=math.radians(0.01), use_dissolve_boundaries=False, verts=list(pb.verts), edges=list(pb.edges))
    bmesh.ops.triangulate(pb, faces=list(pb.faces), quad_method='BEAUTY', ngon_method='BEAUTY')   # n-gons keep collinear grid points
    bmesh.ops.dissolve_degenerate(pb, dist=1e-3, edges=list(pb.edges))
    pb.normal_update()
    return bm_geo(pb, (0, 1, 2))


def box_edge_pred(x0, x1, y0, y1, z0, z1, top=True, bottom=False, eps=1e-4):
    """edges on the outer bounding box: vertical corners and (optionally) the top / bottom perimeter"""
    def on(v, a, b_):
        return abs(v - a) < eps or abs(v - b_) < eps
    def pred(m):
        x, y, z = m; ex, ey, ez = on(x, x0, x1), on(y, y0, y1), on(z, z0, z1)
        if ex and ey:
            return True
        if ez and (ex or ey):
            return (top and abs(z - z1) < eps) or (bottom and abs(z - z0) < eps)
        return False
    return pred


def lath(p0, axis, prof, tags, seg, lod_idx=None, cap0=None, cap1=None, phase=0.0, closed=False, rref=None):
    """lathe with an optional subset of the LOD0 profile (keeps LOD0 strip parameters)"""
    t_of = None
    if lod_idx is not None:
        full = prof; prof, t_of = G.subset(full, lod_idx)
        tg = []
        for a_, b_ in zip(lod_idx, lod_idx[1:]):
            span = set(tags[a_:b_])
            assert len(span) == 1, ('lod span crosses islands', span)
            tg.append(tags[a_])
        tags = tg
    return G.lathe(tuple(p0), tuple(axis), prof, tags, seg, phase_deg=phase, cap0=cap0, cap1=cap1, t_of=t_of, rref=rref, closed=closed)


def cyl_l(p0, p1, r, seg, b=0.0, cap0=True, cap1=True, r1=None):
    """simple chamfered cylinder / cone from p0 to p1 as a lathe: islands d0 (start disc), s (side strip), d1 (end disc)"""
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; a = (p1 - p0).normalized(); r1 = r if r1 is None else r1
    if b > 1e-6:
        prof = [(r - b, 0.0), (r, b), (r1, L - b), (r1 - b, L)]; tags = ['d:d0', 's:s', 'd:d1']
    else:
        prof = [(r, 0.0), (r1, L)]; tags = ['s:s']
    return G.lathe(tuple(p0), tuple(a), prof, tags, seg, cap0='d:d0' if cap0 else None, cap1='d:d1' if cap1 else None)


class Part:
    def __init__(self, name, bone, geo, zone, paint, weight=1.0, smooth=False, islw=None):
        self.name, self.bone, self.geo, self.zone, self.paint, self.weight, self.smooth, self.islw = name, bone, geo, zone, paint, weight, smooth, islw or {}


def build_p1(lod):
    """all P1 parts of one LOD (Blender cm; +Y = robot left). Dimensions follow the greybox; see README for the design notes."""
    P = []; u = A_UZ; L3 = lambda a, b, c: (a, b, c)[lod]

    def add(name, bone, geo, zone, paint, weight=1.0, smooth=False, islw=None, lods=(0, 1, 2)):
        if lod in lods:
            P.append(Part(name, bone, geo, zone, paint, weight, smooth, islw))
    LOWW = {'nz': 0.25}                                                   # downward faces of high parts are rarely seen
    # ---------------- chassis: battery pack, drum deck, rubber bumper, four crash guards with rubber pads
    fins = [(4.6, 8.0), (5.2, 8.6), (5.2, 10.2)]
    for kf in range(6):
        h = 10.2 + kf * 2.3
        fins += [(4.75, h + 0.35), (4.75, h + 1.25), (5.2, h + 1.6), (5.2, h + 2.3)]
    fins += [(5.2, 27.2)]
    bt = ['s:s'] * (len(fins) - 1)
    idx = list(range(len(fins))) if lod == 0 else [0, 1, 2, len(fins) - 1] if lod == 1 else [0, len(fins) - 1]
    add('battery_pack', 'chassis', lath((0, 0, 0), (0, 0, 1), fins, bt, L3(24, 16, 10), lod_idx=idx, cap0='d:d0', cap1='d:d1'), COATED, 'coat_dark', 0.7,
        smooth=True, islw={'d:d1': 0.1})
    dprof = [(26.2, 26.6), (27.0, 27.4), (27.0, 33.8), (26.2, 34.6)]
    add('deck', 'chassis', lath((0, 0, 0), (0, 0, 1), dprof, ['d:d0', 's:s', 'd:d1'], L3(48, 32, 20), cap0='d:d0', cap1='d:d1'), COATED, 'coat_dark', 1.0,
        smooth=True, islw={'d:d0': 0.35, 'd:d1': 0.3})
    bprof = [(26.8, 27.3), (27.35, 27.3), (27.6, 27.6), (27.6, 30.0), (27.35, 30.3), (26.8, 30.3), (26.8, 27.3)]
    bidx = list(range(7)) if lod < 2 else [0, 1, 3, 4, 5, 6]
    add('bumper', 'chassis', lath((0, 0, 0), (0, 0, 1), bprof, ['s:s'] * 6, L3(48, 32, 20), lod_idx=bidx, closed=True), RUBBER, 'rubber', 0.8, smooth=True)
    for k, (cx, cy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        x0, x1 = sorted((cx * 20.6, cx * 26.4)) if cx else (-2.5, 2.5)
        y0, y1 = sorted((cy * 20.6, cy * 26.4)) if cy else (-2.5, 2.5)
        add('guard_%d' % k, 'chassis', cbox(x0, x1, y0, y1, 12.0, 26.9, L3(0.5, 0.5, 0.0)), COATED, 'coat_dark', 1.0)
        px0, px1 = sorted((cx * 26.2, cx * 27.5)) if cx else (-2.2, 2.2)
        py0, py1 = sorted((cy * 26.2, cy * 27.5)) if cy else (-2.2, 2.2)
        add('guard_pad_%d' % k, 'chassis', cbox(px0, px1, py0, py1, 12.6, 21.4, L3(0.3, 0.3, 0.0)), RUBBER, 'rubber', 1.0)
    # ---------------- four steering modules (bone steer_*): slewing ring, fork crown, fork plates, axle bosses
    for nm, sx, sy in A_WHEELS:
        x, y = sx * A_MOD, sy * A_MOD; st, wh = 'steer_' + nm, 'wheel_' + nm
        rp = [(4.2, 25.6), (4.6, 25.95), (4.6, 26.55), (4.3, 26.9)]
        add('slew_ring_' + nm, st, lath((x, y, 0), (0, 0, 1), rp, ['d:d0', 's:s', 'd:d1'], L3(24, 16, 10), cap0='d:d0', cap1='d:d1'), BARE, 'steel', 0.6,
            smooth=True, islw={'d:d1': 0.1}, lods=(0, 1))
        add('fork_crown_' + nm, st, cbox(x - 2.0, x + 2.0, y - 4.2, y + 4.2, 2 * WR + 0.8, 26.8, L3(0.4, 0.4, 0.0)), COATED, 'coat_dark', 0.8, islw=LOWW)
        for s in (1, -1):
            add('fork_plate_%s%+d' % (nm, s), st, cbox(x - 1.8, x + 1.8, *sorted((y + s * 3.4, y + s * 4.0)), WR - 2.4, 2 * WR + 1.0, L3(0.2, 0.2, 0.0)),
                COATED, 'coat_dark', 0.9)
            add('axle_boss_%s%+d' % (nm, s), st, cyl_l((x, y + s * 3.9, WR), (x, y + s * 4.5, WR), 1.9, L3(16, 10, 8), L3(0.15, 0.0, 0.0)),
                BARE, 'steel', 0.6, smooth=True, lods=(0, 1))
    # ---------------- four wheels (bone wheel_*): tyre with rounded shoulders, alloy wheel (hub, dished disc, rim), axle
        tp = [(8.0, -2.3), (10.6, -2.6), (11.25, -2.55), (11.75, -2.3), (12.195, -1.7), (12.195, 1.7), (11.75, 2.3), (11.25, 2.55), (10.6, 2.6), (8.0, 2.3),
              (8.0, -2.3)]
        tt = ['s:swa', 's:swa', 's:tread', 's:tread', 's:tread', 's:tread', 's:tread', 's:swb', 's:swb', 's:bead']
        tidx = list(range(11)) if lod == 0 else [0, 2, 3, 4, 5, 6, 7, 9, 10] if lod == 1 else [0, 2, 4, 5, 7, 9, 10]
        tseg = L3(30, 22, 14); ph = (270.0 % (360.0 / tseg))
        add('tyre_' + nm, wh, lath((x, y, WR), (0, -1, 0), tp, tt, tseg, lod_idx=tidx, phase=ph, closed=True, rref={'s:swa': 9.9, 's:swb': 9.9}),
            RUBBER, 'tyre', 0.8, smooth=True, islw={'s:bead': 0.15})
        rp = [(1.2, -3.0), (4.0, -3.0), (4.4, -2.8), (4.4, -1.2), (4.8, -1.0), (7.2, -1.0), (7.5, -2.45), (8.15, -2.45), (8.15, 2.45), (7.5, 2.45),
              (7.2, 1.0), (4.8, 1.0), (4.4, 1.2), (4.4, 2.8), (4.0, 3.0), (1.2, 3.0), (1.2, -3.0)]
        rt = ['d:hubA', 'd:hubA', 's:hubSa', 'd:discA', 'd:discA', 's:rimA', 'd:lipA', 's:rimO', 'd:lipB', 's:rimB', 'd:discB', 'd:discB', 's:hubSb', 'd:hubB',
              'd:hubB', 's:bore']
        ridx = list(range(17)) if lod == 0 else [0, 2, 3, 5, 6, 7, 8, 9, 10, 12, 13, 15, 16]
        add('wheel_disc_' + nm, wh, lath((x, y, WR), (0, -1, 0), rp, rt, L3(24, 16, 8), lod_idx=ridx, phase=ph, closed=True), BARE, 'alloy', 0.8, smooth=True,
            islw={'s:rimO': 0.15, 's:bore': 0.1})
        add('axle_' + nm, wh, cyl_l((x, y + 4.3, WR), (x, y - 4.3, WR), 1.6, L3(12, 8, 6)), BARE, 'steel', 0.4, smooth=True)
    # ---------------- trunk (bone trunk): one solid with the mast shaft, three drawer bays and the head pocket
    cx0, cx1, cy0, cy1 = A_CH; px0, px1, py0, py1, pf = A_PK; TX0, TX1, TY0, TY1 = -12.0, 12.0, -10.5, 14.5
    BAYS = [(u + 6.8, u + 18.2), (u + 21.8, u + 33.2), (u + 36.8, u + 48.2)]; BY0, BY1, BX0 = -7.6, 11.6, -1.5
    zb, ztop = u + 0.6, u + 76.8
    xs = [TX0, cx0, cx1, BX0, px1, TX1]; ys = [TY0, BY0, py0, cy0, cy1, py1, BY1, TY1]
    zs = sorted({zb, ztop, u + pf} | {z for bz in BAYS for z in bz})

    def trunk_fill(x, y, z):
        if cx0 < x < cx1 and cy0 < y < cy1:
            return False                                                  # mast shaft, full height (its floor is the collar)
        if z > u + pf and px0 < x < px1 and py0 < y < py1:
            return False                                                  # head pocket
        if lod < 2 and BX0 < x < TX1 and BY0 < y < BY1 and any(a < z < b_ for a, b_ in BAYS):
            return False                                                  # drawer bays (LOD2 keeps the block closed)
        return True
    add('trunk_body', 'trunk', vox(xs, ys, zs, trunk_fill, L3(0.8, 0.8, 0.0), box_edge_pred(TX0, TX1, TY0, TY1, zb, ztop)), COATED, 'coat_light', 1.0,
        islw={'nz%+.3f' % zb: 0.1, 'px%+.3f' % cx0: 0.35, 'nx%+.3f' % cx1: 0.35, 'py%+.3f' % cy0: 0.35, 'ny%+.3f' % cy1: 0.35})
    add('collar', 'trunk', cbox(-14.4, 14.4, -12.4, 16.4, u - 0.6, u + 2.8, L3(0.8, 0.8, 0.0)), COATED, 'coat_dark', 0.9, islw={'nz%+.3f' % (u - 0.6): 0.1})
    ring = lambda X0, X1, Y0, Y1, x0, x1, y0, y1: (lambda x, y, z: X0 < x < X1 and Y0 < y < Y1 and not (x0 < x < x1 and y0 < y < y1))
    add('waist_ring', 'trunk', vox([-12.7, -11.5, 11.5, 12.7], [-11.3, -9.7, 13.7, 15.3], [u + 51.0, u + 53.4], ring(-12.7, 12.7, -11.3, 15.3, -11.5, 11.5, -9.7, 13.7),
                                  L3(0.3, 0.3, 0.0), box_edge_pred(-12.7, 12.7, -11.3, 15.3, u + 51.0, u + 53.4, top=True, bottom=True)), RUBBER, 'rubber', 0.9)
    rx0, rx1, ry0, ry1 = px0 - 0.15, px1 + 0.15, py0 - 0.15, py1 + 0.15   # set back 0.15 (greybox rims stood 0.15 into the mast path)
    add('pocket_rim', 'trunk', vox([TX0 - 0.15, rx0, rx1, TX1 + 0.15], [TY0 - 0.15, ry0, ry1, TY1 + 0.15], [u + 76.4, u + 77.6],
                                  ring(TX0 - 0.15, TX1 + 0.15, TY0 - 0.15, TY1 + 0.15, rx0, rx1, ry0, ry1), L3(0.3, 0.3, 0.0),
                                  box_edge_pred(TX0 - 0.15, TX1 + 0.15, TY0 - 0.15, TY1 + 0.15, u + 76.4, u + 77.6)), BARE, 'steel', 1.0)
    add('status_plate', 'trunk', cbox(-6.0, 6.0, 13.6, 15.2, u + 58.4, u + 70.4, L3(0.4, 0.4, 0.0)), IDC, 'amber', 1.4)
    add('status_window', 'trunk', cbox(-4.0, 4.0, 15.1, 15.6, u + 61.4, u + 63.8, L3(0.15, 0.0, 0.0)), GLASS, 'glass', 1.4)
    add('tool_rail', 'trunk', cbox(-14.0, -11.6, -6.0, 10.0, u + 12.4, u + 62.4, L3(0.4, 0.4, 0.0)), BARE, 'steel', 0.8)
    for k, yy in enumerate((-3.0, 2.0, 7.0)):
        z0, z1 = u + 23.4 + 3 * k, u + 51.4 + 3 * k
        hp = [(1.5, z0), (1.8, z0 + 0.3), (1.8, z1 - 0.7), (2.05, z1 - 0.45), (2.05, z1), (1.3, z1)]
        add('holster_%d' % k, 'trunk', lath((-15.4, yy, 0), (0, 0, 1), hp, ['d:d0', 's:s', 's:s', 's:s', 'd:d1'], L3(16, 10, 6),
                                             cap0='d:d0', cap1='d:d1'), RUBBER, 'rubber', 0.7, smooth=True)
        if k != 1:
            tp_ = [(0.75, z1 - 1.0), (0.75, z1 + 3.6), (0.55, z1 + 4.3)]
            add('tool_grip_%d' % k, 'trunk', lath((-15.4, yy, 0), (0, 0, 1), tp_, ['s:s', 's:s'], L3(12, 8, 6), cap1='d:d1'), IDC, 'amber', 0.8, smooth=True,
                lods=(0, 1))
    for xx in (-6.5, 6.5):
        add('handle_post_%+d' % int(xx), 'trunk', cbox(xx - 0.9, xx + 0.9, 14.0, 17.0, u + 40.2, u + 42.2, L3(0.2, 0.0, 0.0)), BARE, 'steel', 0.8)
    add('handle_bar', 'trunk', cyl_l((-8.4, 17.6, u + 41.2), (8.4, 17.6, u + 41.2), 1.05, L3(16, 10, 8), L3(0.3, 0.0, 0.0)), RUBBER, 'rubber', 0.8, smooth=True)
    add('front_strip', 'trunk', cbox(11.4, 12.8, -8.0, 12.0, u + 55.0, u + 59.4, L3(0.3, 0.3, 0.0)), IDC, 'amber', 1.0)
    add('front_lamp', 'trunk', cbox(12.6, 13.2, -6.0, 10.0, u + 56.2, u + 58.2, L3(0.15, 0.0, 0.0)), GLASS, 'lamp', 1.0)
    bp_ = [(1.25, u + 77.2), (1.25, u + 77.9), (1.0, u + 78.1), (0.9, u + 78.8), (0.5, u + 79.0)]
    add('beacon', 'trunk', lath((10.7, 12.6, 0), (0, 0, 1), bp_, ['s:s', 'd:d1', 's:s', 'd:d1'], L3(16, 10, 8), cap0='d:d0', cap1='d:d1'), IDC, 'amber', 0.8,
        smooth=True)
    bsp = [(4.2, 0.0), (5.0, 0.6), (5.0, 3.1), (4.6, 3.5)]
    add('arm_boss', 'trunk', lath((A_SH[0], -9.4, A_SH[1]), (0, -1, 0), bsp, ['d:d0', 's:s', 'd:d1'], L3(24, 16, 10), cap0='d:d0', cap1='d:d1'), BARE, 'steel', 0.9,
        smooth=True, islw={'d:d0': 0.1})
    # ---------------- drawers (bone drawer_k): front plate, pull, open parts tray
    for i, (z0, z1) in enumerate(((6.4, 20.0), (21.4, 35.0), (36.4, 50.0)), 1):
        bn = 'drawer_%d' % i; z0, z1 = u + z0, u + z1; zc = (z0 + z1) / 2
        add('drawer_front_%d' % i, bn, cbox(11.8, 13.4, -8.0, 12.0, z0, z1, L3(0.5, 0.5, 0.0)), COATED, 'coat_light', 1.2)
        add('drawer_pull_%d' % i, bn, cbox(13.2, 14.9, -2.0, 6.0, zc - 0.9, zc + 0.9, L3(0.3, 0.3, 0.0)), IDC, 'amber', 1.0)
        tz0, tz1 = z0 + 0.8, z1 - 2.6
        if lod < 2:
            tray = vox([-1.3, -0.9, 11.55, 11.95], [-7.2, -6.8, 10.8, 11.2], [tz0, tz0 + 0.4, tz1],
                       lambda x, y, z, tz0=tz0: z < tz0 + 0.4 or not (-0.9 < x < 11.55 and -6.8 < y < 10.8), 0.0, None)
            add('drawer_tray_%d' % i, bn, tray, BARE, 'steel', 0.5)
    # trunk corner guards (rubber, vertical) and deck lifting points: corridor knocks land on rubber; slings have defined points
    for k, (gx, gy) in enumerate(((TX1, TY0), (TX1, TY1), (TX0, TY0), (TX0, TY1))):
        add('corner_guard_%d' % k, 'trunk', cyl_l((gx, gy, u + 5.0), (gx, gy, u + 48.0), 1.4, L3(16, 10, 6), L3(0.3, 0.0, 0.0)), RUBBER, 'rubber', 0.7,
            smooth=True, lods=(0, 1))
    for k, (lx, ly) in enumerate(((17.5, 17.5), (17.5, -17.5), (-17.5, 17.5), (-17.5, -17.5))):
        lp = [(1.9, u - 0.3), (1.9, u + 0.5), (1.5, u + 0.9), (1.0, u + 0.9), (0.7, u + 1.4)]
        add('lift_point_%d' % k, 'chassis', lath((lx, ly, 0), (0, 0, 1), lp, ['s:s', 'd:d1', 'd:d1', 's:s'], 16, cap1='d:d1'), BARE, 'steel', 0.6, smooth=True,
            lods=(0,))
    # ---------------- telescoping mast (mast_1, mast_2) and pan / tilt sensor head
    mx, my = A_MAST
    add('mast_stage1', 'mast_1', cyl_l((mx, my, u + 40.0), (mx, my, u + 96.6), 4.4, L3(24, 16, 10), L3(0.3, 0.3, 0.0), cap1=False), BARE, 'steel_polished', 0.8,
        smooth=True, islw={'d:d0': 0.1})
    add('mast_band', 'mast_1', cyl_l((mx, my, u + 93.5), (mx, my, u + 97.0), 4.6, L3(24, 16, 10), L3(0.3, 0.3, 0.0)), IDC, 'amber', 0.9, smooth=True)
    add('mast_wiper', 'mast_1', cyl_l((mx, my, u + 96.8), (mx, my, u + 97.6), 3.6, L3(20, 12, 8), L3(0.2, 0.0, 0.0)), RUBBER, 'rubber', 0.6, smooth=True,
        lods=(0, 1))
    add('mast_stage2', 'mast_2', cyl_l((mx, my, u + 83.0), (mx, my, u + 101.9), 3.3, L3(20, 14, 10), L3(0.25, 0.0, 0.0), cap0=False, cap1=False), BARE,
        'steel_polished', 0.6, smooth=True)
    # pan collar and yoke base sit lower and narrower than the greybox so the head can tilt 45 deg nose-down without touching them
    add('pan_collar', 'sensor_pan', cyl_l((mx, my, u + 101.5), (mx, my, u + 103.2), 4.0, L3(24, 16, 10), L3(0.3, 0.3, 0.0)), BARE, 'steel', 0.8, smooth=True)
    t = A_TILT_Z
    add('yoke_base', 'sensor_pan', cbox(mx - 2.6, mx + 2.6, my - 8.1, my + 8.1, u + 102.8, u + 103.9, L3(0.3, 0.3, 0.0)), COATED, 'coat_dark', 0.8)
    for s in (1, -1):
        add('yoke_plate_%+d' % s, 'sensor_pan', cbox(mx - 2.4, mx + 2.4, *sorted((my + s * 7.5, my + s * 8.3)), u + 103.5, t + 1.8, L3(0.3, 0.3, 0.0)),
            COATED, 'coat_dark', 0.9)
        add('tilt_cap_%+d' % s, 'sensor_pan', cyl_l((mx, my + s * 8.2, t), (mx, my + s * 8.75, t), 1.4, L3(16, 10, 8), L3(0.15, 0.0, 0.0)), BARE, 'steel', 0.8,
            smooth=True, lods=(0, 1))
    add('tilt_axle', 'sensor_tilt', cyl_l((mx, my + 7.9, t), (mx, my - 7.9, t), 0.9, L3(12, 8, 6)), BARE, 'steel', 0.4, smooth=True, lods=(0, 1))
    add('sensor_body', 'sensor_tilt', cbox(mx - 2.5, mx + 14.0, my - 7.2, my + 7.2, t - 2.8, t + 5.6, L3(1.0, 1.0, 0.0)), COATED, 'coat_light', 1.5)
    for k, zf in enumerate((t - 1.5, t + 0.6, t + 2.7)):                  # rear cooling ribs of the sensor electronics
        add('sensor_rib_%d' % k, 'sensor_tilt', cbox(mx - 3.1, mx - 2.3, my - 5.5, my + 5.5, zf - 0.25, zf + 0.25, 0.1), COATED, 'coat_dark', 0.8, lods=(0,))
    for s in (1, -1):
        add('sensor_stripe_%+d' % s, 'sensor_tilt', cbox(mx + 0.5, mx + 10.5, *sorted((my + s * 7.0, my + s * 7.35)), t + 2.6, t + 4.4, L3(0.1, 0.1, 0.0)),
            IDC, 'amber', 1.0)
    fx = mx + 14.0
    bz = [(2.6, 0.0), (3.6, 0.0), (3.6, 0.9), (3.2, 1.2), (2.85, 1.2)]
    add('thermal_bezel', 'sensor_tilt', lath((fx - 0.4, my + 3.6, t + 0.6), (1, 0, 0), bz, ['d:d0', 's:s', 'd:d1', 'd:d1'], L3(24, 16, 10),
                                              lod_idx=None if lod < 2 else [0, 1, 2, 4], cap0=None), BARE, 'steel', 1.2, smooth=True)
    add('thermal_lens', 'sensor_tilt', cyl_l((fx + 0.2, my + 3.6, t + 0.6), (fx + 0.65, my + 3.6, t + 0.6), 2.9, L3(24, 16, 10), L3(0.1, 0.0, 0.0)), GLASS,
        'glass', 1.4, smooth=True)
    add('range_lens', 'sensor_tilt', cyl_l((fx - 0.2, my + 3.6, t + 4.0), (fx + 0.7, my + 3.6, t + 4.0), 1.2, L3(16, 12, 8), L3(0.1, 0.0, 0.0)), GLASS, 'glass',
        1.4, smooth=True)
    add('lamp_slit', 'sensor_tilt', cbox(fx - 0.3, fx + 0.5, my - 5.4, my - 3.6, t - 2.0, t + 4.6, L3(0.15, 0.0, 0.0)), GLASS, 'lamp', 1.4)
    add('puck_base', 'sensor_tilt', cyl_l((mx - 2.0, my, t + 5.4), (mx - 2.0, my, t + 6.6), 2.4, L3(24, 16, 10), L3(0.2, 0.0, 0.0), cap0=False), BARE, 'steel', 1.0,
        smooth=True)
    add('puck_window', 'sensor_tilt', cyl_l((mx - 2.0, my, t + 6.5), (mx - 2.0, my, t + 7.1), 2.2, L3(24, 16, 10), 0.0, cap0=False, cap1=False), GLASS, 'glass',
        1.0, smooth=True)
    add('puck_cap', 'sensor_tilt', cyl_l((mx - 2.0, my, t + 7.0), (mx - 2.0, my, t + 7.6), 2.3, L3(24, 16, 10), L3(0.2, 0.0, 0.0)), BARE, 'steel',
        1.0, smooth=True)
    # ---------------- service arm (arm_upper / arm_fore / arm_tool) in the right side bay
    sx, sz = A_SH; ez = sz - A_L1; wz = ez + A_L2
    add('shoulder_hub', 'arm_upper', cyl_l((sx, -12.6, sz), (sx, -17.8, sz), 4.8, L3(24, 16, 10), L3(0.4, 0.4, 0.0)), BARE, 'steel', 0.9, smooth=True)
    add('upper_link', 'arm_upper', cbox(sx - 3.0, sx + 3.0, -17.6, -13.6, sz - A_L1 + 2.0, sz - 2.0, L3(0.5, 0.5, 0.0)), COATED, 'coat_light', 1.0)
    add('elbow_hub', 'arm_fore', cyl_l((sx, -13.0, ez), (sx, -23.0, ez), 3.8, L3(24, 16, 10), L3(0.35, 0.35, 0.0)), BARE, 'steel', 0.8, smooth=True)
    # clevis wrist: the forelink ends in a cross bar 4.1 cm below the wrist axis and two cheeks with rounded ends outside the tool head's
    # y span; the tool head (corner radius 3.9 about the axis) turns between the cheeks and over the bar at any wrist angle; a pin crosses all
    add('fore_link', 'arm_fore', cbox(sx - 2.4, sx + 2.4, -22.6, -18.6, ez + 2.0, wz - 4.6, L3(0.5, 0.5, 0.0)), COATED, 'coat_light', 1.0)
    add('fore_band', 'arm_fore', cbox(sx - 2.8, sx + 2.8, -22.9, -18.3, ez + 16.0, ez + 19.0, L3(0.3, 0.3, 0.0)), IDC, 'amber', 0.9)
    add('wrist_bar', 'arm_fore', cbox(sx - 2.2, sx + 2.2, -24.6, -18.0, wz - 5.0, wz - 4.1, L3(0.25, 0.25, 0.0)), COATED, 'coat_dark', 0.8)
    for k, (y0, y1) in enumerate(((-18.45, -18.05), (-24.45, -24.05))):
        add('wrist_cheek_%d' % k, 'arm_fore', cbox(sx - 2.0, sx + 2.0, y0, y1, wz - 4.8, wz + 0.3, L3(0.1, 0.1, 0.0)), COATED, 'coat_dark', 0.8)
        add('wrist_disc_%d' % k, 'arm_fore', cyl_l((sx, y1 + 0.05, wz), (sx, y0 - 0.05, wz), 2.1, L3(20, 12, 8), L3(0.1, 0.0, 0.0)), COATED, 'coat_dark', 0.8,
            smooth=True)
    add('wrist_hub', 'arm_tool', cyl_l((sx, -18.7, wz), (sx, -23.8, wz), 3.0, L3(20, 12, 8), L3(0.3, 0.0, 0.0)), BARE, 'steel', 0.8, smooth=True)
    add('wrist_pin', 'arm_tool', cyl_l((sx, -18.1, wz), (sx, -24.7, wz), 0.8, L3(12, 8, 6)), BARE, 'steel_polished', 0.4, smooth=True, lods=(0, 1))
    add('tool_head', 'arm_tool', cbox(sx - 3.4, sx + 3.4, -23.85, -18.65, wz + 1.9, wz + 9.6, L3(0.6, 0.6, 0.0)), COATED, 'coat_dark', 1.0)
    tb = [(1.0, wz + 9.0), (1.0, wz + 13.2), (0.55, wz + 14.0)]
    add('tool_bit', 'arm_tool', lath((sx, -21.2, 0), (0, 0, 1), tb, ['s:s', 's:s'], L3(12, 8, 6), cap0='d:d0', cap1='d:d1'), BARE, 'steel_polished', 0.6, smooth=True)
    for k, x0 in enumerate((sx - 3.2, sx + 1.8)):
        add('jaw_pad_%d' % k, 'arm_tool', cbox(x0, x0 + 1.4, -23.6, -18.8, wz + 9.2, wz + 13.2, L3(0.2, 0.0, 0.0)), RUBBER, 'rubber', 0.8)
    add('tool_lamp', 'arm_tool', cbox(sx + 3.3, sx + 3.7, -22.8, -19.6, wz + 3.0, wz + 5.0, L3(0.1, 0.0, 0.0)), GLASS, 'lamp', 0.8)
    return P


# ---------------------------------------------------------------- islands, packing, Blender meshes
def islands_of(parts):
    isl = {}
    for p in parts:
        for f in p.geo.F:
            key = p.name + '|' + f['isl']
            e = isl.setdefault(key, {'part': p.name, 'sub': f['isl'], 'smin': 1e9, 'smax': -1e9, 'tmin': 1e9, 'tmax': -1e9, 'zone': p.zone, 'paint': p.paint,
                                     'weight': p.weight * p.islw.get(f['isl'], p.islw.get(f['isl'][:2], 1.0)), 'bone': p.bone})
            for s, t_ in f['st']:
                e['smin'] = min(e['smin'], s); e['smax'] = max(e['smax'], s); e['tmin'] = min(e['tmin'], t_); e['tmax'] = max(e['tmax'], t_)
    for e in isl.values():
        e['w'] = max(e['smax'] - e['smin'], 0.05); e['h'] = max(e['tmax'] - e['tmin'], 0.05)
    return isl


def make_mesh(name, rig, parts, ISL, rects, k):
    bm = bmesh.new(); dl = bm.verts.layers.deform.verify(); uvl = bm.loops.layers.uv.new('UVMap')
    zl = bm.faces.layers.int.new('zone'); pl = bm.faces.layers.int.new('paint'); prl = bm.faces.layers.int.new('part'); il = bm.faces.layers.int.new('island')
    keys = sorted(ISL); kidx = {kk: i for i, kk in enumerate(keys)}; smooth_faces = []
    for pi, p in enumerate(parts):
        bi = rig.names.index(p.bone); vs = []
        for co in p.geo.V:
            v = bm.verts.new(co); v[dl][bi] = 1.0; vs.append(v)
        for f in p.geo.F:
            key = p.name + '|' + f['isl']
            if key not in ISL:
                raise SystemExit('island %s of %s missing in LOD0' % (key, name))
            e = ISL[key]
            try:
                nf = bm.faces.new([vs[i] for i in f['v']])
            except ValueError:
                raise SystemExit('duplicate face in %s %s' % (name, key))
            nf[zl] = p.zone; nf[pl] = PAINTS.index(p.paint); nf[prl] = pi; nf[il] = kidx[key]
            nf.material_index = 0 if p.zone in SHELL_ZONES else 1; nf.smooth = p.smooth
            for loop, (s, t_) in zip(nf.loops, f['st']):
                loop[uvl].uv = G.to_uv(rects[key], e['w'], e['h'], k, s - e['smin'], t_ - e['tmin'])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians((35.0, 40.0, 48.0)[int(name[-1])]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob)
    for b in rig.names:
        ob.vertex_groups.new(name=b)
    ob.parent = rig.ob
    mod = ob.modifiers.new('Armature', 'ARMATURE'); mod.object = rig.ob
    for mname in ('M_RobotA_Shell', 'M_RobotA_Dark'):
        me.materials.append(bpy.data.materials.get(mname) or bpy.data.materials.new(mname))
    return ob


rA = rig_A('Armature')
LODS = [build_p1(l) for l in range(3)]
ISL = islands_of(LODS[0])
items = [(kk, e['w'], e['h'], e['weight']) for kk, e in sorted(ISL.items())]
k_px, RECTS = G.pack(items, 2048, 6)
OBS = [make_mesh('SK_RobotA_LOD%d' % l, rA, LODS[l], ISL, RECTS, k_px) for l in range(3)]
grey = build_A(rA, 'SK_RobotA_GreyRef'); oG = grey.finish(); oG.hide_render = True; oG.hide_viewport = True

# ======================================================================== demonstration actions (F and actual displacement drive everything)
FRATE = 0.5 / FPS                                                         # contract: deploy / stow 2 s for the full range


def fold_track(keys):
    """F per frame from (frame, F) keys moving at the contract rate (linear in time; the joint mapping eases)"""
    out = []
    for f in range(keys[-1][0] + 1):
        for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
            if f0 <= f <= f1:
                out.append(v0 + (v1 - v0) * (f - f0) / float(f1 - f0) if f1 > f0 else v1); break
    return out


def scan_track(Fs, pan_fn, tilt_fn):
    """scan angles: free scan while F == 0 (eased toward its target), captured once at the start of every fold transient and scaled by
    (1 - s(F / 0.2)); a reversal keeps the captured entry, so stop / reverse never jump"""
    pan, tilt, entry, out = 0.0, 0.0, None, []
    for f, F in enumerate(Fs):
        if F > 1e-9:
            if entry is None:
                entry = (pan, tilt)
            kk = 1.0 - smooth(F / 0.2); pan, tilt = entry[0] * kk, entry[1] * kk
        else:
            entry = None
            pan += (pan_fn(f) - pan) * 0.12; tilt += (tilt_fn(f) - tilt) * 0.12
        out.append((pan, tilt))
    return out


def move_profile(d, vmax=SPEED, ta=0.6, blocked=False):
    """displacement samples (cm) per frame of a straight move: accelerate ta, cruise, decelerate ta (or stop at once when blocked)"""
    a = vmax / ta; dacc = 0.5 * a * ta * ta
    if blocked:
        T = ta + max(d - dacc, 0.0) / vmax
        s = lambda t: 0.5 * a * t * t if t < ta else dacc + vmax * (t - ta)
    else:
        T = 2 * ta + max(d - 2 * dacc, 0.0) / vmax
        def s(t):
            if t < ta:
                return 0.5 * a * t * t
            if t < T - ta:
                return dacc + vmax * (t - ta)
            return d - 0.5 * a * (T - t) ** 2
    n = int(math.ceil(T * FPS))
    return [min(s(min(i / FPS, T)), d) for i in range(1, n + 1)]          # the last sample stops at T (never runs back)


MOTION = {}


def record(name, fn, n, rows):
    MOTION[name] = rows
    return rA.action(name, n, fn)


def build_clip(name, segs, theta0=0.0, pan_fn=None, tilt_fn=None):
    """segs: ('F', keys) fold segment | ('move', d, blocked) | ('hold', n). Wheel angle = theta0 + accumulated displacement / R."""
    Fs, S, kind = [], [], []
    s_acc = 0.0
    for sg in segs:
        if sg[0] == 'F':
            tr = fold_track(sg[1]); Fs += tr; S += [s_acc] * len(tr); kind += ['fold' if 0 < max(tr) else 'ready'] * len(tr)
        elif sg[0] == 'move':
            prof = move_profile(sg[1], blocked=sg[2]); Fs += [0.0] * len(prof); S += [s_acc + v for v in prof]; kind += ['move'] * len(prof); s_acc += prof[-1]
        else:
            Fs += [sg[2] if len(sg) > 2 else 0.0] * sg[1]; S += [s_acc] * sg[1]; kind += [sg[3] if len(sg) > 3 else 'hold'] * sg[1]
    scan = scan_track(Fs, pan_fn or (lambda f: 0.0), tilt_fn or (lambda f: 0.0))
    rows = []
    for f in range(len(Fs)):
        v = (S[f] - S[f - 1]) * FPS if f else 0.0
        th = theta0 + math.degrees(S[f] / WR)
        rows.append({'F': Fs[f], 'sCm': S[f], 'vCmS': v, 'wheelDeg': th, 'pan': scan[f][0], 'tilt': scan[f][1], 'phase': kind[f]})

    def fn(f):
        r = rows[f]; vals = fold_vals(r['F'], {'sensor_pan': 0.0, 'sensor_tilt': 0.0})
        vals['sensor_pan'], vals['sensor_tilt'] = r['pan'], r['tilt']
        for nm, _, _ in A_WHEELS:
            vals['wheel_' + nm] = r['wheelDeg']
        return vals
    return record(name, fn, len(rows), rows)


seq_segments = [('hold', 30, 1.0, 'parked'), ('F', [(0, 1.0), (60, 0.0)]), ('hold', 30, 0.0, 'ready'), ('move', 150.0, False), ('hold', 90, 0.0, 'wait'),
                ('move', 60.0, True), ('hold', 30, 0.0, 'blocked'), ('move', 40.0, False), ('hold', 30, 0.0, 'ready'), ('F', [(0, 0.0), (60, 1.0)]),
                ('hold', 30, 1.0, 'parked')]


def seq_pan(f):
    # free scan targets by frame of A_P1_sequence: look ahead while moving, sweep the corridor while waiting / blocked
    return 30.0 * math.sin(2 * math.pi * (f - 236) / 86.0) if 236 <= f < 322 else 18.0 * math.sin(2 * math.pi * (f - 372) / 28.0) if 372 <= f < 400 else 0.0


build_clip('A_P1_sequence', seq_segments, theta0=37.0, pan_fn=seq_pan, tilt_fn=lambda f: 4.0 if 120 <= f < 520 else 0.0)
build_clip('A_fold_cycle', [('F', [(0, 1.0), (60, 0.0)]), ('hold', 60, 0.0, 'ready'), ('F', [(0, 0.0), (60, 1.0)]), ('hold', 21, 1.0, 'parked')], theta0=123.0,
           pan_fn=lambda f: 15.0 * math.sin(2 * math.pi * (f - 60) / 60.0) if 60 <= f <= 120 else 0.0)
INTERRUPT_KEYS = [(0, 1.0), (33, 0.45), (48, 0.45), (81, 1.0), (96, 1.0), (156, 0.0), (176, 0.0), (200, 0.4), (215, 0.4), (239, 0.0), (250, 0.0)]
build_clip('A_fold_interrupt', [('F', INTERRUPT_KEYS)], theta0=123.0, pan_fn=lambda f: 10.0 * math.sin(2 * math.pi * (f - 156) / 50.0) if 156 <= f <= 250 else 0.0)
MOTION['A_move'] = [{'F': 0.0, 'sCm': SPEED * f / FPS, 'vCmS': SPEED, 'wheelDeg': 360.0 * f / NLOOP, 'phase': 'move'} for f in range(NLOOP + 1)]
rA.action('A_move', NLOOP + 1, lambda f: dict(a_wheels(0.0, 360.0 * f / NLOOP), sensor_tilt=6.0, sensor_pan=8.0 * math.sin(2 * math.pi * f / NLOOP)))
MOTION['A_wait'] = [{'F': 0.0, 'sCm': 0.0, 'vCmS': 0.0, 'wheelDeg': 0.0, 'phase': 'wait'} for f in range(181)]
rA.action('A_wait', 181, a_wait)
MOTION['A_work'] = [{'F': 0.0, 'sCm': 0.0, 'vCmS': 0.0, 'wheelDeg': 0.0, 'phase': 'work-candidate'} for f in range(211)]
rA.action('A_work', 211, a_work)
MOTION['A_ready'] = [{'F': 0.0, 'sCm': 0.0, 'vCmS': 0.0, 'wheelDeg': 0.0, 'phase': 'ready'}]
rA.action('A_ready', 1, lambda f: {})
MOTION['A_folded'] = [{'F': 1.0, 'sCm': 0.0, 'vCmS': 0.0, 'wheelDeg': 0.0, 'phase': 'parked'}]
rA.action('A_folded', 1, lambda f: fold_vals(1.0))
STATES = {'parked_folded': ['A_folded'], 'deploying_stowing': ['A_fold_cycle', 'A_fold_interrupt'], 'ready_idle': ['A_ready'], 'moving': ['A_move'],
          'waiting': ['A_wait'], 'sequence': ['A_P1_sequence'], 'working_candidate': ['A_work']}
rA.ob.animation_data.action = None
for pb in rA.ob.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)

# ======================================================================== metadata + geometry for the CPU tools
lod_stats = []
geo = {}
for l, ob in enumerate(OBS):
    me = ob.data; tris = sum(len(p.vertices) - 2 for p in me.polygons)
    lod_stats.append({'object': ob.name, 'vertices': len(me.vertices), 'faces': len(me.polygons), 'triangles': tris, 'parts': len(LODS[l]), 'budget': LOD_TRIS[l]})
    vg = {g.index: g.name for g in ob.vertex_groups}
    geo['lod%d_V' % l] = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    geo['lod%d_bone' % l] = np.array([rA.names.index(vg[v.groups[0].group]) for v in me.vertices], dtype=np.int32)
    geo['lod%d_facelen' % l] = np.array([len(p.vertices) for p in me.polygons], dtype=np.int32)
    geo['lod%d_faceidx' % l] = np.array([v for p in me.polygons for v in p.vertices], dtype=np.int32)
    uv = me.uv_layers['UVMap'].data
    geo['lod%d_uv' % l] = np.array([uv[li].uv[:] for p in me.polygons for li in p.loop_indices], dtype=np.float64)
    for a in ('zone', 'paint', 'part', 'island'):
        geo['lod%d_%s' % (l, a)] = np.array([x.value for x in me.attributes[a].data], dtype=np.int32)
    geo['lod%d_smooth' % l] = np.array([p.use_smooth for p in me.polygons], dtype=np.int8)
mg = oG.data; vg = {g.index: g.name for g in oG.vertex_groups}
geo['grey_V'] = np.array([v.co[:] for v in mg.vertices], dtype=np.float64)
geo['grey_bone'] = np.array([rA.names.index(vg[v.groups[0].group]) for v in mg.vertices], dtype=np.int32)
geo['grey_facelen'] = np.array([len(p.vertices) for p in mg.polygons], dtype=np.int32)
geo['grey_faceidx'] = np.array([v for p in mg.polygons for v in p.vertices], dtype=np.int32)
np.savez_compressed(NPZ, **geo)
keys = sorted(ISL)
meta = {'lods': lod_stats, 'textureSize': 2048, 'texelPerCm': round(k_px, 4), 'paddingPx': 6, 'paints': PAINTS,
        'zones': {'0': 'coated', '1': 'bare metal', '2': 'rubber', '3': 'ID colour', '4': 'sensor glass'},
        'materials': {'M_RobotA_Shell': [0, 1, 3], 'M_RobotA_Dark': [2, 4]},
        'islands': [dict(key=kk, **{x: ISL[kk][x] for x in ('part', 'sub', 'zone', 'paint', 'weight', 'bone', 'w', 'h', 'smin', 'tmin')}, rect=list(RECTS[kk])) for kk in keys],
        'parts': [[{'name': p.name, 'bone': p.bone, 'zone': p.zone, 'paint': p.paint, 'faces': len(p.geo.F)} for p in parts] for parts in LODS],
        'states': STATES, 'rig': rA.table(), 'motion': MOTION,
        'A': {'wheelRadiusCm': round(WR, 4), 'wheelWidthCm': 2 * A_WW, 'wheelRevolutionS': CYCLE, 'steerAxesCm': [[sx * A_MOD, -sy * A_MOD] for _, sx, sy in A_WHEELS],
              'contactRadiusCm': round(A_RC, 3), 'deckTopCm': A_UZ, 'sensorAxisReadyCm': round(A_TILT_Z, 3), 'armLinksCm': [A_L1, A_L2, A_L3],
              'shoulderXZ': list(A_SH), 'mastTravelCm': list(A_SLIDE), 'panelDemoXZ': list(A_PANEL), 'workJointsDeg': [round(v, 3) for v in A_WORK],
              'workSensorTiltDeg': round(A_TILT_WORK, 3)},
        'fold': {'scalar': 'F in [0, 1]: 0 ready_idle, 1 parked_folded; rate 0.5 / s (deploy / stow 2 s); stop = hold F, reverse = reverse dF/dt from the current F',
                 'mapping': {'mast_1': '%.1f cm x s((F - 0.15) / 0.70)' % A_FOLD_MAST, 'sensor_pan / sensor_tilt': 'entry angles x (1 - s(F / 0.2)), entry captured once',
                             'steer_*': 'authoring fl +45, fr -45, bl -45, br +45 x s((F - 0.8) / 0.2)', 'unchanged': 'root, chassis, trunk, drawers, mast_2, arm, wheel roll'},
                 'parkedStanceDeg': A_PARK, 'mastFoldCm': A_FOLD_MAST, 'interruptKeys': INTERRUPT_KEYS, 'smooth': 's(x) = clamp(x)^2 (3 - 2 clamp(x))'},
        'fps': FPS, 'speedRefCmS': SPEED}
txt = bpy.data.texts.new('r006p1_meta.json'); txt.write(json.dumps({k_: v for k_, v in meta.items() if k_ != 'motion'}, ensure_ascii=False, default=str))
json.dump(meta, open(META_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
SC.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('R006P1_MODEL_OK', json.dumps(lod_stats), 'islands', len(ISL), 'texel/cm', round(k_px, 3), 'grey', len(mg.vertices), flush=True)

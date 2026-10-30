# ART-GP-006-ROBOT P0 (Claude): three duty-driven structures for the first ship maintenance robot (MAIN232 supplement, user correction
# 2026-10-29: not humanoid), built as editable rigid greyboxes with their own mechanism rigs and demonstration actions.
#   A  wheeled inspection column (recommended): four independently steered and driven wheels (omnidirectional, turns in place without
#      scrubbing, 4WD over the 3-4 cm deck plates), three spare-part drawers, telescoping sensor mast, one three-joint arm in a side bay
#   B  tracked flipper carrier: two main tracks + front flippers for sills and steps, two parts cases, folding boom with sensor / tool head
#   C  hexapod frame: six three-joint legs, under-body parts pannier, front sensor turret and a short arm
# Each part is rigid on one bone (weight 1.0; no rubber stretching). A bone's head lies on its joint axis (pivot); joints are pure rotations
# about a fixed rest-space axis or pure slides, so a pose bone's basis is R^-1 T R (T = the joint motion in rest armature space) and every
# frame is exact. Faces carry 'zone' (0 coated, 1 bare metal, 2 rubber, 3 ID colour, 4 sensor glass) plus a colour attribute; two
# material slots (M_Robot_Shell: coated / bare / ID, M_Robot_Dark: rubber / glass).
# Units: native cm (scene scale 0.01). Blender +X forward, +Y = robot left, +Z up (UE = (x, -y, z)); origin = centre of the support area
# on the floor. Speeds: 47.89 cm/s is only the reference of the current engineer; A's wheel radius is chosen so one revolution takes
# exactly 1.6 s at that speed (seamless 49-frame move loop at 30 fps).
# Usage: blender -b --python r006_model.py -- <out .blend> <parts json>
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, PARTS_JSON = argv[0], argv[1]
bpy.context.preferences.filepaths.save_version = 0                       # no .blend1 next to the source
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
SC = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
SC.render.fps = 30; SC.render.fps_base = 1.0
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
    """Axis-aligned box (Blender cm)."""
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


def sphere(c, r, seg=12, rings=6):
    pb = bmesh.new()
    bmesh.ops.create_uvsphere(pb, u_segments=seg, v_segments=rings, radius=r, matrix=Matrix.Translation(c))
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


class Builder:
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
        col = me.color_attributes.new('zone_rgb', 'FLOAT_COLOR', 'CORNER')
        zones = [p.value for p in me.attributes['zone'].data]
        for poly in me.polygons:
            rgb = ZONE_RGB[zones[poly.index]]
            for li in poly.loop_indices:
                col.data[li].color = (*rgb, 1.0)
            poly.use_smooth = False
        for mname in ('M_Robot_Shell', 'M_Robot_Dark'):
            me.materials.append(bpy.data.materials.get(mname) or bpy.data.materials.new(mname))
        return ob


def ik2(sx, sz, wx, wz, l1, l2, up=True):
    """Planar two-link IK: elevation angles (deg, from forward toward up) of link 1 and link 2 reaching (wx, wz) from (sx, sz)."""
    dx, dz = wx - sx, wz - sz; d = min(math.hypot(dx, dz), l1 + l2 - 1e-6)
    a = math.atan2(dz, dx); c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); b = math.acos(max(-1.0, min(1.0, c)))
    t1 = a + b if up else a - b
    ex, ez = sx + l1 * math.cos(t1), sz + l1 * math.sin(t1)
    return math.degrees(t1), math.degrees(math.atan2(wz - ez, wx - ex))


# ======================================================================================== A  wheeled inspection column (recommended)
A_MOD = 13.0                                                              # steering axes at (+-13, +-13): adjacent wheel sweeps clear by ~1 cm
A_WW = 2.6                                                                # half tyre width
A_UZ = 34.6                                                               # deck top: the upper body stands on it
A_SH = (2.0, A_UZ + 70.4)                                                 # arm shoulder pivot (x, z); arm plane y -15.6 .. -24 (right bay)
A_L1, A_L2, A_L3 = 34.0, 30.0, 14.0                                       # shoulder-elbow, elbow-wrist, wrist-tool tip
A_MAST = (-4.0, 2.0)                                                      # mast axis (x, y)
A_SLIDE = (16.0, 10.6)                                                    # telescope travel of stage 1 / 2 (stage 2 stays above the sleeve)
A_TILT_Z = A_UZ + 111.4                                                   # sensor tilt axis height (stowed), on a yoke above the pan collar
A_WHEELS = [('fl', 1, 1), ('fr', 1, -1), ('bl', -1, 1), ('br', -1, -1)]  # name, sign x, sign y (Blender +Y = left)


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
              ('mast_1', V(mx, my, u + 64.8), V(mx, my, u + 96.6), 'trunk'),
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
    B = Builder(name, rig); u = A_UZ
    # chassis: battery column between the four steering modules, drum deck with rubber edge and ID band, four crash noses that guard
    # the modules front / back / left / right (kept 0.3 cm outside every wheel's steering sweep)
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
    # four steering modules: steering motor + fork (bone steer_*), wheel with hub, rim and a spoke marker (bone wheel_*)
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
    # trunk: parts drawers (front), tool rack (back), status plate (left), arm bay (right), mast sleeve (top)
    B.add('trunk_collar', 'trunk', abox(-14.4, 14.4, -12.4, 16.4, u - 0.6, u + 2.8, bevel=0.8), COATED)
    B.add('trunk_body', 'trunk', box(V(0, 2, u + 0.6), V(0, 2, u + 75.8), 26.0, 24.0, 24.0, 24.0, bevel=1.2), COATED)
    B.add('trunk_cap', 'trunk', abox(-12.8, 12.8, -10.6, 14.6, u + 75.2, u + 77.0, bevel=0.6), BARE)
    for i, (z0, z1) in enumerate(((6.4, 20.0), (21.4, 35.0), (36.4, 50.0)), 1):
        bn = 'drawer_%d' % i; z0, z1 = u + z0, u + z1; zc = (z0 + z1) / 2
        B.add('drawer_front_%d' % i, bn, abox(11.6, 13.4, -8.0, 12.0, z0, z1, bevel=0.5), COATED)
        B.add('drawer_pull_%d' % i, bn, abox(13.4, 14.9, -2.0, 6.0, zc - 0.9, zc + 0.9, bevel=0.3), IDC)
        B.add('drawer_tray_%d' % i, bn, abox(-9.4, 11.8, -7.2, 11.2, z0 + 0.8, z1 - 2.6, bevel=0.4), BARE)
    B.add('tool_rail', 'trunk', abox(-14.0, -11.6, -6.0, 10.0, u + 12.4, u + 62.4, bevel=0.4), BARE)
    for k, y in enumerate((-3.0, 2.0, 7.0)):
        B.add('tool_holster_%d' % k, 'trunk', cyl(V(-15.4, y, u + 23.4 + 3 * k), V(-15.4, y, u + 51.4 + 3 * k), 1.8, seg=10), RUBBER)
    B.add('status_plate', 'trunk', abox(-6.0, 6.0, 13.6, 15.2, u + 58.4, u + 70.4, bevel=0.4), IDC)
    B.add('status_window', 'trunk', abox(-4.0, 4.0, 15.1, 15.6, u + 61.4, u + 63.8, bevel=0.15), GLASS)
    B.add('waist_band', 'trunk', abox(-12.7, 12.7, -11.3, 15.3, u + 51.0, u + 53.4, bevel=0.5), RUBBER)
    B.add('front_strip', 'trunk', abox(11.4, 12.8, -8.0, 12.0, u + 55.0, u + 59.4, bevel=0.3), IDC)
    B.add('front_lamp', 'trunk', abox(12.6, 13.2, -6.0, 10.0, u + 56.2, u + 58.2, bevel=0.15), GLASS)
    for x in (-6.5, 6.5):
        B.add('handle_post_%+d' % int(x), 'trunk', abox(x - 0.9, x + 0.9, 14.0, 17.6, u + 40.2, u + 42.2, bevel=0.2), BARE)
    B.add('handle_bar', 'trunk', abox(-8.4, 8.4, 17.0, 18.6, u + 39.9, u + 42.5, bevel=0.4), RUBBER)
    B.add('status_beacon', 'trunk', cyl(V(8.0, 10.0, u + 76.8), V(8.0, 10.0, u + 79.0), 1.7, 1.3, seg=12), IDC)
    B.add('arm_boss', 'trunk', cyl(V(A_SH[0], -9.4, A_SH[1]), V(A_SH[0], -12.9, A_SH[1]), 5.0, seg=14), BARE)
    mx, my = A_MAST
    B.add('mast_sleeve', 'trunk', cyl(V(mx, my, u + 75.5), V(mx, my, u + 82.6), 5.8, seg=16), BARE)
    # telescoping mast and sensor pod (no face: one thermal lens, one ranging lens, a vertical lamp slit, a top ranging puck)
    B.add('mast_stage1', 'mast_1', cyl(V(mx, my, u + 64.8), V(mx, my, u + 96.6), 4.4, seg=14), BARE)
    B.add('mast_band', 'mast_1', cyl(V(mx, my, u + 93.5), V(mx, my, u + 97.0), 4.9, seg=14), IDC)
    B.add('mast_stage2', 'mast_2', cyl(V(mx, my, u + 83.0), V(mx, my, u + 101.9), 3.3, seg=12), BARE)
    B.add('pan_collar', 'sensor_pan', cyl(V(mx, my, u + 101.5), V(mx, my, u + 104.6), 4.4, seg=14), BARE)
    t = A_TILT_Z
    for s in (1, -1):
        B.add('yoke_plate_%+d' % s, 'sensor_pan', abox(mx - 2.4, mx + 2.4, *sorted((my + s * 8.1, my + s * 9.1)), u + 104.2, t + 1.8, bevel=0.3), BARE)
    B.add('yoke_base', 'sensor_pan', abox(mx - 2.4, mx + 2.4, my - 9.1, my + 9.1, u + 103.4, u + 104.8, bevel=0.3), BARE)
    B.add('sensor_body', 'sensor_tilt', abox(mx - 6.6, mx + 10.6, my - 7.8, my + 7.8, t - 3.4, t + 5.6, bevel=1.0), COATED)
    B.add('sensor_stripe', 'sensor_tilt', abox(mx - 4.0, mx + 6.0, my + 7.6, my + 8.2, t + 2.6, t + 4.4, bevel=0.15), IDC)
    fx = mx + 10.6
    B.add('thermal_bezel', 'sensor_tilt', cyl(V(fx - 0.4, my + 3.6, t + 0.6), V(fx + 0.8, my + 3.6, t + 0.6), 3.6, seg=16), BARE)
    B.add('thermal_lens', 'sensor_tilt', cyl(V(fx + 0.6, my + 3.6, t + 0.6), V(fx + 1.3, my + 3.6, t + 0.6), 2.8, seg=16), GLASS)
    B.add('range_lens', 'sensor_tilt', cyl(V(fx - 0.2, my + 3.6, t + 4.0), V(fx + 0.7, my + 3.6, t + 4.0), 1.2, seg=12), GLASS)
    B.add('lamp_slit', 'sensor_tilt', abox(fx - 0.3, fx + 0.5, my - 5.4, my - 3.6, t - 2.0, t + 4.6, bevel=0.15), GLASS)
    B.add('range_puck', 'sensor_tilt', cyl(V(mx - 2.0, my, t + 5.4), V(mx - 2.0, my, t + 7.6), 2.4, seg=14), BARE)
    # service arm (plane y -13.6 .. -24): upper link, offset forelink, tool head with driver bit and two rubber jaw pads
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
    """Joint angles (deg, about +Y) of arm_upper / arm_fore / arm_tool for link elevations t1 / t2 / t3 (rest: down / up / up)."""
    pu = -90.0 - t1; pf = 90.0 - pu - t2; pt = 90.0 - pu - pf - t3
    return pu, pf, pt


A_PANEL = (50.0, 124.0)                                                   # demo service point (tool tip x / z: valve height) - no contact
_w = (A_PANEL[0] - A_L3, A_PANEL[1])
_w0 = (A_SH[0], A_SH[1] - A_L1 + A_L2)                                     # folded wrist


def a_arm(k, dx=0.0):
    """Arm joints along a straight wrist path from folded (k 0) to the service point (k 1), elbow below the path, tool turning level."""
    wx, wz = _w0[0] + (_w[0] - _w0[0]) * k + dx, _w0[1] + (_w[1] - _w0[1]) * k
    t1, t2 = ik2(A_SH[0], A_SH[1], wx, wz, A_L1, A_L2, up=False)
    return arm_phi(t1, t2, 90.0 * (1.0 - k))


A_WORK = a_arm(1.0)
A_TILT_WORK = math.degrees(math.atan2((A_TILT_Z + sum(A_SLIDE)) - A_PANEL[1], A_PANEL[0] - A_MAST[0]))
A_RC = math.hypot(A_MOD, A_MOD)                                           # wheel contact radius about the origin (turn in place)


def a_wheels(steer=None, spin=0.0):
    out = {}
    for nm, _, _ in A_WHEELS:
        out['steer_' + nm] = steer[nm] if isinstance(steer, dict) else (steer or 0.0)
        out['wheel_' + nm] = spin[nm] if isinstance(spin, dict) else spin
    return out


def a_move(f):                                                            # 1.6 s seamless loop forward, in place, 47.89 cm/s
    return dict(a_wheels(0.0, 360.0 * f / NLOOP), sensor_tilt=6.0, sensor_pan=8.0 * math.sin(2 * math.pi * f / NLOOP))


def a_crab(f):                                                            # 1.6 s loop sideways to the left (yield step), body heading kept
    return dict(a_wheels(90.0, 360.0 * f / NLOOP), sensor_pan=30.0)


A_DIAMOND = {'fl': -45.0, 'fr': 45.0, 'bl': 45.0, 'br': -45.0}           # wheels tangent to the contact circle
A_TURNDIR = {'fl': -1.0, 'fr': 1.0, 'bl': -1.0, 'br': 1.0}               # roll sign for a left (CCW) turn


def a_turn(f):                                                            # 90 deg left in place: steer 0-8, yaw 8-48
    k = ramp(f, 8, NLOOP); psi = 90.0 * k; c = ramp(f, 0, 8)
    roll = math.degrees(A_RC * math.radians(psi) / WR)
    return dict(a_wheels({n: v * c for n, v in A_DIAMOND.items()}, {n: s * roll for n, s in A_TURNDIR.items()}), root=psi,
                sensor_pan=20.0 * ramp(f, 4, 20) * (1 - ramp(f, 30, NLOOP)))


def a_wait(f):                                                            # 6 s loop, parked: slow scan toward the corridor, nothing else moves
    keys = [(0, 0.0), (30, 0.0), (60, 35.0), (95, 35.0), (125, -30.0), (160, -30.0), (180, 0.0)]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            pan = v0 + (v1 - v0) * smooth((f - f0) / (f1 - f0)); break
    return {'sensor_pan': pan, 'sensor_tilt': 4.0 * math.sin(2 * math.pi * f / 180.0)}


def a_work(f):                                                            # 7 s: deploy 0-70, hold 70-150 (sensor scan, tool approach +-1.5 cm), stow 150-210
    k_out = ramp(f, 0, 60) * (1 - ramp(f, 150, 205)); k_arm = ramp(f, 10, 70) * (1 - ramp(f, 150, 208))
    k_dr = ramp(f, 30, 60) * (1 - ramp(f, 140, 170))
    hold = ramp(f, 70, 80) * (1 - ramp(f, 140, 150))
    pu, pf, pt = a_arm(k_arm, dx=hold * 1.5 * (math.cos(2 * math.pi * (f - 70) / 40.0) - 1.0))
    return {'mast_1': A_SLIDE[0] * k_out, 'mast_2': A_SLIDE[1] * k_out, 'sensor_tilt': A_TILT_WORK * k_out + 3.0 * hold * math.sin(2 * math.pi * f / 50.0),
            'sensor_pan': -6.0 * hold * math.sin(2 * math.pi * f / 80.0), 'drawer_2': 16.0 * k_dr,
            'arm_upper': pu, 'arm_fore': pf, 'arm_tool': pt}


# ======================================================================================== B  tracked flipper carrier
B_TRACK = (12.6, 21.4)                                                    # main track |y| range
B_FLIP = (22.6, 28.8)                                                     # flipper |y| range (outside the tracks)
B_P1, B_P2, B_P3 = (-16.0, 42.0), (22.0, 50.0), (-12.0, 50.0)             # boom_1 / boom_2 / head pivots (x, z), folded


def rig_B(name):
    bones = [('root', V(0, 0, 0), V(0, 8, 0), None),
             ('hull', V(0, 0, 8), V(0, 0, 28), 'root'),
             ('flipper_l', V(22.0, 22.6, 10.0), V(22.0, 28.8, 10.0), 'hull'),
             ('flipper_r', V(22.0, -22.6, 10.0), V(22.0, -28.8, 10.0), 'hull'),
             ('turret', V(-16.0, 0, 27.0), V(-16.0, 0, 36.0), 'hull'),
             ('boom_1', V(*B_P1[:1], 4.6, B_P1[1]), V(*B_P1[:1], -4.6, B_P1[1]), 'turret'),
             ('boom_2', V(*B_P2[:1], 4.2, B_P2[1]), V(*B_P2[:1], -4.2, B_P2[1]), 'boom_1'),
             ('head', V(*B_P3[:1], 3.6, B_P3[1]), V(*B_P3[:1], -3.6, B_P3[1]), 'boom_2')]
    joints = {'flipper_l': ('rot', Y), 'flipper_r': ('rot', Y), 'turret': ('rot', Z), 'boom_1': ('rot', Y), 'boom_2': ('rot', Y), 'head': ('rot', Y)}
    return Rig(name, bones, joints)


def build_B(rig, name):
    B = Builder(name, rig)
    for sd, s in (('l', 1), ('r', -1)):
        y0, y1 = sorted((s * B_TRACK[0], s * B_TRACK[1]))
        B.add('track_belt_' + sd, 'hull', abox(-22.0, 22.0, y0, y1, 0.0, 20.0, bevel=0.6), RUBBER)
        for x in (-22.0, 22.0):
            B.add('track_end_%s%+d' % (sd, int(x)), 'hull', cyl(V(x, y0 + 0.1, 10.0), V(x, y1 - 0.1, 10.0), 9.95, seg=16), RUBBER)
            B.add('idler_%s%+d' % (sd, int(x)), 'hull', cyl(V(x, y0 - 0.4, 10.0), V(x, y1 + 0.4, 10.0), 4.2, seg=12), BARE)
        for x in (-8.0, 8.0):
            B.add('roadwheel_%s%+d' % (sd, int(x)), 'hull', cyl(V(x, y0 - 0.4, 7.0), V(x, y1 + 0.4, 7.0), 3.0, seg=10), BARE)
        f0, f1 = sorted((s * B_FLIP[0], s * B_FLIP[1]))
        # flipper drawn folded back along the main track (rest = stowed); it swings forward / down about the front axle for sills and steps
        B.add('flipper_hub_' + sd, 'flipper_' + sd, cyl(V(22.0, f0 - 0.4, 10.0), V(22.0, f1 + 0.4, 10.0), 5.0, seg=14), BARE)
        B.add('flipper_belt_' + sd, 'flipper_' + sd, box(V(22.0, (f0 + f1) / 2, 10.0), V(-6.0, (f0 + f1) / 2, 7.4), f1 - f0, 18.0, f1 - f0, 12.0, bevel=0.5), RUBBER)
        B.add('flipper_tip_' + sd, 'flipper_' + sd, cyl(V(-6.0, f0 + 0.1, 7.4), V(-6.0, f1 - 0.1, 7.4), 6.0, seg=14), RUBBER)
    B.add('hull_core', 'hull', abox(-25.0, 24.0, -12.0, 12.0, 5.0, 23.0, bevel=0.8), COATED)
    B.add('glacis', 'hull', abox(24.0, 27.6, -11.0, 11.0, 7.0, 19.0, bevel=0.6), RUBBER)
    B.add('deck', 'hull', abox(-28.0, 26.0, -22.0, 22.0, 22.4, 27.2, bevel=0.8), COATED)
    for s in (1, -1):
        y0, y1 = sorted((s * 1.0, s * 20.6))
        B.add('case_%+d' % s, 'hull', abox(-2.0, 22.0, y0, y1, 27.1, 41.0, bevel=0.8), COATED)
        B.add('case_latch_%+d' % s, 'hull', abox(22.0, 23.2, (y0 + y1) / 2 - 3, (y0 + y1) / 2 + 3, 36.0, 38.6, bevel=0.2), IDC)
    B.add('turret_ring', 'turret', cyl(V(-16.0, 0, 27.0), V(-16.0, 0, 35.6), 8.4, seg=16), BARE)
    B.add('turret_house', 'turret', abox(-23.0, -9.4, -6.6, 6.6, 33.0, 44.0, bevel=0.8), COATED)
    B.add('boom1_hub', 'boom_1', cyl(V(-16.0, 4.6, 42.0), V(-16.0, -4.6, 42.0), 4.4, seg=14), BARE)
    B.add('boom1_link', 'boom_1', box(V(-14.0, 0, 44.0), V(22.0, 0, 44.4), 6.0, 5.4, 5.4, 5.0, bevel=0.5), COATED)
    B.add('boom1_band', 'boom_1', box(V(4.0, 0, 44.1), V(7.0, 0, 44.1), 6.6, 6.0, bevel=0.3), IDC)
    B.add('boom2_hub', 'boom_2', cyl(V(B_P2[0], 4.2, B_P2[1]), V(B_P2[0], -4.2, B_P2[1]), 3.8, seg=14), BARE)
    B.add('boom2_link', 'boom_2', box(V(20.0, 0, 51.0), V(-10.0, 0, 51.0), 5.0, 4.0, 4.6, 3.6, bevel=0.4), COATED)
    hx, hz = B_P3
    B.add('head_hub', 'head', cyl(V(hx, 3.6, hz), V(hx, -3.6, hz), 2.6, seg=12), BARE)
    B.add('head_body', 'head', abox(hx - 6.0, hx + 6.0, -6.4, 6.4, hz + 3.2, hz + 11.6, bevel=0.8), COATED)
    B.add('head_lens', 'head', cyl(V(hx + 5.8, 2.4, hz + 7.4), V(hx + 6.8, 2.4, hz + 7.4), 2.6, seg=14), GLASS)
    B.add('head_lamp', 'head', abox(hx + 5.8, hx + 6.4, -5.2, -1.8, hz + 4.6, hz + 10.0, bevel=0.15), GLASS)
    B.add('head_tool', 'head', cyl(V(hx + 6.0, -3.6, hz + 4.2), V(hx + 10.6, -3.6, hz + 4.2), 1.0, seg=10), BARE)
    return B


def b_pose(stow=0.0, flip=0.0, b1=0.0, b2=0.0, hd=0.0, yaw=0.0):
    return {'flipper_l': flip, 'flipper_r': flip, 'turret': yaw, 'boom_1': b1, 'boom_2': b2, 'head': hd}


B_L1 = math.hypot(B_P2[0] - B_P1[0], B_P2[1] - B_P1[1]); B_E1 = math.degrees(math.atan2(B_P2[1] - B_P1[1], B_P2[0] - B_P1[0]))
B_L2 = math.hypot(B_P3[0] - B_P2[0], B_P3[1] - B_P2[1]); B_E2 = math.degrees(math.atan2(B_P3[1] - B_P2[1], B_P3[0] - B_P2[0]))


def b_reach(x, z, eh=0.0, up=True):
    """boom_1 / boom_2 / head joint angles putting the head pivot at (x, z) with the head at elevation eh."""
    e1, e2 = ik2(B_P1[0], B_P1[1], x, z, B_L1, B_L2, up=up)
    p1 = B_E1 - e1; p2 = B_E2 - p1 - e2; ph = -p1 - p2 - eh
    return p1, p2, ph


B_MOVE = b_reach(-4.0, 80.0)                                              # boom half up: head looks ahead over the cases
B_WORK = b_reach(18.0, 104.0)                                             # near full reach toward a panel
B_CLIMB_FLIP = 155.0                                                      # flippers swung forward-up (~30 deg) for a sill or first step


# ======================================================================================== C  hexapod frame
C_HIP_Z = 35.0
C_LEGS = [('fl', 22.0, 10.0, 30.0), ('ml', 0.0, 10.0, 0.0), ('rl', -22.0, 10.0, -30.0)]
C_COXA, C_FEMUR, C_TIBIA, C_FEM_EL = 4.0, 15.0, 27.0, -25.0
C_FOOT = 2.4                                                              # ball foot radius; the tibia ends at the ball centre (2.42 cm up)


def c_leg_frames():
    legs = []
    for nm, hx, hy, splay in C_LEGS:
        for side, s in (('l', 1), ('r', -1)):
            u = Vector((math.sin(math.radians(splay)), s * math.cos(math.radians(splay)), 0.0))
            H = V(hx, s * hy, C_HIP_Z); P1 = H + u * C_COXA
            P2 = P1 + u * (C_FEMUR * math.cos(math.radians(C_FEM_EL))) + Z * (C_FEMUR * math.sin(math.radians(C_FEM_EL)))
            dz = P2.z - (C_FOOT + 0.02); dh = math.sqrt(C_TIBIA ** 2 - dz ** 2); F = P2 + u * dh - Z * dz
            legs.append({'leg': nm[0] + side, 'u': u, 'H': H, 'P1': P1, 'P2': P2, 'F': F, 'n': Z.cross(u)})
    return legs


C_LEGF = c_leg_frames()


def rig_C(name):
    bones = [('root', V(0, 0, 0), V(0, 8, 0), None), ('body', V(0, 0, C_HIP_Z), V(0, 0, C_HIP_Z + 12), 'root')]
    joints = {'body': ('rot', Y)}
    for L in C_LEGF:
        k = L['leg']
        bones += [('coxa_' + k, L['H'], L['H'] + Z * 4, 'body'), ('femur_' + k, L['P1'], L['P2'], 'coxa_' + k), ('tibia_' + k, L['P2'], L['F'], 'femur_' + k)]
        joints['coxa_' + k] = ('rot', Z); joints['femur_' + k] = ('rot', L['n']); joints['tibia_' + k] = ('rot', L['n'])
    bones += [('lift', V(0, 0, 0), V(0, 0, 4), 'root')]
    bones += [('turret', V(27.0, 0, 41.0), V(27.0, 0, 46.0), 'body'), ('turret_tilt', V(30.0, 4.0, 49.0), V(30.0, -4.0, 49.0), 'turret'),
              ('arm_1', V(30.0, 3.4, 30.0), V(30.0, -3.4, 30.0), 'body'), ('arm_2', V(44.0, 3.0, 30.0), V(44.0, -3.0, 30.0), 'arm_1')]
    joints.update({'turret': ('rot', Z), 'turret_tilt': ('rot', Y), 'arm_1': ('rot', Y), 'arm_2': ('rot', Y)})
    return Rig(name, bones, joints)


def build_C(rig, name):
    B = Builder(name, rig)
    B.add('body_plate', 'body', box(V(0, 0, 30.4), V(0, 0, 39.6), 20.0, 58.0, 18.0, 54.0, bevel=1.0), COATED)
    B.add('body_spine', 'body', abox(-22.0, 18.0, -1.6, 1.6, 39.4, 40.8, bevel=0.3), IDC)
    B.add('pannier', 'body', abox(-18.0, 16.0, -9.0, 9.0, 21.0, 30.8, bevel=0.8), COATED)
    B.add('pannier_lid', 'body', abox(-18.6, 16.6, -9.4, 9.4, 28.0, 29.0, bevel=0.3), IDC)
    for L in C_LEGF:
        k = L['leg']
        B.add('hip_' + k, 'coxa_' + k, cyl(L['H'] - Z * 3.0, L['H'] + Z * 3.0, 3.6, seg=12), BARE)
        B.add('coxa_' + k, 'coxa_' + k, box(L['H'], L['P1'], 4.6, 5.0, bevel=0.3), BARE)
        B.add('femur_' + k, 'femur_' + k, box(L['P1'], L['P2'], 4.4, 4.8, 3.8, 4.2, bevel=0.4), COATED)
        B.add('knee_' + k, 'tibia_' + k, cyl(L['P2'] - L['n'] * 2.6, L['P2'] + L['n'] * 2.6, 2.8, seg=12), BARE)
        B.add('tibia_' + k, 'tibia_' + k, box(L['P2'] + (L['F'] - L['P2']).normalized() * 2.0, L['F'] + Z * 3.0, 3.8, 4.0, 2.8, 3.0, bevel=0.4), COATED)
        B.add('foot_' + k, 'tibia_' + k, sphere(L['F'], C_FOOT, seg=12, rings=6), RUBBER)
    B.add('turret_base', 'turret', cyl(V(27.0, 0, 39.0), V(27.0, 0, 44.2), 4.6, seg=14), BARE)
    B.add('turret_body', 'turret_tilt', abox(23.0, 35.0, -6.0, 6.0, 44.6, 54.0, bevel=0.8), COATED)
    B.add('turret_lens', 'turret_tilt', cyl(V(34.8, 2.0, 49.6), V(35.8, 2.0, 49.6), 2.6, seg=14), GLASS)
    B.add('turret_lamp', 'turret_tilt', abox(34.8, 35.4, -5.0, -2.0, 46.0, 52.4, bevel=0.15), GLASS)
    B.add('arm1_hub', 'arm_1', cyl(V(30.0, 2.6, 30.0), V(30.0, -2.6, 30.0), 2.4, seg=12), BARE)
    B.add('arm1_link', 'arm_1', box(V(30.0, 0, 30.0), V(44.0, 0, 30.0), 3.6, 4.0, bevel=0.4), COATED)
    B.add('arm2_link', 'arm_2', box(V(44.0, 0, 30.0), V(52.0, 0, 30.0), 3.0, 3.4, bevel=0.3), BARE)
    B.add('arm2_pad', 'arm_2', abox(51.8, 53.4, -1.8, 1.8, 28.4, 31.6, bevel=0.2), RUBBER)
    return B


def c_leg_angles(L, F):
    """coxa / femur / tibia angles (deg) putting the foot of leg L at F (rest-space body frame)."""
    d = F - L['H']; dxy = Vector((d.x, d.y, 0.0))
    psi = math.degrees(math.atan2(L['u'].x * dxy.y - L['u'].y * dxy.x, L['u'].x * dxy.x + L['u'].y * dxy.y))
    u2 = Matrix.Rotation(math.radians(psi), 3, Z) @ L['u']
    P1 = L['H'] + u2 * C_COXA; r = (F - P1).dot(u2); h = F.z - P1.z
    a1, a2 = ik2(0.0, 0.0, r, h, C_FEMUR, C_TIBIA, up=True)
    e2_0 = math.degrees(math.atan2((L['F'] - L['P2']).z, (L['F'] - L['P2']).dot(L['u'])))
    p1 = -(a1 - C_FEM_EL); p2 = e2_0 - p1 - a2
    return psi, p1, p2


C_TRIPOD = {'fl': 0, 'mr': 0, 'rl': 0, 'fr': 1, 'ml': 1, 'rr': 1}


def c_gait(f, n=31, stride=None, lift=8.0):
    """1.0 s tripod cycle in place at 47.89 cm/s: each foot travels half a stride back in stance and forward in swing."""
    stride = SPEED * (n - 1) / FPS if stride is None else stride
    out = {}
    for L in C_LEGF:
        ph = ((f / (n - 1.0)) + 0.5 * C_TRIPOD[L['leg']]) % 1.0
        if ph < 0.5:
            x = stride / 4 - stride / 2 * (ph / 0.5); z = 0.0
        else:
            s = (ph - 0.5) / 0.5; x = -stride / 4 + stride / 2 * smooth(s); z = lift * math.sin(math.pi * s)
        p, a1, a2 = c_leg_angles(L, L['F'] + X * x + Z * z)
        out.update({'coxa_' + L['leg']: p, 'femur_' + L['leg']: a1, 'tibia_' + L['leg']: a2})
    return out


def c_body_offset(dz, pitch=0.0):
    """Leg angles that keep the feet planted while the body frame is lowered by dz and pitched (deg, nose up < 0)."""
    out = {'body': pitch}
    M = Matrix.Translation(V(0, 0, -dz)) @ Matrix.Translation(V(0, 0, C_HIP_Z)) @ Matrix.Rotation(math.radians(pitch), 4, Y) @ Matrix.Translation(V(0, 0, -C_HIP_Z))
    Mi = M.inverted()
    for L in C_LEGF:
        p, a1, a2 = c_leg_angles(L, Mi @ L['F'])
        out.update({'coxa_' + L['leg']: p, 'femur_' + L['leg']: a1, 'tibia_' + L['leg']: a2})
    return out, M


# ======================================================================================== build all three
rA = rig_A('Armature'); bA = build_A(rA, 'SK_RobotA_Greybox'); oA = bA.finish()
rB = rig_B('Rig_B'); bB = build_B(rB, 'SK_RobotB_Greybox'); oB = bB.finish()
rC = rig_C('Rig_C'); bC = build_C(rC, 'SK_RobotC_Greybox'); oC = bC.finish()
# body lowering of C is expressed through 'lift' on the root: re-parent body under lift so a slide moves the whole frame down
bpy.context.view_layer.objects.active = rC.ob; bpy.ops.object.mode_set(mode='EDIT')
rC.ob.data.edit_bones['body'].parent = rC.ob.data.edit_bones['lift']
bpy.ops.object.mode_set(mode='OBJECT')
rC.joints['lift'] = ('slide', Z)
rC.R = {b.name: b.matrix_local.copy() for b in rC.ob.data.bones}; rC.Ri = {k: v.inverted() for k, v in rC.R.items()}

STATES = {}
# A: rest = stowed; move / turn / wait / work
rA.action('A_stow', 1, lambda f: {})
rA.action('A_move', NLOOP + 1, a_move)
rA.action('A_crab', NLOOP + 1, a_crab)
rA.action('A_turn', NLOOP + 1, a_turn)
rA.action('A_wait', 181, a_wait)
rA.action('A_work', 211, a_work)
STATES['SK_RobotA_Greybox'] = {'rig': 'Armature', 'stowed': ['A_stow'], 'moving': ['A_move', 'A_crab', 'A_turn'], 'waiting': ['A_wait'], 'working': ['A_work']}
# B: key poses (proposal level)
rB.action('B_stow', 1, lambda f: {})
rB.action('B_move', 1, lambda f: dict(zip(('boom_1', 'boom_2', 'head'), B_MOVE)))
rB.action('B_climb', 1, lambda f: {'flipper_l': B_CLIMB_FLIP, 'flipper_r': B_CLIMB_FLIP, **dict(zip(('boom_1', 'boom_2', 'head'), B_MOVE))})
rB.action('B_work', 1, lambda f: dict(zip(('boom_1', 'boom_2', 'head'), B_WORK)))
STATES['SK_RobotB_Greybox'] = {'rig': 'Rig_B', 'stowed': ['B_stow'], 'moving': ['B_move', 'B_climb'], 'waiting': ['B_stow'], 'working': ['B_work']}
# C: crouched stow, one tripod gait cycle, reared work pose with the short arm up
stow_vals, _ = c_body_offset(16.0)
work_vals, _ = c_body_offset(-4.0, pitch=-14.0)
rC.action('C_stow', 1, lambda f: dict(stow_vals, lift=-16.0))
rC.action('C_gait', 31, c_gait)
rC.action('C_work', 1, lambda f: dict(work_vals, lift=4.0, arm_1=-40.0, arm_2=-25.0, turret_tilt=-10.0))
STATES['SK_RobotC_Greybox'] = {'rig': 'Rig_C', 'stowed': ['C_stow'], 'moving': ['C_gait'], 'waiting': ['C_stow'], 'working': ['C_work']}
for r in (rA, rB, rC):
    r.ob.animation_data.action = None
    for pb in r.ob.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
oB.hide_render = True; oC.hide_render = True
parts = {'SK_RobotA_Greybox': bA.parts, 'SK_RobotB_Greybox': bB.parts, 'SK_RobotC_Greybox': bC.parts}
meta = {'parts': parts, 'states': STATES, 'rigs': {'SK_RobotA_Greybox': rA.table(), 'SK_RobotB_Greybox': rB.table(), 'SK_RobotC_Greybox': rC.table()},
        'A': {'wheelRadiusCm': round(WR, 4), 'wheelWidthCm': 2 * A_WW, 'wheelRevolutionS': CYCLE, 'steerAxesCm': [[sx * A_MOD, -sy * A_MOD] for _, sx, sy in A_WHEELS],
              'contactRadiusCm': round(A_RC, 3), 'deckTopCm': A_UZ, 'sensorAxisStowedCm': round(A_TILT_Z, 3), 'armLinksCm': [A_L1, A_L2, A_L3], 'shoulderXZ': list(A_SH), 'mastTravelCm': list(A_SLIDE), 'panelDemoXZ': list(A_PANEL),
              'workJointsDeg': [round(v, 3) for v in A_WORK], 'workSensorTiltDeg': round(A_TILT_WORK, 3)},
        'fps': FPS, 'speedRefCmS': SPEED}
txt = bpy.data.texts.new('r006_parts.json'); txt.write(json.dumps(meta, ensure_ascii=False, indent=1, default=str))
json.dump(meta, open(PARTS_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
SC.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
print('R006_MODEL_OK', [(ob.name, len(ob.data.vertices), sum(len(p.vertices) - 2 for p in ob.data.polygons)) for ob in (oA, oB, oC)],
      'WR', round(WR, 3), 'A_WORK', [round(v, 1) for v in A_WORK], 'tilt', round(A_TILT_WORK, 1), flush=True)

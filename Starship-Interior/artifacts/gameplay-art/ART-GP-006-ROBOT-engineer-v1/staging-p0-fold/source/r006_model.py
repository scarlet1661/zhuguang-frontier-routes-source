# ART-GP-006-ROBOT P0-fold (Claude, MAIN234): the accepted wheeled inspection column A with the user's standby fold. Built from the P0 source
# (staging-p0 stays frozen); proposals B and C are not rebuilt. Changes against P0: the trunk is a front drawer block, an open rear mast
# channel and a head pocket on top; mast stage 1 is longer and folds 34.5 cm down the channel so the sensor pod sinks into the pocket;
# drawers are shallower (they clear the channel); the sensor pod is 1.2 cm narrower and sits forward of the mast. Same 21 bones.
#   A  four independently steered and driven wheels, three spare-part drawers, telescoping sensor mast, one three-joint arm in a side bay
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
A_MAST = (-6.5, 2.0)                                                      # mast axis (x, y): rear channel through the trunk (fold)
A_FOLD_MAST = -34.5                                                       # mast_1 travel when folded: sensor head sinks into the top pocket
A_CH = (-11.3, -1.7, -2.8, 6.8)                                           # mast channel x0, x1, y0, y1 (open, full trunk height)
A_PK = (-11.3, 9.5, -7.0, 11.0, 66.5)                                     # head pocket x0, x1, y0, y1, floor (above deck top)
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
    # trunk as a front block (drawers), three walls around an open mast channel, and four walls around the head pocket on top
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
        B.add('drawer_tray_%d' % i, bn, abox(-1.3, 11.8, -7.2, 11.2, z0 + 0.8, z1 - 2.6, bevel=0.4), BARE)   # shallower: clears the mast channel
    B.add('tool_rail', 'trunk', abox(-14.0, -11.6, -6.0, 10.0, u + 12.4, u + 62.4, bevel=0.4), BARE)
    for k, y in enumerate((-3.0, 2.0, 7.0)):
        B.add('tool_holster_%d' % k, 'trunk', cyl(V(-15.4, y, u + 23.4 + 3 * k), V(-15.4, y, u + 51.4 + 3 * k), 1.8, seg=10), RUBBER)
    B.add('status_plate', 'trunk', abox(-6.0, 6.0, 13.6, 15.2, u + 58.4, u + 70.4, bevel=0.4), IDC)
    B.add('status_window', 'trunk', abox(-4.0, 4.0, 15.1, 15.6, u + 61.4, u + 63.8, bevel=0.15), GLASS)
    for nm_, b_ in (('front', (cx1, 12.7, -11.3, 15.3)), ('left', (-12.7, cx1, cy1, 15.3)), ('right', (-12.7, cx1, -11.3, cy0)), ('back', (-12.7, cx0, cy0, cy1))):
        B.add('waist_band_' + nm_, 'trunk', abox(*b_, u + 51.0, u + 53.4, bevel=0.5 if nm_ != 'back' else 0.2), RUBBER)   # leaves the mast channel open
    B.add('front_strip', 'trunk', abox(11.4, 12.8, -8.0, 12.0, u + 55.0, u + 59.4, bevel=0.3), IDC)
    B.add('front_lamp', 'trunk', abox(12.6, 13.2, -6.0, 10.0, u + 56.2, u + 58.2, bevel=0.15), GLASS)
    for x in (-6.5, 6.5):
        B.add('handle_post_%+d' % int(x), 'trunk', abox(x - 0.9, x + 0.9, 14.0, 17.6, u + 40.2, u + 42.2, bevel=0.2), BARE)
    B.add('handle_bar', 'trunk', abox(-8.4, 8.4, 17.0, 18.6, u + 39.9, u + 42.5, bevel=0.4), RUBBER)
    B.add('status_beacon', 'trunk', cyl(V(10.7, 12.6, u + 77.2), V(10.7, 12.6, u + 79.0), 1.1, 0.9, seg=12), IDC)
    B.add('arm_boss', 'trunk', cyl(V(A_SH[0], -9.4, A_SH[1]), V(A_SH[0], -12.9, A_SH[1]), 5.0, seg=14), BARE)
    mx, my = A_MAST
    # telescoping mast (stage 1 runs down the channel so it stays engaged from folded to fully raised) and sensor pod (no face: one thermal
    # lens, one ranging lens, a vertical lamp slit, a top ranging puck); folded, the pod sits in the head pocket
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


def a_crab(f):                                                            # 1.6 s loop: proposed sideways step to the robot's LEFT (UE -Y);
    return dict(a_wheels(90.0, 360.0 * f / NLOOP), sensor_pan=30.0)        # the current runtime turns the body toward travel instead (MAIN234 D)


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


# ---------------------------------------------------------------------------------------- standby fold (MAIN234 user feature)
# One scalar Fold F in [0, 1] (0 = ready, 1 = parked_folded) drives every fold joint, so a stop is "hold F" and a reverse is "F changes
# direction" from the current pose - no jump, no pop-in. Order inside F: 0-0.2 the scan (pan / tilt) returns to 0; 0.15-0.85 mast_1 lowers
# 34.5 cm and the sensor pod sinks into the head pocket; 0.8-1 the wheels toe in to the parked X stance. The arm stays in its bay (it is
# already folded in ready); drawers stay shut. No new bones: F reuses mast_1, sensor_pan / tilt and steer_*.
A_PARK = {'fl': 45.0, 'fr': -45.0, 'bl': -45.0, 'br': 45.0}               # parked X stance (wheels point at the centre)


def fold_vals(F, base=None):
    base = base or {}; k = 1.0 - smooth(F / 0.2); park = smooth((F - 0.8) / 0.2)
    out = a_wheels({n: v * park for n, v in A_PARK.items()}, 0.0)
    out.update({'sensor_pan': base.get('sensor_pan', 0.0) * k, 'sensor_tilt': base.get('sensor_tilt', 0.0) * k, 'mast_1': A_FOLD_MAST * smooth((F - 0.15) / 0.70)})
    return out


def keyed(keys, f):
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            return v0 + (v1 - v0) * smooth((f - f0) / float(f1 - f0)) if f1 > f0 else v1
    return keys[-1][1]


A_FOLD_CYCLE = [(0, 1.0), (60, 0.0), (120, 0.0), (180, 1.0), (200, 1.0)]  # deploy 2 s, ready 2 s (scan), stow 2 s, hold
A_FOLD_INTERRUPT = [(0, 1.0), (33, 0.45), (48, 0.45), (75, 1.0), (90, 1.0), (150, 0.0), (170, 0.0), (194, 0.4), (209, 0.4), (235, 0.0), (250, 0.0)]


def a_fold_cycle(f):
    scan = {'sensor_pan': 15.0 * math.sin(2 * math.pi * (f - 60) / 60.0) if 60 <= f <= 180 else 0.0}
    return fold_vals(keyed(A_FOLD_CYCLE, f), scan)


def a_fold_interrupt(f):                                                   # deploy stops at 55 %, holds, reverses; full deploy; stow stops at 40 %, redeploys
    scan = {'sensor_pan': 10.0 * math.sin(2 * math.pi * (f - 150) / 50.0) if 150 <= f <= 250 else 0.0}
    return fold_vals(keyed(A_FOLD_INTERRUPT, f), scan)


# ======================================================================================== build A (fold revision: A only)
rA = rig_A('Armature'); bA = build_A(rA, 'SK_RobotA_Greybox'); oA = bA.finish()
STATES = {}
# rest = ready (the P0 stowed pose); folded is a pose of the same skeleton
rA.action('A_ready', 1, lambda f: {})
rA.action('A_folded', 1, lambda f: fold_vals(1.0))
rA.action('A_fold_cycle', 201, a_fold_cycle)
rA.action('A_fold_interrupt', 251, a_fold_interrupt)
rA.action('A_move', NLOOP + 1, a_move)
rA.action('A_crab', NLOOP + 1, a_crab)
rA.action('A_turn', NLOOP + 1, a_turn)
rA.action('A_wait', 181, a_wait)
rA.action('A_work', 211, a_work)
STATES['SK_RobotA_Greybox'] = {'rig': 'Armature', 'parked_folded': ['A_folded'], 'deploying_stowing': ['A_fold_cycle', 'A_fold_interrupt'], 'ready_idle': ['A_ready'],
                               'moving': ['A_move', 'A_crab', 'A_turn'], 'waiting': ['A_wait'], 'working': ['A_work']}
rA.ob.animation_data.action = None
for pb in rA.ob.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
FOLD_SAMPLES = {'%.2f' % F: {k: round(v, 4) for k, v in fold_vals(F).items()} for F in (0.0, 0.25, 0.5, 0.75, 1.0)}
meta = {'parts': {'SK_RobotA_Greybox': bA.parts}, 'states': STATES, 'rigs': {'SK_RobotA_Greybox': rA.table()},
        'A': {'wheelRadiusCm': round(WR, 4), 'wheelWidthCm': 2 * A_WW, 'wheelRevolutionS': CYCLE, 'steerAxesCm': [[sx * A_MOD, -sy * A_MOD] for _, sx, sy in A_WHEELS],
              'contactRadiusCm': round(A_RC, 3), 'deckTopCm': A_UZ, 'sensorAxisReadyCm': round(A_TILT_Z, 3), 'armLinksCm': [A_L1, A_L2, A_L3],
              'shoulderXZ': list(A_SH), 'mastTravelCm': list(A_SLIDE), 'panelDemoXZ': list(A_PANEL), 'workJointsDeg': [round(v, 3) for v in A_WORK],
              'workSensorTiltDeg': round(A_TILT_WORK, 3)},
        'fold': {'scalar': 'F in [0, 1]: 0 ready_idle, 1 parked_folded; stop = hold F, reverse = change the sign of dF/dt',
                 'mapping': {'sensor_pan / sensor_tilt': 'scan value x (1 - smoothstep(F / 0.2))', 'mast_1': '%.1f cm x smoothstep((F - 0.15) / 0.70)' % A_FOLD_MAST,
                             'steer_*': 'parked X stance x smoothstep((F - 0.8) / 0.2): fl +45, fr -45, bl -45, br +45 (authoring joint values)',
                             'arm / drawers / mast_2': 'unchanged (arm already in its bay at ready; drawers shut; mast_2 at 0)'},
                 'parkedStanceDeg': A_PARK, 'mastFoldCm': A_FOLD_MAST, 'channel': list(A_CH), 'pocket': list(A_PK),
                 'clips': {'A_fold_cycle': A_FOLD_CYCLE, 'A_fold_interrupt': A_FOLD_INTERRUPT}, 'samples': FOLD_SAMPLES, 'durationS': {'deploy': 2.0, 'stow': 2.0}},
        'fps': FPS, 'speedRefCmS': SPEED}
txt = bpy.data.texts.new('r006_parts.json'); txt.write(json.dumps(meta, ensure_ascii=False, indent=1, default=str))
json.dump(meta, open(PARTS_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
SC.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
print('R006F_MODEL_OK', (oA.name, len(oA.data.vertices), sum(len(p.vertices) - 2 for p in oA.data.polygons)), 'bones', len(rA.names),
      'A_WORK', [round(v, 1) for v in A_WORK], 'tilt', round(A_TILT_WORK, 1), flush=True)

# Pass 2: Sculpted upper-right shoulder massing (F1-F3) in exact harmony with SM_MineRock_Foreground's
# existing outer silhouette & upper V-notch:
#   - Right (x=855..915): ONE continuous, solid, sunlit Front Shoulder ("前肩", X~335..365 m, zero fan-slots)
#   - Middle (x=826..858): ONE continuous, bold, varying-width dark Inward-Turning Side Face ("侧面", X~348->202 m)
#                          running cleanly from top crest to lower shoulder (NO keyhole/pothole in the middle!)
#   - Inner (x=796..828): Recessed Rear Wall ("退开的后壁", X~195..218 m, stepped ~140 m back, partly occluded by
#                         Front Shoulder, tucked cleanly beneath the original upper V-notch silhouette!)
#   - Strictly outside approach-near (734 m) frame (0 changed px in approach-near!).
# Run with: blender.exe --background --factory-startup --python build_right_shoulder.py
import sys, os, json, math
sys.dont_write_bytecode = True
import bpy
import bmesh
from mathutils import Vector, Matrix
import numpy as np

DRIFT_SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0\source'
sys.path.insert(0, DRIFT_SRC)
import g1_scene as G

WORK = r'C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\right_shoulder'
OUT_DIR = os.path.join(WORK, 'renders')
os.makedirs(OUT_DIR, exist_ok=True)

STAR_TOWARD = Vector((0.9254165783983234, -0.16317591116653482, 0.3420201433256687)).normalized()


def load_png_u8(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return np.clip(np.round(px.reshape(h, w, 4)[::-1, :, :3] * 255.0), 0, 255).astype(np.uint8)


def save_png_u8(arr_u8, path):
    h, w, _ = arr_u8.shape
    img = bpy.data.images.new(name='tmp_save', width=w, height=h, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = arr_u8[::-1].astype(np.float32) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def tris_to_blender_obj(name, tris_np, collection, mat=None, smooth=False):
    pts = tris_np.reshape(-1, 3)
    keys = np.round(pts * 1000.0).astype(np.int64)
    _, uniq_idx, inv = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    verts = pts[uniq_idx].tolist()
    faces = inv.reshape(-1, 3).tolist()
    faces = [f for f in faces if f[0] != f[1] and f[1] != f[2] and f[0] != f[2]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def make_rock_material(name='Mat_AsteroidRock', base_rgb=(0.245, 0.252, 0.232), roughness=0.92):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.12

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (0.045, 0.036, 0.058)
    mapping.inputs['Rotation'].default_value = (0.0, 0.24, -0.15)

    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 1.35
    n1.inputs['Detail'].default_value = 10.0
    n1.inputs['Roughness'].default_value = 0.70
    n1.inputs['Distortion'].default_value = 0.35

    n2 = nt.nodes.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 7.5
    n2.inputs['Detail'].default_value = 12.0
    n2.inputs['Roughness'].default_value = 0.78

    mix1 = nt.nodes.new('ShaderNodeMix')
    mix1.data_type = 'FLOAT'
    mix1.inputs['Factor'].default_value = 0.45

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (base_rgb[0] * 0.54, base_rgb[1] * 0.54, base_rgb[2] * 0.52, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (base_rgb[0] * 1.24, base_rgb[1] * 1.24, base_rgb[2] * 1.22, 1.0)

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.50
    bump.inputs['Distance'].default_value = 1.4

    nt.links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], n1.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], n2.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], mix1.inputs['A'])
    nt.links.new(n2.outputs['Fac'], mix1.inputs['B'])
    nt.links.new(mix1.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(mix1.outputs['Result'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_clay_material(name='Mat_Clay'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (0.30, 0.30, 0.30, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.98
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    return mat


def rock_noise(x, y, z):
    return (
        0.52 * math.sin(0.039 * x + 0.028 * y + 0.044 * z) * math.cos(0.025 * x - 0.035 * y + 0.031 * z)
        + 0.32 * (abs(math.sin(0.082 * x - 0.068 * y + 0.091 * z + 0.8)) - 0.5)
        + 0.16 * math.cos(0.16 * x + 0.14 * y - 0.17 * z + 1.9)
    )


def build_pocket_cutter(collection):
    """
    Carve ONLY the slotted upper-right face (R-under-63/64/65: Z in [56..176], Y in [-298..-152])
    cleanly back to X=155 m, staying strictly OUTSIDE the 734 m approach-near frame (Y <= -152 m, Z >= 56 m)!
    """
    bm = bmesh.new()
    ny, nz = 18, 16
    ys = np.linspace(-300.0, -158.0, ny)
    fg, bg = [], []
    for y in ys:
        t_y = (y - (-300.0)) / 142.0  # 0 outer right -> 1 inner Y=-158 (strictly 0 px in approach-near!)
        z_lo = 52.0 + 30.0 * (t_y ** 1.15)
        z_hi = 178.0
        zs = np.linspace(z_lo, z_hi, nz)
        fr, br = [], []
        for z in zs:
            fr.append(bm.verts.new((410.0, y, z)))
            br.append(bm.verts.new((152.0, y, z)))
        fg.append(fr)
        bg.append(br)

    for iy in range(ny - 1):
        for iz in range(nz - 1):
            bm.faces.new((bg[iy][iz], bg[iy][iz + 1], bg[iy + 1][iz + 1], bg[iy + 1][iz]))
            bm.faces.new((fg[iy][iz], fg[iy + 1][iz], fg[iy + 1][iz + 1], fg[iy][iz + 1]))
    for iz in range(nz - 1):
        bm.faces.new((bg[0][iz], fg[0][iz], fg[0][iz + 1], bg[0][iz + 1]))
        bm.faces.new((bg[-1][iz], bg[-1][iz + 1], fg[-1][iz + 1], fg[-1][iz]))
    for iy in range(ny - 1):
        bm.faces.new((bg[iy][0], bg[iy + 1][0], fg[iy + 1][0], fg[iy][0]))
        bm.faces.new((bg[iy][-1], fg[iy][-1], fg[iy + 1][-1], bg[iy + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Cutter_RightSlots')
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new('Cutter_RightSlots', me)
    collection.objects.link(obj)
    return obj


def build_front_shoulder_and_side(collection, mat, orig_rock_tris):
    """
    Build ONE clean, continuous, sunlit Front Shoulder ("前肩") on the outer right headland
    with a crisp, unmistakable, varying-width Inward-Turning Side Face ("转向洞内的侧面"):
      - Front Shoulder crest ridge runs cleanly along the INNER edge of the headland:
          * Top Z=168: Y_crest=-202 (right at the peak of the natural V-notch!), X_crest=306
          * Upper-mid Z=138 (F1): Y_crest=-206, X_crest=334
          * Mid Z=102 (F2): Y_crest=-215 (bold angular step!), X_crest=352 -> widest dark side face (~26-30 px)!
          * Lower-mid Z=75 (F3): Y_crest=-186, X_crest=362 (widens naturally toward cave cheek!)
          * Base Z=48: Y_crest=-158, X_crest=365 (blends smoothly into intact lower right headland!)
      - Turned Side Face sweeps cleanly inward & backward from (X_crest, Y_crest) -> (X_crease~200, Y_crease~-178..-155),
        facing strongly toward +Y (cave interior) so it turns sharply into crisp dark half-tone / shadow!
      - NO pothole/keyhole in the middle: the Front Shoulder is 100% solid sunlit stone on the right,
        the Turned Side Face is 100% continuous dark-shaded cliff turning into the cave!
    """
    V = orig_rock_tris.reshape(-1, 3)
    def y_outer_at(z):
        m = (V[:, 0] > 170.0) & (V[:, 1] < -150.0) & (np.abs(V[:, 2] - z) < 12.0)
        if not m.any():
            return -275.0
        return float(np.percentile(V[m, 1], 1))

    nz = 20
    zs = np.linspace(40.0, 174.0, nz)

    z_ctrl =        [ 44.0,   62.0,   82.0,  106.0,  134.0,  156.0,  174.0]
    y_crest_ctrl =  [-164.0, -182.0, -206.0, -220.0, -210.0, -206.0, -212.0]  # bold natural varying-width ridge!
    x_crest_ctrl =  [ 364.0,  362.0,  358.0,  350.0,  332.0,  310.0,  294.0]
    y_crease_ctrl = [-156.0, -162.0, -172.0, -180.0, -182.0, -188.0, -196.0]  # clean inner crease meeting rear wall
    x_crease_ctrl = [ 242.0,  218.0,  196.0,  184.0,  180.0,  176.0,  172.0]

    n_sec = 16
    bm = bmesh.new()
    rings = []

    for iz, z in enumerate(zs):
        y_out = max(-294.0, min(-252.0, y_outer_at(z)))
        y_cr = float(np.interp(z, z_ctrl, y_crest_ctrl))
        x_cr = float(np.interp(z, z_ctrl, x_crest_ctrl))
        y_in = float(np.interp(z, z_ctrl, y_crease_ctrl))
        x_in = float(np.interp(z, z_ctrl, x_crease_ctrl))

        x_out = x_cr - 36.0 + 10.0 * (1.0 - (z - 40.0) / 134.0)

        ring = []
        for iv in range(n_sec):
            if iv <= 4:
                # Continuous sunlit Front Shoulder face: broad, solid, subtly faceted (ZERO slots!)
                s = iv / 4.0
                y = y_out + s * (y_cr - y_out)
                x = x_out + s * (x_cr - x_out) + 7.0 * math.sin(s * math.pi)
                if 0 < iv < 4 and 0 < iz < nz - 1:
                    x += 4.5 * rock_noise(x, y, z)
            elif iv <= 10:
                # Clean, continuous, boldly faceted Inward-Turning Side Face ("侧面") — NO pothole indentation!
                s = (iv - 4) / 6.0
                x = x_cr + s * (x_in - x_cr)
                y = y_cr + s * (y_in - y_cr)
                if 4 < iv < 10:
                    # Slight natural planar rock step along the cliff face, kept convex/planar so shading stays unified!
                    y += 2.2 * math.sin(s * math.pi) * rock_noise(x * 0.65, y * 0.75, z * 0.70)
                    x += 2.5 * rock_noise(x * 0.70, y, z * 0.75)
            else:
                # Buried back closure inside rock00
                s = (iv - 10) / 6.0
                x_b = 135.0
                if s < 0.5:
                    t = s / 0.5
                    x = x_in * (1.0 - t) + x_b * t
                    y = y_in * (1.0 - t) + y_out * t
                else:
                    t = (s - 0.5) / 0.5
                    x = x_b * (1.0 - t) + x_out * t
                    y = y_out
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for iz in range(nz - 1):
        for iv in range(n_sec):
            iv2 = (iv + 1) % n_sec
            bm.faces.new((rings[iz][iv], rings[iz][iv2], rings[iz + 1][iv2], rings[iz + 1][iv]))

    for end_ring, flip in [(rings[0], True), (rings[-1], False)]:
        ctr = sum((v.co for v in end_ring), Vector((0, 0, 0))) / len(end_ring)
        if not flip:
            ctr.z += 3.0
        cv = bm.verts.new(ctr)
        for iv in range(n_sec):
            iv2 = (iv + 1) % n_sec
            if flip:
                bm.faces.new((end_ring[iv2], end_ring[iv], cv))
            else:
                bm.faces.new((end_ring[iv], end_ring[iv2], cv))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Shoulder_Front')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new('Shoulder_Front', me)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_recessed_rear_wall(collection, mat, orig_rock_tris):
    """
    Build the Recessed Rear Rock Wall ("明显退开的后方岩壁"):
      - Sits stepped ~130-145 m BEHIND the Front Shoulder (X ~ 196..226 m vs Front Shoulder X ~ 334..362 m).
      - Outer portion (Y = -225 .. -174 m) is PHYSICALLY OCCLUDED behind the Front Shoulder ("由前肩遮住一部分").
      - Inner visible portion (Y = -174 .. -148 m) emerges cleanly from behind the dark turned side face,
        tucked RESPECTFULLY BELOW the original upper V-notch silhouette (Z_top slopes down from Z=162 at Y=-185
        to Z=140 at Y=-152 — matching the original V-notch profile so NO flat pillar pokes into the sky!).
      - Bottom stays at Z >= 64 m at Y=-152 m so ZERO pixels change inside approach-near (734 m)!
    """
    nz = 15
    ny = 14
    ys = np.linspace(-232.0, -158.0, ny)

    bm = bmesh.new()
    fg, bg = [], []
    for iy, y in enumerate(ys):
        t_y = (y - (-232.0)) / 74.0  # 0 hidden behind shoulder -> 1 smoothly merging into existing rock00 at Y=-158
        z_hi = 166.0 - 28.0 * (t_y ** 1.1)
        z_lo = 56.0 + 28.0 * (t_y ** 1.2)  # strictly 0 px in approach-near!
        zs = np.linspace(z_lo, z_hi, nz)

        fr, br = [], []
        for iz, z in enumerate(zs):
            t_z = iz / (nz - 1)
            # Recessed rear wall sits cleanly at X ~ 192 m (lower) -> 178 m (upper),
            # smoothly meeting rock00's existing inner cheek (X ~ 166..176 m) at Y=-158 with NO dark second vertical slit!
            xf = 194.0 - 16.0 * t_z - 14.0 * (t_y ** 1.6)
            if 0 < iy < ny - 1 and 0 < iz < nz - 1:
                xf += 4.5 * rock_noise(xf, y, z)
            fr.append(bm.verts.new((xf, y, z)))
            br.append(bm.verts.new((125.0, y, z)))
        fg.append(fr)
        bg.append(br)

    for iy in range(ny - 1):
        for iz in range(nz - 1):
            bm.faces.new((fg[iy][iz], fg[iy + 1][iz], fg[iy + 1][iz + 1], fg[iy][iz + 1]))
            bm.faces.new((bg[iy][iz], bg[iy][iz + 1], bg[iy + 1][iz + 1], bg[iy + 1][iz]))
    for iz in range(nz - 1):
        bm.faces.new((bg[0][iz], fg[0][iz], fg[0][iz + 1], bg[0][iz + 1]))
        bm.faces.new((bg[-1][iz], bg[-1][iz + 1], fg[-1][iz + 1], fg[-1][iz]))
    for iy in range(ny - 1):
        bm.faces.new((bg[iy][0], bg[iy + 1][0], fg[iy + 1][0], fg[iy][0]))
        bm.faces.new((bg[iy][-1], fg[iy][-1], fg[iy + 1][-1], bg[iy + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Wall_RearRecessed')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new('Wall_RearRecessed', me)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def apply_boolean_diff(target_obj, cutter_obj):
    mod = target_obj.modifiers.new(name='BoolDiff', type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def setup_camera(name, cam_dict, collection):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens_unit = 'FOV'
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.angle = math.radians(cam_dict['fov'])
    cam_data.clip_start = 1.0
    cam_data.clip_end = 10000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    collection.objects.link(cam_obj)

    E = cam_dict['eye']
    B = cam_dict['basis']
    fwd, right, up = B[0], B[1], B[2]
    M = Matrix((
        (right[0], up[0], -fwd[0], E[0]),
        (right[1], up[1], -fwd[1], E[1]),
        (right[2], up[2], -fwd[2], E[2]),
        (0.0,      0.0,   0.0,     1.0),
    ))
    cam_obj.matrix_world = M
    return cam_obj


def setup_lighting(collection):
    world = bpy.data.worlds.new('SpaceWorld')
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.011, 0.012, 0.013, 1.0)
    bg.inputs['Strength'].default_value = 1.0

    sun_data = bpy.data.lights.new('StarSun', type='SUN')
    sun_data.energy = 3.6
    sun_data.angle = math.radians(1.0)
    sun_data.color = (1.0, 0.99, 0.96)
    sun_obj = bpy.data.objects.new('StarSun', sun_data)
    collection.objects.link(sun_obj)
    q = STAR_TOWARD.to_track_quat('Z', 'Y')
    sun_obj.matrix_world = q.to_matrix().to_4x4()
    return sun_obj


def configure_cycles(scene, samples=48):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transparent_max_bounces = 2
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0


def render_rgba(scene, cam_obj, path):
    scene.camera = cam_obj
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]


def slice_mesh_z(tris, z_val):
    c = tris[:, :, 2] - z_val
    mn, mx = c.min(1), c.max(1)
    hit = np.flatnonzero((mn <= 0.0) & (mx >= 0.0) & ((mx - mn) > 1e-6))
    segs = []
    for i in hit:
        pts = []
        t, v = tris[i], c[i]
        for e0, e1 in ((0, 1), (1, 2), (2, 0)):
            v0, v1 = v[e0], v[e1]
            if (v0 <= 0.0 and v1 > 0.0) or (v1 <= 0.0 and v0 > 0.0):
                a = -v0 / (v1 - v0)
                p = t[e0] + a * (t[e1] - t[e0])
                pts.append([round(float(p[0]), 2), round(float(p[1]), 2)])
        if len(pts) == 2:
            segs.append(pts)
    return segs


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = scene.collection

    S = G.scene()
    C = G.cameras()
    orig_rock_tris = S['foundation574/rock00']

    mat_rock = make_rock_material('Mat_AsteroidRock', base_rgb=(0.245, 0.253, 0.232), roughness=0.92)
    mat_clay = make_clay_material('Mat_Clay')

    obj_rock = tris_to_blender_obj('MotherRock', orig_rock_tris, col, mat=mat_rock, smooth=False)
    cutter = build_pocket_cutter(col)
    print('Carving R-under-63/64/65 slotted pocket out of MotherRock...')
    apply_boolean_diff(obj_rock, cutter)
    cutter.hide_render = True
    cutter.hide_viewport = True

    obj_shoulder = build_front_shoulder_and_side(col, mat_rock, orig_rock_tris)
    obj_rear = build_recessed_rear_wall(col, mat_rock, orig_rock_tris)

    for k in ('008', '010', '011', '012', 'reuse02'):
        if k in S:
            tris_to_blender_obj(f'Eq_{k}', S[k], col, mat=mat_rock, smooth=False)

    cam_far = setup_camera('Cam_Far', C['approach-far'], col)
    setup_lighting(col)
    configure_cycles(scene, samples=48)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    def obj_to_tris(obj):
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        verts = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
        tris = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in me.loop_triangles], dtype=np.int32)
        ev.to_mesh_clear()
        return verts[tris] if len(tris) else np.zeros((0, 3, 3))

    t_rock_mod = obj_to_tris(obj_rock)
    t_shoulder = obj_to_tris(obj_shoulder)
    t_rear = obj_to_tris(obj_rear)
    np.savez_compressed(os.path.join(WORK, 'right_shoulder_geom.npz'),
                        rock_mod=t_rock_mod, shoulder=t_shoulder, rear=t_rear)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'right_shoulder.blend'))

    print('Rendering Textured Cycles approach-far...')
    cyc_rgba = render_rgba(scene, cam_far, os.path.join(OUT_DIR, 'cycles_textured_far.png'))

    for ob in (obj_rock, obj_shoulder, obj_rear):
        ob.data.materials[0] = mat_clay
    configure_cycles(scene, samples=32)
    print('Rendering Clay Cycles approach-far...')
    clay_rgba = render_rgba(scene, cam_far, os.path.join(OUT_DIR, 'cycles_clay_far.png'))

    real_u8 = load_png_u8(C['approach-far']['image'])
    real_lin = (real_u8.astype(np.float64) / 255.0) ** 2.2

    d_orig, o_orig, _ = G.raster(C['approach-far'], [orig_rock_tris], ss=1)
    d_new, o_new, _ = G.raster(C['approach-far'], [t_rock_mod, t_shoulder, t_rear], ss=1)

    cyc_lin = (np.clip(cyc_rgba[..., :3].astype(np.float64), 0.0, 1.0) ** 2.2) * cyc_rgba[..., 3:4]
    yy, xx = np.mgrid[0:720, 0:1280]
    d_so = np.where(o_orig >= 0, d_orig, 0.0)
    d_sn = np.where(o_new >= 0, d_new, 0.0)
    cal_mask = (o_orig == 0) & (o_new == 0) & (np.abs(d_sn - d_so) < 2.0) & (xx >= 820) & (xx <= 905) & (yy >= 205) & (yy <= 265)
    cal_real = np.median(real_lin[cal_mask], axis=0)
    cal_cyc = np.maximum(np.median(cyc_lin[cal_mask], axis=0), 1e-4)
    gain = cal_real / cal_cyc
    print(f'Calibration px={int(cal_mask.sum())} gain={gain.round(3).tolist()}')

    cyc_matched_lin = np.clip(cyc_lin * gain[None, None, :], 0.0, 1.0)

    depth_diff = np.where((o_orig >= 0) & (o_new >= 0), np.abs(d_sn - d_so), 999.0)
    changed = (o_orig == 0) & (xx >= 795) & (yy >= 100) & (yy <= 208) & (
        np.isin(o_new, [1, 2]) | ((o_new == 0) & (depth_diff > 1.8))
    )

    # Feather ONLY along the lower blend band (y in [186..210]) where sculpted shoulder meets untouched lower headland
    blend_w = changed.astype(np.float64)
    k_rad = 5
    pad = np.pad(blend_w, ((k_rad, k_rad), (k_rad, k_rad)), mode='edge')
    cs = np.cumsum(pad, axis=0)
    bv = (cs[2 * k_rad:] - cs[:-2 * k_rad])[:720] / (2 * k_rad)
    cs2 = np.cumsum(bv, axis=1)
    bhv = (cs2[:, 2 * k_rad:] - cs2[:, :-2 * k_rad])[:, :1280] / (2 * k_rad)
    seam_band = (o_orig == 0) & (yy >= 186) & (yy <= 212) & (xx >= 795)
    blend_w = np.where(seam_band, np.clip(bhv, 0.0, 1.0), blend_w)
    # Lock outer silhouette strictly to original rock00 pixels
    blend_w = np.where(o_orig == 0, blend_w, 0.0)

    comp_lin = cyc_matched_lin * blend_w[..., None] + real_lin * (1.0 - blend_w[..., None])
    comp_u8 = np.clip(np.round((np.clip(comp_lin, 0.0, 1.0) ** (1.0 / 2.2)) * 255.0), 0, 255).astype(np.uint8)
    out_far = os.path.join(OUT_DIR, 'approach-far_right-shoulder_720.png')
    save_png_u8(comp_u8, out_far)

    # 2x diagnostic Before / After / Clay
    c_x0, c_x1, c_y0, c_y1 = 760, 930, 95, 255
    clay_u8 = np.clip(np.round(np.clip(clay_rgba[..., :3] * clay_rgba[..., 3:4], 0, 1) * 255.0), 0, 255).astype(np.uint8)
    # Also composite clay inside original rock00 silhouette so clay diagnostic matches exact outer contour
    clay_masked = np.where((o_orig == 0)[..., None], clay_u8, 0)
    z_orig = np.repeat(np.repeat(real_u8[c_y0:c_y1, c_x0:c_x1], 2, 0), 2, 1)
    z_aft = np.repeat(np.repeat(comp_u8[c_y0:c_y1, c_x0:c_x1], 2, 0), 2, 1)
    z_clay = np.repeat(np.repeat(clay_masked[c_y0:c_y1, c_x0:c_x1], 2, 0), 2, 1)
    trip = np.full((340, 340 * 3 + 40, 3), 24, dtype=np.uint8)
    trip[10:330, 10:350] = z_orig
    trip[10:330, 360:700] = z_aft
    trip[10:330, 710:1050] = z_clay
    save_png_u8(trip, os.path.join(OUT_DIR, 'diag_before_after_clay_2x.png'))

    # Exact 734 m (approach-near) out-of-frame verification!
    cam_near = C['approach-near']
    d_n_orig, o_n_orig, _ = G.raster(cam_near, [orig_rock_tris], ss=1)
    d_n_new, o_n_new, _ = G.raster(cam_near, [t_rock_mod, t_shoulder, t_rear], ss=1)
    d_n_so = np.where(o_n_orig >= 0, d_n_orig, 0.0)
    d_n_sn = np.where(o_n_new >= 0, d_n_new, 0.0)
    d_n_diff = np.where((o_n_orig >= 0) & (o_n_new >= 0), np.abs(d_n_sn - d_n_so), 999.0)
    near_changed = np.isin(o_n_new, [1, 2]) | ((o_n_orig == 0) & (o_n_new == 0) & (d_n_diff > 1.8)) | ((o_n_orig == 0) & (o_n_new < 0))
    all_mod_v = np.concatenate([t_shoulder.reshape(-1, 3), t_rear.reshape(-1, 3)], axis=0)
    xy_n, dep_n = G.proj(cam_near, all_mod_v)
    verts_in_near = (dep_n > 0) & (xy_n[:, 0] >= 0) & (xy_n[:, 0] < 1280) & (xy_n[:, 1] >= 0) & (xy_n[:, 1] < 720)
    near_report = {
        'nearChangedPx': int(near_changed.sum()),
        'shoulderNearPx': int((o_n_new == 1).sum()),
        'rearNearPx': int((o_n_new == 2).sum()),
        'modVertsInsideNearFrame': int(verts_in_near.sum()),
        'modVertsNearXRange': [round(float(xy_n[:, 0].min()), 1), round(float(xy_n[:, 0].max()), 1)],
        'modVertsNearYRange': [round(float(xy_n[:, 1].min()), 1), round(float(xy_n[:, 1].max()), 1)],
        'farChangedPx': int(changed.sum()),
        'farChangedBbox': [int(np.nonzero(changed)[1].min()), int(np.nonzero(changed)[0].min()),
                           int(np.nonzero(changed)[1].max()), int(np.nonzero(changed)[0].max())],
    }
    print('VERIFICATION:', json.dumps(near_report, indent=2))

    sec_data = {
        'zLevelM': 102.0,
        'orig_z102': slice_mesh_z(orig_rock_tris, 102.0),
        'rock_mod_z102': slice_mesh_z(t_rock_mod, 102.0),
        'shoulder_z102': slice_mesh_z(t_shoulder, 102.0),
        'rear_z102': slice_mesh_z(t_rear, 102.0),
        'orig_z121_F1': slice_mesh_z(orig_rock_tris, 121.0),
        'shoulder_z121_F1': slice_mesh_z(t_shoulder, 121.0),
        'rear_z121_F1': slice_mesh_z(t_rear, 121.0),
        'orig_z78_F3': slice_mesh_z(orig_rock_tris, 78.0),
        'shoulder_z78_F3': slice_mesh_z(t_shoulder, 78.0),
        'rear_z78_F3': slice_mesh_z(t_rear, 78.0),
        'verification': near_report,
    }
    json.dump(sec_data, open(os.path.join(WORK, 'horizontal_section_data.json'), 'w', encoding='utf-8'))
    print('Saved horizontal_section_data.json')


if __name__ == '__main__':
    main()

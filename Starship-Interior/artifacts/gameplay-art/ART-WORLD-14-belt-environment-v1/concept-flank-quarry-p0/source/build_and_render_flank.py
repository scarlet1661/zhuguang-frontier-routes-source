# Pass 3: Final-polish 3D "砾环侧腹采场" (North/+Y flank quarry + unified faceted ~48m natural rock bench
# + unmistakable exposed vs embedded 009 apron edge) in Blender 5.2 Cycles, exact approach-far & approach-near cameras.
# Run with: blender.exe --background --factory-startup --python build_and_render_flank.py
import sys, os, json, math
sys.dont_write_bytecode = True
import bpy
import bmesh
from mathutils import Vector, Matrix
import numpy as np

DRIFT_SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0\source'
sys.path.insert(0, DRIFT_SRC)
import g1_scene as G

WORK = r'C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\flank_quarry'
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


def make_rock_material(name='Mat_AsteroidRock', base_rgb=(0.245, 0.253, 0.232), roughness=0.92):
    """High-detail mottled granite rock shader closely matching SM_MineRock_Foreground's real UE5 grain."""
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
    mapping.inputs['Scale'].default_value = (0.048, 0.036, 0.062)
    mapping.inputs['Rotation'].default_value = (0.0, 0.26, -0.18)

    noise_macro = nt.nodes.new('ShaderNodeTexNoise')
    noise_macro.inputs['Scale'].default_value = 1.35
    noise_macro.inputs['Detail'].default_value = 12.0
    noise_macro.inputs['Roughness'].default_value = 0.72
    noise_macro.inputs['Distortion'].default_value = 0.45

    noise_grain = nt.nodes.new('ShaderNodeTexNoise')
    noise_grain.inputs['Scale'].default_value = 7.5
    noise_grain.inputs['Detail'].default_value = 12.0
    noise_grain.inputs['Roughness'].default_value = 0.80

    noise_fine = nt.nodes.new('ShaderNodeTexNoise')
    noise_fine.inputs['Scale'].default_value = 26.0
    noise_fine.inputs['Detail'].default_value = 10.0
    noise_fine.inputs['Roughness'].default_value = 0.78

    mix1 = nt.nodes.new('ShaderNodeMix')
    mix1.data_type = 'FLOAT'
    mix1.inputs['Factor'].default_value = 0.48

    mix2 = nt.nodes.new('ShaderNodeMix')
    mix2.data_type = 'FLOAT'
    mix2.inputs['Factor'].default_value = 0.30

    ramp_col = nt.nodes.new('ShaderNodeValToRGB')
    ramp_col.color_ramp.elements[0].position = 0.28
    ramp_col.color_ramp.elements[0].color = (base_rgb[0] * 0.46, base_rgb[1] * 0.46, base_rgb[2] * 0.44, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.74
    ramp_col.color_ramp.elements[1].color = (base_rgb[0] * 1.28, base_rgb[1] * 1.28, base_rgb[2] * 1.25, 1.0)

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.62
    bump.inputs['Distance'].default_value = 1.6

    nt.links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], noise_macro.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], noise_grain.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], noise_fine.inputs['Vector'])

    nt.links.new(noise_macro.outputs['Fac'], mix1.inputs['A'])
    nt.links.new(noise_grain.outputs['Fac'], mix1.inputs['B'])
    nt.links.new(mix1.outputs['Result'], mix2.inputs['A'])
    nt.links.new(noise_fine.outputs['Fac'], mix2.inputs['B'])

    nt.links.new(mix2.outputs['Result'], ramp_col.inputs['Fac'])
    nt.links.new(ramp_col.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(mix2.outputs['Result'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def make_deck_material(name='Mat_ConcreteDeck', base_rgb=(0.45, 0.48, 0.47), roughness=0.58):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*base_rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.25
    return mat


def hash_noise3(x, y, z):
    v1 = np.sin(0.036 * x + 0.025 * y + 0.041 * z) * np.cos(0.023 * x - 0.034 * y + 0.029 * z)
    v2 = np.abs(np.sin(0.078 * x - 0.064 * y + 0.089 * z + 0.9)) - 0.5
    v3 = np.cos(0.155 * x + 0.138 * y - 0.168 * z + 2.1)
    return 0.52 * v1 + 0.32 * v2 + 0.16 * v3


def bench_top_z(y):
    """Consistent top terrace elevation Z(y) used by both Cutter_NorthFlank and Bench_NaturalRock."""
    if y <= 185.0:
        return -2.0
    t = min(1.0, (y - 185.0) / 85.0)
    # Natural two-step rocky shoulder drop toward outer left flank so far view isn't ruler-straight!
    return -2.0 - 19.0 * (t ** 1.35)


def build_cutter_north_flank(collection):
    """
    Clean North (+Y) upper flank quarry cut:
      - Preserves the entire South (-Y) thick overhanging shoulder (Y <= 26 m) untouched.
      - Obliquely shears the cave brow backward across Y=26..160 m to X ~ 95..125 m.
      - Cuts ALL the way through the back of MotherRock (X = -460 m) for Y > 170 m above Z ~ 42 m
        so NO floating detached roof shard hangs in the upper-left sky of approach-near!
      - Bottom of cut follows bench_top_z(y) so the outer left bench drops naturally in approach-far!
    """
    ny, nz = 48, 36
    ys = np.linspace(24.0, 380.0, ny)

    def x_rim_fn(y, z):
        if y <= 26.0:
            return 450.0
        y_pts = [26.0, 48.0, 82.0, 125.0, 162.0, 192.0, 208.0, 380.0]
        x_pts = [355.0, 268.0, 185.0, 128.0, 106.0, 84.0, -465.0, -465.0]
        xb = float(np.interp(y, y_pts, x_pts))

        if y > 68.0 and z > 72.0:
            t_y = min(1.0, (y - 68.0) / 68.0)
            t_z = min(1.0, (z - 72.0) / 68.0)
            xb -= 62.0 * t_y * t_z
        # Cut all the way past rock00's back (-432 m) for Y > 135, Z > 52 (and Y > 152, Z > 34)
        # so NO detached upper-left roof corner hangs behind the top-left HUD tab!
        if y > 132.0 and z > 48.0:
            t_y = min(1.0, (y - 132.0) / 28.0)
            t_z = min(1.0, (z - 48.0) / 24.0)
            xb -= 600.0 * t_y * t_z
        if y > 152.0 and z > 32.0:
            t_y = min(1.0, (y - 152.0) / 32.0)
            t_z = min(1.0, (z - 32.0) / 24.0)
            xb -= 600.0 * t_y * t_z

        if 35.0 < y < 204.0 and xb > -380.0:
            xb += 9.0 * float(hash_noise3(xb, y, z))
        return max(-465.0, xb)

    bm = bmesh.new()
    front_grid, back_grid = [], []
    for y in ys:
        z_lo = bench_top_z(y) - 0.3
        zs = np.linspace(z_lo, 295.0, nz)
        f_row, b_row = [], []
        for z in zs:
            xr = x_rim_fn(y, z)
            f_row.append(bm.verts.new((460.0, y, z)))
            b_row.append(bm.verts.new((xr, y, z)))
        front_grid.append(f_row)
        back_grid.append(b_row)

    for iy in range(ny - 1):
        for iz in range(nz - 1):
            bm.faces.new((back_grid[iy][iz], back_grid[iy][iz + 1], back_grid[iy + 1][iz + 1], back_grid[iy + 1][iz]))
            bm.faces.new((front_grid[iy][iz], front_grid[iy + 1][iz], front_grid[iy + 1][iz + 1], front_grid[iy][iz + 1]))
    for iz in range(nz - 1):
        bm.faces.new((back_grid[0][iz], front_grid[0][iz], front_grid[0][iz + 1], back_grid[0][iz + 1]))
        bm.faces.new((back_grid[-1][iz], back_grid[-1][iz + 1], front_grid[-1][iz + 1], front_grid[-1][iz]))
    for iy in range(ny - 1):
        bm.faces.new((back_grid[iy][0], back_grid[iy + 1][0], front_grid[iy + 1][0], front_grid[iy][0]))
        bm.faces.new((back_grid[iy][-1], front_grid[iy][-1], front_grid[iy + 1][-1], back_grid[iy + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Cutter_NorthFlank')
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new('Cutter_NorthFlank', me)
    collection.objects.link(obj)
    return obj


def build_cutter_approach_trough(collection):
    """
    1. Cutter_InnerTrough: Deep shadowed approach drop directly in front of the EXPOSED stretch of 009 deck
       (Y in [46..95], X in [138.8..360]), dropping steeply down to Z=-34 m so the exposed artificial deck lip
       hangs crisply over dark shadow!
    2. Cutter_OuterForeClear: Carves ALL old featureless ramp in front of X = 175 m (for Y > 92 m, Z in [-65..+12])
       so NOTHING of old rock00 pokes through the left side of our unified sculpted Bench_NaturalRock!
    """
    bm = bmesh.new()
    nx, ny = 22, 20
    xs = np.linspace(138.8, 340.0, nx)
    ys = np.linspace(48.0, 95.5, ny)
    top_g, bot_g = [], []
    for x in xs:
        tr, br = [], []
        for y in ys:
            # Full drop across the entire exposed 009 front edge (Y in [58..95]) so no rock wedge hides the deck fascia!
            ty = min(1.0, max(0.0, (y - 48.0) / 10.0))
            zb_trough = -26.0 - 22.0 * min(1.0, (x - 138.8) / 80.0)
            zb = -5.5 * (1.0 - ty) + zb_trough * ty + 2.5 * float(hash_noise3(x, y, zb_trough))
            tr.append(bm.verts.new((x, y, 12.0)))
            br.append(bm.verts.new((x, y, zb)))
        top_g.append(tr)
        bot_g.append(br)

    for ix in range(nx - 1):
        for iy in range(ny - 1):
            bm.faces.new((top_g[ix][iy], top_g[ix + 1][iy], top_g[ix + 1][iy + 1], top_g[ix][iy + 1]))
            bm.faces.new((bot_g[ix][iy], bot_g[ix][iy + 1], bot_g[ix + 1][iy + 1], bot_g[ix + 1][iy]))
    for iy in range(ny - 1):
        bm.faces.new((bot_g[0][iy], top_g[0][iy], top_g[0][iy + 1], bot_g[0][iy + 1]))
        bm.faces.new((bot_g[-1][iy], bot_g[-1][iy + 1], top_g[-1][iy + 1], top_g[-1][iy]))
    for ix in range(nx - 1):
        bm.faces.new((bot_g[ix][0], bot_g[ix + 1][0], top_g[ix + 1][0], top_g[ix][0]))
        bm.faces.new((bot_g[ix][-1], top_g[ix][-1], top_g[ix + 1][-1], bot_g[ix + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me1 = bpy.data.meshes.new('Cutter_InnerTrough')
    bm.to_mesh(me1)
    bm.free()
    obj1 = bpy.data.objects.new('Cutter_InnerTrough', me1)
    collection.objects.link(obj1)

    # Outer foreground clearance: cut cleanly back to X=172 m for Z > -66 m, then return naturally into lower hull!
    bm2 = bmesh.new()
    ny2, nz2 = 24, 24
    ys2 = np.linspace(92.0, 380.0, ny2)
    zs2 = np.linspace(-145.0, 12.0, nz2)
    fg, bg = [], []
    for y in ys2:
        fr, br = [], []
        for z in zs2:
            if z > -50.0:
                xb = 172.0
            elif z > -68.0:
                s = (-50.0 - z) / 18.0
                xb = 172.0 - 20.0 * s  # recessed undercut back to X=152 m
            else:
                s = (-68.0 - z) / 77.0
                xb = 152.0 + 165.0 * (s ** 0.85)  # returns smoothly into lower asteroid belly
            xb += 8.0 * float(hash_noise3(xb, y, z))
            fr.append(bm2.verts.new((430.0, y, z)))
            br.append(bm2.verts.new((xb, y, z)))
        fg.append(fr)
        bg.append(br)

    for iy in range(ny2 - 1):
        for iz in range(nz2 - 1):
            bm2.faces.new((bg[iy][iz], bg[iy][iz + 1], bg[iy + 1][iz + 1], bg[iy + 1][iz]))
            bm2.faces.new((fg[iy][iz], fg[iy + 1][iz], fg[iy + 1][iz + 1], fg[iy][iz + 1]))
    for iz in range(nz2 - 1):
        bm2.faces.new((bg[0][iz], fg[0][iz], fg[0][iz + 1], bg[0][iz + 1]))
        bm2.faces.new((bg[-1][iz], bg[-1][iz + 1], fg[-1][iz + 1], fg[-1][iz]))
    for iy in range(ny2 - 1):
        bm2.faces.new((bg[iy][0], bg[iy + 1][0], fg[iy + 1][0], fg[iy][0]))
        bm2.faces.new((bg[iy][-1], fg[iy][-1], fg[iy + 1][-1], bg[iy + 1][-1]))

    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    me2 = bpy.data.meshes.new('Cutter_OuterForeClear')
    bm2.to_mesh(me2)
    bm2.free()
    obj2 = bpy.data.objects.new('Cutter_OuterForeClear', me2)
    collection.objects.link(obj2)
    return obj1, obj2


def build_natural_rock_bench(collection, mat):
    """
    Build ONE unified, massive, boldly faceted natural rock bench ("有厚度的天然岩台") spanning Y = +94 .. +288 m:
      - No old rock00 slab poking through behind it!
      - Sharp, crisp, flat-topped quarried terrace (Z ~ -2.0 m across Y=94..185 m) carrying & embedding the outer half
        of 009 North apron (Y=94..139 m) with a subtle natural fractured collar right in front of 009's embedded edge.
      - Outer shoulder (Y=185..288 m) steps down naturally (bench_top_z) into a craggy asteroid promontory!
      - Bold ~46-52 m thick angular faceted cliff wall (Z=-2 down to Z=-50..-54 m) with vertical rock cleavage ribs
        and a crisp dark shadowed lower undercut (X retreating 50 m under the bench!) so thickness is unmistakable!
    """
    bm = bmesh.new()
    nu = 28
    us = np.linspace(0.0, 1.0, nu)
    n_sec = 20

    rings = []
    for iu, u in enumerate(us):
        y_base = 94.0 + u * 194.0  # 94 -> 288 m (extends cleanly to outer left silhouette!)

        # Bold faceted promontory plan outline (angular rocky buttresses along Y, NOT an oval bean!)
        x_front = 232.0 + 12.0 * math.cos(u * math.pi * 2.2) - 24.0 * (u ** 2.0)
        if u < 0.08:
            x_front -= (0.08 - u) / 0.08 * 14.0  # crisp stepped corner at inner cheek Y=94

        z_top = bench_top_z(y_base)
        z_bot = -50.0 - 4.0 * math.sin(u * math.pi) + 10.0 * (u ** 1.9)
        x_back = 70.0

        ring = []
        for iv in range(n_sec):
            t = iv / n_sec
            if t < 0.30:
                s = t / 0.30
                x = x_back + s * (x_front - x_back)
                if y_base <= 140.0 and x <= 139.2:
                    z = -2.22  # flat seat cleanly under 009 deck
                else:
                    lip = 0.0
                    if 140.0 < x < 168.0 and 95.0 < y_base < 156.0:
                        # Subtle fractured rock lip clamping 009's embedded outer front edge
                        lip = 2.0 * math.sin(math.pi * (x - 140.0) / 28.0) * math.sin(math.pi * (y_base - 95.0) / 61.0)
                    z = z_top + lip + 1.6 * float(hash_noise3(x, y_base, 0.0)) * min(1.0, max(0.0, (x - 138.0) / 22.0))
            elif t < 0.65:
                s = (t - 0.30) / 0.35
                z = z_top + s * (z_bot - z_top)
                # Keep upper cliff rim crisp (small overhang near top, receding sharply at bottom into shadow!)
                rim_profile = 4.0 * (1.0 - s) - 9.0 * (s ** 2.2)
                crag = 12.0 * float(hash_noise3(x_front * 0.82, y_base * 0.90, z * 1.10))
                x = x_front + rim_profile + crag
            elif t < 0.83:
                s = (t - 0.65) / 0.18
                x = x_front - 8.0 - s * 58.0 + 6.0 * float(hash_noise3(x_front, y_base, z_bot))
                z = z_bot - s * 12.0 + 3.0 * float(hash_noise3(x, y_base, z_bot))
            else:
                s = (t - 0.83) / 0.17
                x = (x_front - 66.0) * (1.0 - s) + x_back * s
                z = (z_bot - 12.0) * (1.0 - s) + z_top * s

            y = y_base
            if iu == 0 and x > 140.0 and z < -4.0:
                y += 3.5 * float(hash_noise3(x, 94.0, z))
            elif iu == nu - 1:
                y += 8.0 * float(hash_noise3(x, 288.0, z))

            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for iu in range(nu - 1):
        for iv in range(n_sec):
            iv2 = (iv + 1) % n_sec
            bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv2], rings[iu][iv2]))

    for end_ring, flip in [(rings[0], True), (rings[-1], False)]:
        ctr = sum((v.co for v in end_ring), Vector((0, 0, 0))) / len(end_ring)
        if flip:
            ctr.y -= 2.5
        else:
            ctr.y += 6.0
        cv = bm.verts.new(ctr)
        for iv in range(n_sec):
            iv2 = (iv + 1) % n_sec
            if flip:
                bm.faces.new((end_ring[iv2], end_ring[iv], cv))
            else:
                bm.faces.new((end_ring[iv], end_ring[iv2], cv))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Bench_NaturalRock')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new('Bench_NaturalRock', me)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_exposed_deck_fascia(collection, mat_deck_top, mat_deck_dark):
    """
    Unmistakable artificial industrial deck edge along the EXPOSED stretch of 009 North deck (Y in [60..94.5 m]):
      - Crisp sunlit light-concrete deck edge beam (Z=-2.0..-4.2, X=122..139.2)
      - Bold dark cantilevered structural steel underside apron & 3 vertical steel piers (Z=-4.2..-11.5)
        so at 1:1 720p (~95 px wide) you immediately see the straight man-made deck beam + dark shadow underneath
        terminating squarely into the natural rock bench cheek at Y = +94 m!
    """
    bm1 = bmesh.new()
    # Bright crisp straight deck front edge beam: X=[120, 139.5], Y=[60.0, 94.8], Z=[-4.8, -1.75]
    bmesh.ops.create_cube(bm1, size=1.0, matrix=Matrix.Translation((129.75, 77.4, -3.275)) @ Matrix.Diagonal((19.5, 34.8, 3.05, 1.0)))
    # Crisp raised curb along the exposed front lip (X=[137.4, 139.5], Z=[-1.75, -0.95])
    bmesh.ops.create_cube(bm1, size=1.0, matrix=Matrix.Translation((138.45, 77.4, -1.35)) @ Matrix.Diagonal((2.1, 34.4, 0.80, 1.0)))
    me1 = bpy.data.meshes.new('Deck009_ExposedTop')
    bm1.to_mesh(me1)
    bm1.free()
    obj1 = bpy.data.objects.new('Deck009_ExposedTop', me1)
    collection.objects.link(obj1)
    obj1.data.materials.append(mat_deck_top)

    bm2 = bmesh.new()
    # Bold dark recessed structural steel under-girder & shadow cavity beneath the exposed slab (Z=-4.8..-11.2)
    bmesh.ops.create_cube(bm2, size=1.0, matrix=Matrix.Translation((129.0, 77.2, -8.0)) @ Matrix.Diagonal((15.0, 34.2, 6.4, 1.0)))
    # Three crisp vertical structural steel support piers stepping down cleanly into the approach trough
    for y_rib in (64.5, 77.0, 89.5):
        bmesh.ops.create_cube(bm2, size=1.0, matrix=Matrix.Translation((136.8, y_rib, -11.5)) @ Matrix.Diagonal((4.6, 2.8, 13.5, 1.0)))
    me2 = bpy.data.meshes.new('Deck009_ExposedUnder')
    bm2.to_mesh(me2)
    bm2.free()
    obj2 = bpy.data.objects.new('Deck009_ExposedUnder', me2)
    collection.objects.link(obj2)
    obj2.data.materials.append(mat_deck_dark)
    return obj1, obj2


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
    bg.inputs['Color'].default_value = (0.009, 0.010, 0.011, 1.0)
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


def dilate_mask(m, r=1):
    out = m.copy()
    for _ in range(r):
        d = out.copy()
        d[1:] |= out[:-1]
        d[:-1] |= out[1:]
        d[:, 1:] |= out[:, :-1]
        d[:, :-1] |= out[:, 1:]
        out = d
    return out


def build_kestrel_and_hud_mask(real_u8, nm):
    H, W, _ = real_u8.shape
    R = real_u8[..., 0].astype(int)
    B = real_u8[..., 2].astype(int)
    yy, xx = np.mgrid[0:H, 0:W]

    kestrel = np.zeros((H, W), dtype=bool)
    if nm == 'approach-far':
        in_box = (xx >= 465) & (xx <= 800) & (yy >= 248) & (yy <= 495)
        cool = in_box & ((B - R) >= 6)
        for y in range(248, 495):
            xs_row = np.nonzero(cool[y])[0]
            if len(xs_row) >= 4:
                kestrel[y, xs_row[0]:xs_row[-1] + 1] = True
        kestrel |= (xx >= 618) & (xx <= 658) & (yy >= 226) & (yy <= 252) & ((B - R) >= 4)
    else:
        in_box = (xx >= 485) & (xx <= 838) & (yy >= 246) & (yy <= 490)
        cool = in_box & ((B - R) >= 6)
        for y in range(246, 490):
            xs_row = np.nonzero(cool[y])[0]
            if len(xs_row) >= 4:
                kestrel[y, xs_row[0]:xs_row[-1] + 1] = True
        kestrel |= (xx >= 634) & (xx <= 668) & (yy >= 230) & (yy <= 252) & ((B - R) >= 3)

    kestrel = dilate_mask(kestrel, 1)

    hud = np.zeros((H, W), dtype=bool)
    hud[15:48, 20:290] = True
    hud[15:48, 956:1260] = True
    hud[616:696, 456:824] = True
    return kestrel, hud


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    col = scene.collection

    S = G.scene()
    C = G.cameras()

    mat_rock = make_rock_material('Mat_AsteroidRock', base_rgb=(0.245, 0.253, 0.232), roughness=0.92)
    mat_deck_top = make_deck_material('Mat_DeckTop', base_rgb=(0.48, 0.51, 0.50), roughness=0.55)
    mat_deck_dark = make_deck_material('Mat_DeckUnder', base_rgb=(0.06, 0.07, 0.08), roughness=0.72)
    mat_equip = make_deck_material('Mat_EquipOcc', base_rgb=(0.20, 0.20, 0.20), roughness=0.80)

    obj_rock = tris_to_blender_obj('MotherRock', S['foundation574/rock00'], col, mat=mat_rock, smooth=False)
    obj_nw = tris_to_blender_obj('NorthWall624', S['north-wall624'], col, mat=mat_rock, smooth=False)
    obj_005 = tris_to_blender_obj('Rock005', S['005'], col, mat=mat_rock, smooth=False)
    obj_007 = tris_to_blender_obj('Rock007', S['007'], col, mat=mat_rock, smooth=False)
    obj_019 = tris_to_blender_obj('Boulder019', S['019'], col, mat=mat_rock, smooth=True)

    equip_keys = ['000', '001', '002', '003', '004', '008', '009', '010', '011', '012',
                  'berth', 'pad577/baseN', 'pad577/baseS', 'reuse00', 'reuse01', 'reuse02', 'reuse03', 'reuse04', 'reuse05']
    for k in equip_keys:
        if k in S:
            tris_to_blender_obj(f'Eq_{k}', S[k], col, mat=mat_equip, smooth=False)

    cam_far = setup_camera('Cam_Far', C['approach-far'], col)
    cam_near = setup_camera('Cam_Near', C['approach-near'], col)
    setup_lighting(col)
    configure_cycles(scene, samples=48)

    cutter_flank = build_cutter_north_flank(col)
    cutter_trough, cutter_outer = build_cutter_approach_trough(col)

    print('Applying North Flank quarry cut to MotherRock, NorthWall624, Rock005, Rock007...')
    apply_boolean_diff(obj_rock, cutter_flank)
    apply_boolean_diff(obj_rock, cutter_trough)
    apply_boolean_diff(obj_rock, cutter_outer)
    apply_boolean_diff(obj_nw, cutter_flank)
    apply_boolean_diff(obj_005, cutter_flank)
    apply_boolean_diff(obj_007, cutter_flank)

    for c_ob in (cutter_flank, cutter_trough, cutter_outer):
        c_ob.hide_render = True
        c_ob.hide_viewport = True

    obj_bench = build_natural_rock_bench(col, mat_rock)
    obj_deck_top, obj_deck_under = build_exposed_deck_fascia(col, mat_deck_top, mat_deck_dark)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    def obj_to_tris(obj):
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        verts = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
        tris = np.array([[lt.vertices[0], lt.vertices[1], lt.vertices[2]] for lt in me.loop_triangles], dtype=np.int32)
        ev.to_mesh_clear()
        return verts[tris] if len(tris) else np.zeros((0, 3, 3))

    mod_tris = {
        'rock_mod': obj_to_tris(obj_rock),
        'nw_mod': obj_to_tris(obj_nw),
        'r005_mod': obj_to_tris(obj_005),
        'r007_mod': obj_to_tris(obj_007),
        'bench': obj_to_tris(obj_bench),
        'deck_top': obj_to_tris(obj_deck_top),
        'deck_under': obj_to_tris(obj_deck_under),
    }
    np.savez_compressed(os.path.join(WORK, 'modified_geom.npz'), **mod_tris)
    print('Saved modified_geom.npz:', {k: len(v) for k, v in mod_tris.items()})

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'flank_quarry.blend'))

    for nm, cam_ob in [('approach-far', cam_far), ('approach-near', cam_near)]:
        raw_path = os.path.join(OUT_DIR, f'cycles_{nm}.png')
        print(f'Rendering Cycles {nm}...')
        cyc_rgba = render_rgba(scene, cam_ob, raw_path)

        real_u8 = load_png_u8(C[nm]['image'])
        real_lin = (real_u8.astype(np.float64) / 255.0) ** 2.2
        b_orig = np.load(os.path.join(WORK, f'buf_{nm}.npz'))
        oid_orig = b_orig['oid']
        depth_orig = b_orig['depth']
        names_orig = json.loads(str(b_orig['names']))

        replaced = ('foundation574/rock00', 'north-wall624', '005', '007')
        mod_keys = ('rock_mod', 'nw_mod', 'r005_mod', 'r007_mod', 'bench', 'deck_top', 'deck_under')
        # Exclude distant belt_* asteroids from mod_objs so carving open the foreground mother rock
        # opens cleanly to deep black space (instead of masking through hidden distant belt silhouettes)!
        kept_site_keys = [k for k in names_orig if (k not in replaced) and (not k.startswith('belt_'))]
        mod_objs = [mod_tris[k] for k in mod_keys] + [S[k] for k in kept_site_keys]
        depth_new, oid_new, _ = G.raster(C[nm], mod_objs, ss=1)

        cyc_rgb = cyc_rgba[..., :3].astype(np.float64)
        cyc_alpha = cyc_rgba[..., 3].astype(np.float64)
        cyc_lin = np.clip(cyc_rgb, 0.0, 1.0) ** 2.2

        rk_orig_id = names_orig.index('foundation574/rock00')
        kestrel_m, hud_m = build_kestrel_and_hud_mask(real_u8, nm)

        d_safe_new = np.where(oid_new >= 0, depth_new, 0.0)
        d_safe_orig = np.where(oid_orig >= 0, depth_orig, 0.0)
        same_d = (oid_orig >= 0) & (oid_new >= 0) & (np.abs(d_safe_new - d_safe_orig) < 2.0)

        if nm == 'approach-far':
            cal_mask = (oid_orig == rk_orig_id) & (oid_new == 0) & same_d & (~kestrel_m) & (~hud_m) & (np.arange(1280)[None, :] > 780) & (np.arange(720)[:, None] < 240)
        else:
            cal_mask = (oid_orig == rk_orig_id) & (oid_new == 0) & same_d & (~kestrel_m) & (~hud_m) & (np.arange(1280)[None, :] > 860) & (np.arange(720)[:, None] > 300) & (np.arange(720)[:, None] < 600)

        cal_real = np.median(real_lin[cal_mask], axis=0)
        cal_cyc = np.maximum(np.median(cyc_lin[cal_mask], axis=0), 1e-4)
        gain = cal_real / cal_cyc
        print(f'[{nm}] calibration px={int(cal_mask.sum())} gain={gain.round(3).tolist()}')

        cyc_matched_lin = np.clip(cyc_lin * gain[None, None, :], 0.0, 1.0) * cyc_alpha[..., None]

        orig_is_editable = np.isin(oid_orig, [names_orig.index(k) for k in replaced])
        new_is_editable = np.isin(oid_new, [0, 1, 2, 3, 4, 5, 6]) | (oid_new < 0)

        depth_diff = np.where((oid_orig >= 0) & (oid_new >= 0), np.abs(d_safe_new - d_safe_orig), 999.0)

        carved_to_space = orig_is_editable & (oid_new < 0)
        carved_to_space_clean = dilate_mask(carved_to_space, 2) & (oid_new < 0)

        changed = (
            np.isin(oid_new, [4, 5, 6])
            | carved_to_space_clean
            | (orig_is_editable & new_is_editable & (depth_diff > 1.8))
        )

        equip_orig_ids = [names_orig.index(k) for k in equip_keys if k in names_orig]
        orig_is_equip = np.isin(oid_orig, equip_orig_ids)
        new_closer = (oid_new >= 0) & (d_safe_new < (d_safe_orig - 0.5))
        changed = np.where(orig_is_equip & (~new_closer) & (~np.isin(oid_new, [5, 6])), False, changed)
        changed &= (~kestrel_m) & (~hud_m)

        # Smooth 18px blend feather ONLY on lower rock-to-rock transition (below the bench undercut, y > 380 in near)
        # so the sculpted rock merges invisibly into the untouched real UE5 asteroid hull below!
        blend_w = changed.astype(np.float64)
        if nm == 'approach-near':
            # Simple separable box blur on rock-to-rock seam below y=370 (keep hard crisp edges above y=370 and on bench/space!)
            lower_seam = np.zeros_like(blend_w)
            lower_seam[370:, :] = blend_w[370:, :]
            # Box blur 15px vertically & horizontally on lower rock region where both orig & new are rock00
            k_rad = 14
            pad = np.pad(lower_seam, ((k_rad, k_rad), (k_rad, k_rad)), mode='edge')
            cs = np.cumsum(pad, axis=0)
            blur_v = (cs[2 * k_rad:] - cs[:-2 * k_rad]) / (2 * k_rad)
            # Align shape to (H, W+2*k_rad)
            blur_v = blur_v[:720]
            cs2 = np.cumsum(blur_v, axis=1)
            blur_hv = (cs2[:, 2 * k_rad:] - cs2[:, :-2 * k_rad]) / (2 * k_rad)
            blur_hv = blur_hv[:, :1280]
            rock_to_rock_lower = (np.arange(720)[:, None] >= 385) & (oid_orig == rk_orig_id) & (oid_new == 0) & (~kestrel_m) & (~hud_m)
            blend_w = np.where(rock_to_rock_lower, np.clip(blur_hv, 0.0, 1.0), blend_w)

        comp_lin = cyc_matched_lin * blend_w[..., None] + real_lin * (1.0 - blend_w[..., None])
        comp_lin = np.where((carved_to_space_clean & (~kestrel_m) & (~hud_m))[..., None], 0.0, comp_lin)
        comp_u8 = np.clip(np.round((np.clip(comp_lin, 0.0, 1.0) ** (1.0 / 2.2)) * 255.0), 0, 255).astype(np.uint8)

        out_path = os.path.join(OUT_DIR, f'design_{nm}_720.png')
        save_png_u8(comp_u8, out_path)
        print(f'[{nm}] saved {out_path} (changedPx={int(changed.sum())})')


if __name__ == '__main__':
    main()

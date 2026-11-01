# ART-WORLD-03 P1 material sample (Claude): Blender stage (background, CPU only; launched through freight-art-v132/run_bl.ps1).
#   neutral   builds the 1:1 material diorama (regolith ground, 70 deg cut-rock face with a bench road, 37 deg dump face with a gravel top,
#             haul road strip, tailings pond patch, R / G / B mask strips, 2 m banded scale pole) under neutral light, renders the overview
#             renders/neutral.png and the eye-height close-up renders/neutral_close.png, and writes the editable sample blend (scene data
#             only, texture paths relative: //../textures/)
#   p0        opens the frozen staging-p0/source/W03_P0.blend read-only (never saved), renders the fixed P0 cameras A_approach_1st and
#             B_landing_1st under the MAIN257 19 deg sun: flat P0 preview colours, then the sample materials on the same geometry
#             (regolith, pit rock, dump rock on the dump faces, compacted-regolith haul road on the proposed W03 meshes' VHaulRoad slots)
# Maps: BaseColor sRGB, Normal DirectX (green flipped here for Blender's OpenGL tangent space), ORM linear (G roughness, B metallic;
# R AO is not multiplied into colour - nothing is baked). UVs: the P0 4 m box projection (UV0); the diorama gets the same rule.
# Usage: blender -b [W03_P0.blend] --python w03p1_matsample.py -- neutral|p0 <source dir> <sample dir> <staging-p0 dir> <游戏 root> <samples>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; MODE, SRC, SAMPLE, P0, ROOT, SPP = argv[0], argv[1], argv[2], argv[3], argv[4], int(argv[5])
PAR = json.load(open(os.path.join(SRC, 'material_params.json'), encoding='utf-8')); TEX = os.path.join(SAMPLE, 'textures'); REN = os.path.join(SAMPLE, '..', 'renders')
os.makedirs(REN, exist_ok=True); MAT = PAR['materials']; MASK = PAR['vertexColourMasks']
GRAVEL, POND = (0.1384, 0.1274, 0.1119), (0.0612, 0.0976, 0.107); REL = False


def img(name, srgb):
    p = '//../textures/' + name if REL else os.path.join(TEX, name)        # REL: fresh image blocks hold only the relative path
    im = bpy.data.images.get(name) or bpy.data.images.load(p, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im


def sock(node, ident, out=False):
    return next(s for s in (node.outputs if out else node.inputs) if s.identifier == ident)


class G:
    """small node-graph builder"""

    def __init__(self, mat):
        mat.use_nodes = True; self.t = mat.node_tree; self.n = self.t.nodes; self.l = self.t.links
        for x in list(self.n):
            self.n.remove(x)
        self.out = self.n.new('ShaderNodeOutputMaterial'); self.b = self.n.new('ShaderNodeBsdfPrincipled'); self.l.new(self.b.outputs['BSDF'], self.out.inputs['Surface'])

    def node(self, kind, **kw):
        x = self.n.new(kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def uv(self, scale):
        u = self.node('ShaderNodeUVMap', uv_map='UVMap'); m = self.node('ShaderNodeVectorMath', operation='SCALE'); self.l.new(u.outputs['UV'], m.inputs[0]); m.inputs['Scale'].default_value = scale
        return m.outputs['Vector']

    def tex(self, name, vec, srgb):
        t = self.node('ShaderNodeTexImage'); t.image = img(name, srgb); t.interpolation = 'Linear'; self.l.new(vec, t.inputs['Vector']); return t.outputs['Color']

    def mix(self, fac, a, b):
        m = self.node('ShaderNodeMix', data_type='RGBA', blend_type='MIX')
        for s, v in ((sock(m, 'Factor_Float'), fac), (sock(m, 'A_Color'), a), (sock(m, 'B_Color'), b)):
            if isinstance(v, (int, float)):
                s.default_value = v
            elif isinstance(v, tuple):
                s.default_value = (*v, 1.0) if len(v) == 3 else v
            else:
                self.l.new(v, s)
        return sock(m, 'Result_Color', True)

    def math(self, op, a, b=None):
        m = self.node('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.l.new(v, m.inputs[i])
        return m.outputs[0]

    def dist_fac(self, a, b):
        c = self.node('ShaderNodeCameraData'); r = self.node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); self.l.new(c.outputs['View Distance'], r.inputs['Value'])
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = a, b; return r.outputs['Result']

    def dx_normal(self, col):
        s = self.node('ShaderNodeSeparateColor'); self.l.new(col, s.inputs['Color']); c = self.node('ShaderNodeCombineColor')
        self.l.new(s.outputs['Red'], c.inputs['Red']); self.l.new(self.math('SUBTRACT', 1.0, s.outputs['Green']), c.inputs['Green']); self.l.new(s.outputs['Blue'], c.inputs['Blue'])
        return c.outputs['Color']

    def sep(self, col, ch):
        s = self.node('ShaderNodeSeparateColor'); self.l.new(col, s.inputs['Color']); return s.outputs[ch]


def layer(g, setname, scale, tint, rough_off=0.0, nfar=None):
    """BaseColor / roughness / OpenGL normal colour of one shared set at a tile scale (UV0 units are 4 m)"""
    v = g.uv(scale); bc = g.tex('T_W03_%s_BC.png' % setname, v, True); nm = g.dx_normal(g.tex('T_W03_%s_N.png' % setname, v, False))
    orm = g.tex('T_W03_%s_ORM.png' % setname, v, False)
    tm =g.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); sock(tm, 'Factor_Float').default_value = 1.0; g.l.new(bc, sock(tm, 'A_Color'))
    sock(tm, 'B_Color').default_value = (*(tint or (1.0, 1.0, 1.0)), 1.0)
    return sock(tm, 'Result_Color', True), g.math('ADD', g.sep(orm, 'Green'), rough_off), nm


def finish(g, col, rough, nm, strength):
    nmap = g.node('ShaderNodeNormalMap', uv_map='UVMap'); g.l.new(nm, nmap.inputs['Color'])
    if isinstance(strength, (int, float)):
        nmap.inputs['Strength'].default_value = strength
    else:
        g.l.new(strength, nmap.inputs['Strength'])
    g.l.new(col, g.b.inputs['Base Color']); g.l.new(rough, g.b.inputs['Roughness']); g.b.inputs['Metallic'].default_value = 0.0; g.l.new(nmap.outputs['Normal'], g.b.inputs['Normal'])


def mat_regolith(m):
    g = G(m); P = MAT['MI_W01_MoonRegolith']
    cn, rn, nn = layer(g, 'Regolith', 4.0 / P['tileNearM'], None); cf, rf, nf = layer(g, 'Regolith', 4.0 / P['tileFarM'], None)
    f = g.dist_fac(P['farBlendStartM'], P['farBlendStartM'] + P['farBlendLengthM']); col = g.mix(f, cn, cf); nm = g.mix(f, nn, nf)
    rough = g.math('ADD', g.math('MULTIPLY', rn, g.math('SUBTRACT', 1.0, f)), g.math('MULTIPLY', rf, f))
    tf = g.dist_fac(P['tintBlendStartM'], P['tintBlendEndM']); tint = g.mix(tf, tuple(P['tintNear']), tuple(P['tintFar']))
    tm = g.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); sock(tm, 'Factor_Float').default_value = 1.0; g.l.new(col, sock(tm, 'A_Color')); g.l.new(tint, sock(tm, 'B_Color'))
    mv = P['macroVariation']; bw = g.node('ShaderNodeRGBToBW'); g.l.new(g.tex('T_W03_Regolith_BC.png', g.uv(4.0 / mv['tileM']), True), bw.inputs['Color'])
    mf = g.math('ADD', 1.0 - mv['strength'], g.math('MULTIPLY', bw.outputs['Val'], mv['strength'] / mv['meanLum']))      # lerp(1, lum / meanLum, strength)
    mm = g.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); sock(mm, 'Factor_Float').default_value = 1.0; g.l.new(sock(tm, 'Result_Color', True), sock(mm, 'A_Color')); g.l.new(mf, sock(mm, 'B_Color'))
    s = P['normalStrength']; nf_ = g.dist_fac(s['fadeStartM'], s['fadeEndM']); st = g.math('ADD', s['near'], g.math('MULTIPLY', nf_, s['far'] - s['near']))
    finish(g, sock(mm, 'Result_Color', True), rough, nm, st); return g


def mat_rock(m, key):
    """one-set tiled instance: MinePitRock / DumpRock (Rock) or HaulRoad (Regolith, compacted)"""
    g = G(m); P = MAT[key]; c, r, n = layer(g, P.get('set', 'Rock'), 4.0 / P['tileNearM'], tuple(P['tint']), P.get('roughnessOffset', 0.0))
    s = P['normalStrength']; nf_ = g.dist_fac(s['fadeStartM'], s['fadeEndM']); st = g.math('ADD', s['near'], g.math('MULTIPLY', nf_, s['far'] - s['near']))
    finish(g, c, r, n, st); return g


def mat_flat(m, rgb, rough):
    g = G(m); g.b.inputs['Base Color'].default_value = (*rgb, 1.0); g.b.inputs['Roughness'].default_value = rough; g.b.inputs['Metallic'].default_value = 0.0; return g


def mat_masked(m):
    """terrain layer with the MAIN271 Q3 vertex-colour masks: R rock blend, then B mineral powder, then G dust (independent 0..1)"""
    g = G(m); cr, rr, nr = layer(g, 'Regolith', 1.0, None); ck, rk, nk = layer(g, 'Rock', 1.0, None)
    a = g.node('ShaderNodeVertexColor', layer_name='Col'); R, Gm, B = g.sep(a.outputs['Color'], 'Red'), g.sep(a.outputs['Color'], 'Green'), g.sep(a.outputs['Color'], 'Blue')
    col = g.mix(R, cr, ck); nm = g.mix(R, nr, nk); rough = g.math('ADD', g.math('MULTIPLY', rr, g.math('SUBTRACT', 1.0, R)), g.math('MULTIPLY', rk, R))
    bp, gd = MASK['B_mineralPowder'], MASK['G_dust']
    col = g.mix(g.math('MULTIPLY', B, 0.7), col, tuple(bp['colourLinear'])); rough = g.math('ADD', rough, g.math('MULTIPLY', B, g.math('SUBTRACT', 0.96, rough)))
    col = g.mix(g.math('MULTIPLY', Gm, 0.75), col, tuple(gd['colourLinear'])); rough = g.math('ADD', rough, g.math('MULTIPLY', Gm, g.math('SUBTRACT', 0.97, rough)))
    finish(g, col, rough, nm, g.math('SUBTRACT', 1.0, g.math('MULTIPLY', Gm, 0.6))); return g


def box_uv(me, unit=4.0):
    """P0 rule: per face, dominant normal axis -> the other two world axes / 4 m"""
    uvl = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); V = [v.co for v in me.vertices]
    for p in me.polygons:
        a = max(range(3), key=lambda i: abs(p.normal[i])); i, j = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[a]
        for li in p.loop_indices:
            co = V[me.loops[li].vertex_index]; uvl.data[li].uv = (co[i] / unit, co[j] / unit)


def mesh(name, V, F, mat, coll, col=None):
    import bmesh
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.update(); box_uv(me)
    if col is not None:
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.asarray(col, np.float32).ravel())
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); coll.objects.link(ob); return ob


def grid(x0, x1, y0, y1, z, nx, ny):
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1); V = [(x, y, z) for y in ys for x in xs]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]; return V, F


def prism(profile, y0, y1):
    """extrude a closed x-z profile along y"""
    n = len(profile); V = [(x, y0, z) for x, z in profile] + [(x, y1, z) for x, z in profile]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]; return V, F


def setup_render(sc, w=1600, h=900):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.0
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.render.film_transparent = False


if MODE == 'neutral':
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bdir = os.path.join(SAMPLE, 'source'); os.makedirs(bdir, exist_ok=True); bpath = os.path.join(bdir, 'W03P1_material_sample.blend'); base = os.path.join(bdir, '_w03p1_base.blend')
    bpy.ops.wm.save_as_mainfile(filepath=base, compress=False); REL = True    # '//' now resolves to source/, the same folder as the sample blend
    sc = bpy.context.scene; coll = bpy.data.collections.new('MaterialSample'); sc.collection.children.link(coll)
    M = {k: bpy.data.materials.new(k) for k in ('MI_W01_MoonRegolith', 'MI_W01_MinePitRock', 'MI_W03_DumpRock', 'MI_W03_HaulRoad', 'MI_AGP005B_VGravel', 'MI_AGP005B_VPond', 'W03_MaskDemo', 'ScalePoleYellow', 'ScalePoleBlack')}
    mat_regolith(M['MI_W01_MoonRegolith']); mat_rock(M['MI_W01_MinePitRock'], 'MI_W01_MinePitRock'); mat_rock(M['MI_W03_DumpRock'], 'MI_W03_DumpRock')
    mat_rock(M['MI_W03_HaulRoad'], 'MI_W03_HaulRoad'); mat_flat(M['MI_AGP005B_VGravel'], GRAVEL, 0.96); mat_flat(M['MI_AGP005B_VPond'], POND, 0.2); mat_masked(M['W03_MaskDemo'])
    mat_flat(M['ScalePoleYellow'], (0.7305, 0.3813, 0.013), 0.55); mat_flat(M['ScalePoleBlack'], (0.013, 0.013, 0.013), 0.6)
    V, F = grid(-16, 16, -12, 14, 0.0, 32, 26); mesh('ground_regolith', V, F, M['MI_W01_MoonRegolith'], coll)
    t70 = 1 / math.tan(math.radians(70)); prof = [(4.0, 0.0), (16.0, 0.0), (16.0, 12.0), (4.0 + 12 * t70 + 4.0, 12.0), (4.0 + 6 * t70 + 4.0, 6.0), (4.0 + 6 * t70, 6.0)]
    V, F = prism(prof, 2.0, 12.0); ob = mesh('pitwall_cutrock', V, F, M['MI_W01_MinePitRock'], coll); ob.data.materials.append(M['MI_W03_HaulRoad'])
    for p in ob.data.polygons:
        if abs(p.normal.z) > 0.99 and 5.9 < p.center.z < 6.1:
            p.material_index = 1                                            # the bench = in-pit haul road
    t37 = 1 / math.tan(math.radians(37))
    dp = [(-14.0, 0.0), (-14.0 + 5 * t37, 5.0), (-14.0 + 5 * t37 + 3.0, 5.0), (-14.0 + 10 * t37 + 3.0, 0.0)]
    V, F = prism(dp, 4.0, 11.0); ob = mesh('dump_face', V, F, M['MI_W03_DumpRock'], coll); ob.data.materials.append(M['MI_AGP005B_VGravel'])
    for p in ob.data.polygons:
        if p.normal.z > 0.99:
            p.material_index = 1
    V, F = grid(-16, 16, -6.0, 0.0, 0.01, 8, 2); mesh('haul_road', V, F, M['MI_W03_HaulRoad'], coll)
    V, F = grid(-15, -9, -11, -7.5, 0.012, 2, 2); mesh('tailings_pond', V, F, M['MI_AGP005B_VPond'], coll)
    for k, ch in enumerate((0, 1, 2)):                                     # mask strips: R rock / G dust / B powder, 0 -> 1 along x
        V, F = grid(-4.0, 10.0, -11.5 + 1.4 * k, -10.5 + 1.4 * k, 0.015, 28, 2); col = []
        for x, y, z in V:
            c = [0.0, 0.0, 0.0, 1.0]; c[ch] = (x + 4.0) / 14.0; col.append(c)
        mesh('maskstrip_%s' % 'RGB'[ch], V, F, M['W03_MaskDemo'], coll, col=col)
    for i in range(4):                                                     # 2 m pole, 0.5 m bands, on regolith at the wall corner
        V, F = prism([(-0.06, 0.5 * i), (0.06, 0.5 * i), (0.06, 0.5 * i + 0.5), (-0.06, 0.5 * i + 0.5)], -0.06, 0.06)
        ob = mesh('scale_pole_%d' % i, [(v[0] + 2.6, v[1] + 1.2, v[2]) for v in V], F, M['ScalePoleYellow' if i % 2 == 0 else 'ScalePoleBlack'], coll)
    w = bpy.data.worlds.new('neutral'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35, 0.35, 0.35, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0; sc.world = w
    ld = bpy.data.lights.new('key', 'SUN'); ld.energy = 2.5; ld.angle = math.radians(3); lo = bpy.data.objects.new('key', ld); sc.collection.objects.link(lo)
    lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = Vector((-0.45, -0.55, 0.70)).to_track_quat('Z', 'Y')
    cams = {}
    for cn, loc, tgt in (('CAM_neutral', (-2.0, -30.0, 16.0), (0.0, -1.0, 1.5)), ('CAM_close', (-1.0, -2.5, 1.75), (5.0, 5.0, 1.8))):   # overview / eye-height close-up
        cd = bpy.data.cameras.new(cn); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(55); cd.clip_start = 0.1; cam = bpy.data.objects.new(cn, cd); sc.collection.objects.link(cam)
        cam.location = loc; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y'); cams[cn] = cam
    setup_render(sc)
    for cn, fn in (('CAM_close', 'neutral_close.png'), ('CAM_neutral', 'neutral.png')):
        sc.camera = cams[cn]; sc.render.filepath = os.path.join(REN, fn); bpy.ops.render.render(write_still=True)
    # partial write: scene data only (no window-manager / operator history), uncompressed so the checker can scan the texture paths;
    # the render output path is overwritten in full first so no absolute work path survives behind its terminator
    sc.render.filepath = ' ' * 1023; sc.render.filepath = '//'; sc.camera = cams['CAM_neutral']
    bpy.data.libraries.write(bpath, {sc}, path_remap='NONE', compress=False); os.remove(base); print('W03P1_NEUTRAL_OK', bpath, flush=True)

if MODE == 'p0':
    sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
    import w03_kit as K
    sc = bpy.context.scene; KF = json.load(open(os.path.join(P0, 'data', 'keyframes.json'), encoding='utf-8'))
    Z = np.load(os.path.join(ROOT, K.PINS['ship'][0])); names = [str(n) for n in Z['names']]
    glass = {i for i, n in enumerate(names) if n.split(' ', 1)[-1] in ('CanopyStarboard', 'CanopyWindshield', 'CanopyPort')}
    T = Z['tris'].astype(np.float64)[:, :, [1, 0, 2]] / 100.0; T = T[~np.isin(Z['obj'], list(glass))]; n = len(T)
    me = bpy.data.meshes.new('K01_reference'); me.vertices.add(n * 3); me.vertices.foreach_set('co', T.reshape(-1).astype(np.float32))
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); me.update(calc_edges=True)
    hm = bpy.data.materials.new('K01_reference'); mat_flat(hm, (0.62, 0.6, 0.56), 0.5); me.materials.append(hm); ship = bpy.data.objects.new('K01_reference', me); sc.collection.objects.link(ship)
    setup_render(sc); cur, pro = bpy.data.collections['Current_Installed'], bpy.data.collections['Proposed_W03']; pro.hide_render = False
    for o in ('SM_AGP005B_VistaGround', 'SM_AGP005B_VistaRidges'):
        bpy.data.objects[o].hide_render = True
    ids = ('A_approach_1st', 'B_landing_1st')

    def shoot(tag):
        for f in KF['keyframes']:
            if f['id'] in ids:
                ship.location = Vector(f['shipB']); ship.rotation_euler = (0, 0, -f.get('yawRad', 0.0)); sc.camera = bpy.data.objects['CAM_' + f['id']]
                sc.render.filepath = os.path.join(REN, '%s_%s.png' % (f['id'], tag)); bpy.ops.render.render(write_still=True); print('W03P1_P0', f['id'], tag, flush=True)
    shoot('flat')
    mat_regolith(bpy.data.materials['MI_W01_MoonRegolith']); mat_rock(bpy.data.materials['MI_W01_MinePitRock'], 'MI_W01_MinePitRock')
    dm = bpy.data.materials.new('MI_W03_DumpRock'); mat_rock(dm, 'MI_W03_DumpRock')
    ne = bpy.data.objects['SM_W03_Near_NE'].data; ne.materials.append(dm); rock_i = [m.name for m in ne.materials].index('MI_W01_MinePitRock'); dump_i = len(ne.materials) - 1
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); u = (b - a) / np.linalg.norm(b - a); moved = 0
    for p in ne.polygons:                                                    # dump faces (rock slot inside the dump / ramp area) -> dump rock
        c = np.array([[p.center.x, p.center.y]])
        inr = abs(float((c[0] - a) @ np.array([-u[1], u[0]]))) < R['hw'] + 30 and -5 < float((c[0] - a) @ u) < np.linalg.norm(b - a) + 5
        if p.material_index == rock_i and (K.rrect_sdf(c, K.DUMP['c'], K.DUMP['half'], K.DUMP['corner'])[0] < 15 or inr):
            p.material_index = dump_i; moved += 1
    print('W03P1_DUMPFACES', moved, flush=True)
    hr = bpy.data.materials.new('MI_W03_HaulRoad'); mat_rock(hr, 'MI_W03_HaulRoad'); swapped = 0           # proposed W03 meshes only; installed objects keep VHaulRoad
    for me_ in {o.data for o in pro.all_objects if o.type == 'MESH'}:
        for i, mt in enumerate(me_.materials):
            if mt is not None and mt.name == 'MI_AGP005B_VHaulRoad':
                me_.materials[i] = hr; swapped += 1
    print('W03P1_HAULROAD_SLOTS', swapped, flush=True)
    shoot('sample'); print('W03P1_P0_OK', flush=True)

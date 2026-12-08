# ART-K01-01 (Claude, MAIN406): candidate geometry, shared atlas UV, in-context AO bake and FBX export (Blender 5.2, CPU only).
# Per part (source = SourceData/FBX/batch_013.fbx, read-only, via k1_fbx in float64):
#  - weld equal positions (1e-6 m); an edge is HARD where the two faces' source corner normals differ; panels = faces joined by soft edges.
#  - chamfer only convex hard edges above the part's dihedral / length limits, never an edge within contactGap of any other ship part, never
#    wider than (shortest face dimension at its ends) / 2 - capMargin (one width per part, bmesh bevel, 1 segment, clamp overlap, loop slide):
#    the cut stays inside the original solid edges, the outline, origin, slots and assembly are kept.
#  - normals: original faces keep their source corner normals; each chamfer corner takes the corner normal of the original face across its
#    long edge (harden style, so big faces stay flat and the chamfer rounds the edge); corner patches use their face normal.
#    Written as Blender 5.2 free normals (attribute 'custom_normal', corner domain, float), exported per corner.
#  - UV0 'UVMap' (a per-face 0..1 tile in the source, unused by M_Industrial) becomes one shared atlas for all parts (smart project, average
#    island scale, pack) below a swatch band kept for the backup parts; UV1 'SourceProjection' is carried through the bevel by interpolation.
#  - AO is baked into the atlas with every other ship part as occluder; per-triangle data for the texture composer goes to data/atlas.npz.
#  - each part is exported alone at the origin: FBX 7.4 binary, metres (UnitScaleFactor 100), axis forward -Y / up Z (Lcl Rotation 0,0,180 as
#    the source), corner normals, both UV layers with tangents, slots named and ordered as the source.
# 'roundtrip' exports listed parts UNCHANGED (unwelded, source normals) to check the export convention against the source bytes' values.
# Usage: blender -b --factory-startup --python k1_build.py -- <游戏 root> <source dir> <params json> <out dir> <full|roundtrip>
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, PARAMS, OUT, MODE = argv[:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8'))
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))
PARTS = {p['id']: p for p in MAN['parts']}; IDS = PR['parts']
for d in ('fbx', 'data', 'textures'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SC = bpy.context.scene; bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
def Bv(o): return Vector((o[0] / 100.0, -o[1] / 100.0, o[2] / 100.0))
SRCM = k1_fbx.batch_models(os.path.join(SD, 'FBX', 'batch_013.fbx'), wanted=set(IDS))
LOG = {'mode': MODE, 'attempt': PR.get('attempt'), 'parts': {}}
SLOTMAT = {}
def slot_material(name):                               # exported material names must be exactly the source slot names
    if name not in SLOTMAT:
        m = bpy.data.materials.new(name); m.use_nodes = True; assert m.name == name, m.name; SLOTMAT[name] = m
    return SLOTMAT[name]


def to_bm(mm):
    bm = bmesh.new(); L = {}
    L['uv0'] = bm.loops.layers.uv.new('UVMap'); L['uv1'] = bm.loops.layers.uv.new('SourceProjection')
    L['n'] = tuple(bm.loops.layers.float.new('srcN' + c) for c in 'xyz')
    for k in ('panel', 'origf', 'chamfer', 'cid'): L[k] = bm.faces.layers.int.new(k)
    L['elong'] = bm.edges.layers.int.new('elong')
    vs = [bm.verts.new(tuple(v)) for v in mm['V']]
    C, U0, U1, N = mm['corners'], mm['UV']['UVMap'], mm['UV']['SourceProjection'], mm['N']
    for fi, (s, n) in enumerate(zip(mm['starts'], mm['sizes'])):
        f = bm.faces.new([vs[C[k]] for k in range(s, s + n)]); f.material_index = int(mm['mat'][fi]); f[L['origf']] = fi; f[L['cid']] = -1
        for j, lp in enumerate(f.loops):
            k = s + j; lp[L['uv0']].uv = U0[k]; lp[L['uv1']].uv = U1[k]
            for a in range(3): lp[L['n'][a]] = N[k][a]
    return bm, L


def srcn(lp, L): return Vector((lp[L['n'][0]], lp[L['n'][1]], lp[L['n'][2]]))


def loop_at(f, v):
    for lp in f.loops:
        if lp.vert == v: return lp
    return None


def write_mesh(name, bm, L, slots, normals=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me)
    if normals is None:
        normals = [srcn(lp, L) for f in bm.faces for lp in f.loops]
    for nm in ('srcNx', 'srcNy', 'srcNz', 'panel', 'origf', 'chamfer', 'cid', 'elong', 'strip'):
        if nm in me.attributes: me.attributes.remove(me.attributes[nm])
    a = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', np.asarray([tuple(n.normalized()) for n in normals], np.float32).ravel())
    for s in slots: me.materials.append(slot_material(s))
    me.uv_layers.active = me.uv_layers['UVMap']
    return me


def export_part(obj, path):
    keep = obj.location.copy(); obj.location = (0, 0, 0); bpy.context.view_layer.update()
    for o in bpy.data.objects: o.select_set(o == obj)
    bpy.context.view_layer.objects.active = obj; bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=True,
                             use_triangles=True, use_mesh_edges=False, use_custom_props=False, add_leaf_bones=False, path_mode='STRIP', embed_textures=False,
                             colors_type='NONE', bake_anim=False, use_subsurf=False)
    obj.location = keep


if MODE == 'roundtrip':
    os.makedirs(os.path.join(OUT, 'roundtrip'), exist_ok=True)
    for pid in IDS:
        mm = SRCM[pid]; bm, L = to_bm(mm); me = write_mesh(pid, bm, L, mm['slots']); bm.free()
        o = bpy.data.objects.new(pid, me); SC.collection.objects.link(o); o.location = Bv(PARTS[pid]['origin'])
        export_part(o, os.path.join(OUT, 'roundtrip', pid + '.fbx')); print('K1_ROUNDTRIP', pid, flush=True)
    print('K1_BUILD_OK roundtrip', flush=True); sys.exit(0)

# ---------------------------------------------------------------- whole-ship context (contact tests and AO occluders)
CV, CF, base = [], [], 0
byfbx = {}
for p in MAN['parts']:
    if p.get('fbx') and p.get('slots'): byfbx.setdefault(p['fbx'], []).append(p)
OWN = {}
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        W = mm['V'] + np.array([p['origin'][0], -p['origin'][1], p['origin'][2]]) / 100.0; T = mm['corners'][k1_fbx.triangles(mm)]
        if p['id'] in IDS: OWN[p['id']] = (W, T); continue
        CV.append(W); CF.append(T + base); base += len(W)
CV = np.concatenate(CV); CF = np.concatenate(CF)
ctx_me = bpy.data.meshes.new('CTX'); ctx_me.vertices.add(len(CV)); ctx_me.vertices.foreach_set('co', CV.astype(np.float32).ravel())
ctx_me.loops.add(CF.size); ctx_me.loops.foreach_set('vertex_index', CF.astype(np.int32).ravel())
ctx_me.polygons.add(len(CF)); ctx_me.polygons.foreach_set('loop_start', np.arange(0, CF.size, 3, dtype=np.int32)); ctx_me.update(calc_edges=True)
CTXO = bpy.data.objects.new('CTX', ctx_me); SC.collection.objects.link(CTXO)
cm = bpy.data.materials.new('CTX_occluder'); ctx_me.materials.append(cm)
def bvh_without(pid):
    V = [CV]; F = [CF]; b = len(CV)
    for q, (W, T) in OWN.items():
        if q == pid: continue
        V.append(W); F.append(T + b); b += len(W)
    V = np.concatenate(V); F = np.concatenate(F)
    return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F], all_triangles=True)
LOG['contextTriangles'] = int(len(CF)); print('K1_BUILD context', len(CF), round(time.time() - T0, 1), flush=True)

# ---------------------------------------------------------------- per part: weld, classify, chamfer, normals
OBJ = {}
def relayer(bm):
    """the named custom layers of a (copied) bmesh"""
    return {'uv0': bm.loops.layers.uv['UVMap'], 'uv1': bm.loops.layers.uv['SourceProjection'], 'n': tuple(bm.loops.layers.float['srcN' + c] for c in 'xyz'),
            'panel': bm.faces.layers.int['panel'], 'origf': bm.faces.layers.int['origf'], 'chamfer': bm.faces.layers.int['chamfer'], 'cid': bm.faces.layers.int['cid'],
            'strip': bm.faces.layers.int['strip'], 'elong': bm.edges.layers.int['elong']}
def guarded_push(push, surface=None):
    """apply vertex moves one at a time; undo a move that turns any incident face (normal dot < 0.3 against before) or that would leave the
    original surface outward (signed distance > 0.02 cm against 'surface'). Returns (applied, undone)."""
    done = undone = 0
    for v, m in push.items():
        before = [(f, f.normal.copy()) for f in v.link_faces]; v.co += m; bad = False
        if surface is not None:
            loc, nrm, idx, dist = surface.find_nearest(v.co)
            if loc is not None and (v.co - loc).dot(nrm) > 0.0002: bad = True
        for f, n0 in before:
            f.normal_update()
            if f.calc_area() > 1e-10 and f.normal.dot(n0) < 0.3: bad = True
        if bad:
            v.co -= m
            for f, _ in before: f.normal_update()
            undone += 1
        else: done += 1
    return done, undone
def tri_height(f, v):                                                              # height of triangle f at vertex v over its opposite edge
    opp = next(e for e in f.edges if v not in e.verts); return 2.0 * f.calc_area() / max(opp.calc_length(), 1e-9)
for pid in IDS:
    mm = SRCM[pid]; cfg = PR['chamfer'].get(pid, {'widthCm': 0.0, 'minDihedral': 180, 'minLenCm': 1e9}); w = cfg['widthCm'] / 100.0
    wcfg = PR['widen'].get(pid); origin = Bv(PARTS[pid]['origin'])
    bm, L = to_bm(mm); L['strip'] = bm.faces.layers.int.new('strip'); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bm.normal_update()
    for seq in (bm.verts, bm.edges, bm.faces): seq.index_update(); seq.ensure_lookup_table()
    n0 = {f[L['origf']]: f.normal.copy() for f in bm.faces}                          # source face normals, to tell pre-existing reversed corners
    hard = set()
    for e in bm.edges:
        if len(e.link_faces) != 2: continue
        f1, f2 = e.link_faces
        if any((srcn(loop_at(f1, v), L) - srcn(loop_at(f2, v), L)).length > 1e-3 for v in e.verts): hard.add(e.index)
    parent = list(range(len(bm.faces)))                                            # panels: union over soft edges
    def root(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.index not in hard:
            a, b = root(e.link_faces[0].index), root(e.link_faces[1].index)
            if a != b: parent[a] = b
    for f in bm.faces: f[L['panel']] = root(f.index)
    def slide_cap(e):
        # with loop slide each new vertex moves along the face's other edge at that end; the perpendicular room there is the face's height over
        # e. Half of it is kept in case that edge's far end slides too (no global clamp: Blender's clamp-overlap is global and would shrink all).
        cap = 1e9
        for f in e.link_faces:
            for v in e.verts:
                e2 = next(x for x in f.edges if x is not e and v in x.verts)
                d1 = e.other_vert(v).co - v.co; d2 = e2.other_vert(v).co - v.co
                cap = min(cap, d2.length * math.sin(d1.angle(d2, 0.0)) / 2.0)
        return cap
    bvh = bvh_without(pid); gap = PR['contactGapCm'] / 100.0; capm = PR['capMarginCm'] / 100.0
    # ---- widen the existing edge strips (narrow faces on one side of a hard edge) inside the original edges, no new triangles
    wlog = {'stripFaces': 0, 'moved': 0, 'skipped': {'boundary': 0, 'notCoplanar': 0, 'chain': 0, 'room': 0, 'contact': 0}, 'maxMoveCm': 0.0}
    if wcfg:
        smax = wcfg['stripMaxCm'] / 100.0
        for ei in hard:
            e = bm.edges[ei]
            for f in e.link_faces:
                if 2.0 * f.calc_area() / max(e.calc_length(), 1e-9) < smax: f[L['strip']] = 1
        wlog['stripFaces'] = sum(1 for f in bm.faces if f[L['strip']])
        moves = {}
        for v in bm.verts:
            sf = [f for f in v.link_faces if f[L['strip']]]; pf = [f for f in v.link_faces if not f[L['strip']]]
            if not sf or not pf: continue
            if any(len(e.link_faces) != 2 for e in v.link_edges): wlog['skipped']['boundary'] += 1; continue
            pn = [srcn(loop_at(f, v), L) for f in pf]
            if max(a.angle(b, 0.0) for a in pn for b in pn) > math.radians(PR['coplanarDeg']): wlog['skipped']['notCoplanar'] += 1; continue
            ch = [e for e in v.link_edges if e.index in hard and any(g[L['strip']] for g in e.link_faces) and any(not g[L['strip']] for g in e.link_faces)]
            if len(ch) != 2: wlog['skipped']['chain'] += 1; continue
            d1 = (ch[0].other_vert(v).co - v.co).normalized(); d2 = (v.co - ch[1].other_vert(v).co).normalized()
            if d1.dot(d2) < math.cos(math.radians(30)): wlog['skipped']['chain'] += 1; continue
            npl = sum(pn, Vector((0, 0, 0))).normalized(); d = npl.cross((d1 + d2).normalized()).normalized()
            cs = sum((f.calc_center_median() for f in sf), Vector((0, 0, 0))) / len(sf)
            if d.dot(cs - v.co) > 0: d = -d                                          # away from the strip, inside the panel plane
            room = min(tri_height(f, v) for f in pf) * 0.5 - capm
            delta = min(wcfg['widenCm'] / 100.0, room)
            if delta < PR['minMoveCm'] / 100.0: wlog['skipped']['room'] += 1; continue
            if bvh.find_nearest(origin + v.co + d * delta, gap)[0] is not None or bvh.find_nearest(origin + v.co, gap)[0] is not None: wlog['skipped']['contact'] += 1; continue
            moves[v] = d * delta
        pre_w = {f.index: f.normal.copy() for f in bm.faces}; bvh0 = BVHTree.FromBMesh(bm)          # the surface before any move
        for v, m in moves.items(): v.co += m
        bm.normal_update(); reverted = 0
        for v in [v for v in moves if bvh0.find_nearest(v.co)[3] > 0.0002]: v.co -= moves.pop(v); reverted += 1   # stay on the original surface (<= 0.02 cm)
        bm.normal_update()
        for _ in range(6):                                                           # undo moves around any face the widening would turn
            bad = [f for f in bm.faces if f.calc_area() > 1e-8 and f.normal.dot(pre_w[f.index]) < 0.8]
            back = {v for f in bad for v in f.verts if v in moves}
            if not back: break
            for v in back: v.co -= moves.pop(v); reverted += 1
            bm.normal_update()
        wlog['moved'] = len(moves); wlog['reverted'] = reverted; wlog['maxMoveCm'] = round(max((m.length for m in moves.values()), default=0.0) * 100, 3)
        wlog['turnedFaces'] = sum(1 for f in bm.faces if f.calc_area() > 1e-8 and f.normal.dot(pre_w[f.index]) < 0.8)
    # ---- V seams on real material boundaries (paint / structure / module): soft edges only, never at contacts, openings or folds
    glog = {'edges': 0, 'middleVerts': 0, 'excludedAfterTrial': 0, 'trials': 0, 'skipped': {'hard': 0, 'boundary': 0, 'dihedral': 0, 'length': 0, 'cap': 0, 'contact': 0}}
    gcfg = PR.get('groove', {}).get(pid)
    if gcfg:
        pairs = {frozenset(p) for p in gcfg['slots']}; sn = mm['slots']; wg = gcfg['widthCm'] / 100.0; excl = set(); bm_pre = bm.copy()
        bvh_pre = BVHTree.FromBMesh(bm)
        for trial in range(4):                                                        # cut, look for original faces the cut turns, exclude nearby seams, recut
            if trial:
                bm.free(); bm = bm_pre.copy(); L = relayer(bm)
                for seq in (bm.verts, bm.edges, bm.faces): seq.index_update(); seq.ensure_lookup_table()
                bm.normal_update()
            glog['trials'] = trial + 1; gsel = []; glog['skipped'] = {k: 0 for k in glog['skipped']}
            for e in bm.edges:
                if len(e.link_faces) != 2: continue
                f1, f2 = e.link_faces
                if f1.material_index == f2.material_index or frozenset((sn[f1.material_index], sn[f2.material_index])) not in pairs: continue
                if e.index in hard: glog['skipped']['hard'] += 1; continue
                if any(len(x.link_faces) != 2 for v in e.verts for x in v.link_edges): glog['skipped']['boundary'] += 1; continue
                if math.degrees(f1.normal.angle(f2.normal, 0.0)) > gcfg['maxDihedral']: glog['skipped']['dihedral'] += 1; continue
                if e.calc_length() * 100 < gcfg['minLenCm']: glog['skipped']['length'] += 1; continue
                if slide_cap(e) - capm < wg: glog['skipped']['cap'] += 1; continue
                a, b = e.verts[0].co, e.verts[1].co
                if any(bvh.find_nearest(origin + a.lerp(b, t), gap)[0] is not None for t in (0.0, 0.25, 0.5, 0.75, 1.0)): glog['skipped']['contact'] += 1; continue
                if (tuple(round(c, 5) for c in a), tuple(round(c, 5) for c in b)) in excl: continue
                gsel.append(e)
            segs = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in gsel]
            if not gsel: break
            pren = {f[L['origf']]: f.normal.copy() for f in bm.faces}
            gres = bmesh.ops.bevel(bm, geom=gsel + list({v for e in gsel for v in e.verts}), offset=wg, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES',
                                   clamp_overlap=False, loop_slide=True)
            for f in gres['faces']: f[L['chamfer']] = 3; f[L['origf']] = -1; f[L['cid']] = -1
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')   # planar now, before any push
            bm.normal_update()
            turned = [f for f in bm.faces if f[L['origf']] >= 0 and f.calc_area() > 1e-10 and f.normal.dot(pren[f[L['origf']]]) < 0.9]
            if not turned: break
            tv = [v.co.copy() for f in turned for v in f.verts]; before = len(excl)
            for a, b in segs:
                if any((p - (a + (b - a) * max(0.0, min(1.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-12))))).length < 0.05 for p in tv):
                    excl.add((tuple(round(c, 5) for c in a), tuple(round(c, 5) for c in b)))
            glog['excludedAfterTrial'] = len(excl)
            if len(excl) == before: break
        bm_pre.free()
        if gsel:
            def on_seg(p):                                                              # 0.3 cm: on a concave seam the 2-segment middle sits on its arc
                for a, b in segs:
                    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
                    if (a + ab * t - p).length < 0.003: return True
                return False
            push = {}; paint = sn.index('mat_0239') if 'mat_0239' in sn else -1
            for v in gres['verts']:                                                     # the middle row sinks and leans under the painted plate:
                if not on_seg(v.co) or any(len(x.link_faces) != 2 for x in v.link_edges): continue   # a steep plate edge (thickness) + a ramp
                n = sum((f.normal for f in v.link_faces), Vector((0, 0, 0)))
                if n.length < 1e-9: continue
                n = n.normalized(); side = Vector((0, 0, 0))
                for f in v.link_faces:
                    if f[L['chamfer']] == 3 and f.material_index == paint: side += f.calc_center_median() - v.co
                side -= n * side.dot(n)
                lean = side.normalized() * (gcfg.get('leanCm', 0.0) / 100.0) if side.length > 1e-9 else Vector((0, 0, 0))
                push[v] = -n * (gcfg['depthCm'] / 100.0) + lean
            glog['middleVerts'], glog['pushUndone'] = guarded_push(push, bvh_pre)
        glog['edges'] = len(gsel)
    sel, why = [], {'notConvex': 0, 'dihedral': 0, 'length': 0, 'cap': 0, 'contact': 0}
    for ei in (sorted(hard) if pid in PR['chamfer'] else []):
        e = bm.edges[ei]; f1, f2 = e.link_faces; n1, n2 = f1.normal, f2.normal
        if math.degrees(n1.angle(n2, 0.0)) < cfg['minDihedral']: why['dihedral'] += 1; continue
        if e.calc_length() * 100 < cfg['minLenCm']: why['length'] += 1; continue
        if (f2.calc_center_median() - f1.calc_center_median()).dot(n1) >= 0: why['notConvex'] += 1; continue
        if slide_cap(e) - capm < w: why['cap'] += 1; continue
        a, b = e.verts[0].co, e.verts[1].co
        if any(bvh.find_nearest(origin + a.lerp(b, t), gap)[0] is not None for t in (0.1, 0.3, 0.5, 0.7, 0.9)): why['contact'] += 1; continue
        sel.append(e)
    pairs = {}
    pre = {f[L['origf']]: f.normal.copy() for f in bm.faces}
    res = bmesh.ops.bevel(bm, geom=sel + list({v for e in sel for v in e.verts}), offset=w, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES',
                          clamp_overlap=False, loop_slide=True) if sel else {'faces': []}
    newf = list(res['faces']); cid = 0
    for f in newf:
        f[L['chamfer']] = 1; f[L['origf']] = -1
        if len(f.verts) == 4:                                                        # chamfer quad: its two long, roughly parallel edges
            es = list(f.edges); a = es[0].calc_length() + es[2].calc_length(); b = es[1].calc_length() + es[3].calc_length()
            for e in ((es[0], es[2]) if a >= b else (es[1], es[3])): e[L['elong']] = cid + 1
            f[L['cid']] = cid + 1; cid += 1
    # ---- rub-rail insert (after the chamfers): one cut along the rail face at mid height, a 2-segment groove for the seal; never on faces at the hull
    ilog = {'cutEdges': 0, 'grooveEdges': 0, 'middleVerts': 0}
    icfg = PR.get('insert', {}).get(pid)
    if icfg:
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-7, plane_co=(0, 0, icfg['zM']), plane_no=(0, 0, 1))
        bm.normal_update(); ce = [e for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]; ilog['cutEdges'] = len(ce)
        isel = [e for e in ce if len(e.link_faces) == 2 and all(abs(f.normal.z) < 0.5 and f[L['chamfer']] == 0 for f in e.link_faces)
                and not any(bvh.find_nearest(origin + f.calc_center_median(), gap)[0] is not None for f in e.link_faces)]
        if isel:
            isegs = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in isel]
            ires = bmesh.ops.bevel(bm, geom=isel + list({v for e in isel for v in e.verts}), offset=icfg['halfWidthCm'] / 100.0, offset_type='OFFSET', segments=2,
                                   profile=0.5, affect='EDGES', clamp_overlap=False, loop_slide=True)
            for f in ires['faces']: f[L['chamfer']] = 4; f[L['origf']] = -1; f[L['cid']] = -1
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
            bm.normal_update(); ipush = {}
            for v in ires['verts']:
                if abs(v.co.z - icfg['zM']) > 1e-6: continue
                if not any((a + (b - a) * max(0.0, min(1.0, (v.co - a).dot(b - a) / max((b - a).length_squared, 1e-12))) - v.co).length < 1e-5 for a, b in isegs): continue
                n = sum((f.normal for f in v.link_faces), Vector((0, 0, 0)))
                if n.length > 1e-9: ipush[v] = -n.normalized() * (icfg['depthCm'] / 100.0)
            ilog['grooveEdges'] = len(isel); ilog['middleVerts'], ilog['pushUndone'] = guarded_push(ipush)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.dissolve_degenerate(bm, dist=PR['degenerateCm'] / 100.0, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.normal_update(); normals = []; patch = 0
    flipped = sum(1 for f in bm.faces if f[L['origf']] >= 0 and f.calc_area() > 1e-8 and f.normal.dot(pre[f[L['origf']]]) < 0.5)   # original faces turned by the cut
    def panel_normal(v):                                                         # strip corners: the corner normal of the panel on that side
        pn = [srcn(loop_at(g, v), L) for g in v.link_faces if g[L['origf']] >= 0 and not g[L['strip']]]
        return sum(pn, Vector((0, 0, 0))).normalized() if pn else None
    for f in bm.faces:
        for lp in f.loops:
            if f[L['origf']] >= 0 and f[L['strip']]:
                n = panel_normal(lp.vert); normals.append(n if (n is not None and n.dot(f.normal) > 0.2) else srcn(lp, L)); continue
            if f[L['origf']] >= 0: normals.append(srcn(lp, L)); continue
            acc = Vector((0, 0, 0)); c = f[L['cid']]
            if c > 0:
                for e in lp.vert.link_edges:
                    if e[L['elong']] != c: continue
                    for g in e.link_faces:
                        if g[L['origf']] >= 0: q = loop_at(g, lp.vert); acc += srcn(q, L) if q else g.normal
            if acc.length < 1e-6: acc = f.normal.copy(); patch += 1
            normals.append(acc.normalized())
    k = 0; against = 0                                                               # no face shades against itself unless the source already did
    for f in bm.faces:
        for lp in f.loops:
            if normals[k].dot(f.normal) < 0:
                o = f[L['origf']]
                if o < 0 or normals[k].dot(n0.get(o, f.normal)) >= 0: normals[k] = f.normal.copy()
                else: against += 1
            k += 1
    tris = len(bm.faces); slots = mm['slots']
    me = write_mesh(pid, bm, L, slots, normals)
    # per-triangle data for the texture composer (UE cm world positions, source slot, panel, chamfer flag); UV0 filled after the atlas pass
    fa = {'slot': [f.material_index for f in bm.faces], 'panel': [f[L['panel']] for f in bm.faces], 'chamfer': [max(f[L['chamfer']], 2 * f[L['strip']]) for f in bm.faces],
          'bevel': [f[L['chamfer']] for f in bm.faces]}                                # bevel faces copy the strip flag of the face they cut, so test the chamfer layer itself
    bm.free()
    o = bpy.data.objects.new(pid, me); SC.collection.objects.link(o); o.location = origin; OBJ[pid] = (o, fa)
    LOG['parts'][pid] = {'sourceTris': int((mm['sizes'] - 2).sum()), 'tris': tris, 'hard': len(hard), 'widen': wlog, 'groove': glog, 'insert': ilog, 'chamfered': len(sel), 'skipped': why, 'widthCm': cfg['widthCm'],
                         'chamferFaces': len(newf), 'patchCorners': patch, 'turnedOriginalFaces': flipped, 'cornersAgainstFace': against}
    print('K1_BUILD part', pid, json.dumps(LOG['parts'][pid]), flush=True)
total = sum(r['tris'] for r in LOG['parts'].values()); LOG['triangles'] = total
print('K1_BUILD triangles', total, 'budget', PR['triangleBudget'], flush=True)
if total > PR['triangleBudget']: raise SystemExit('over the triangle budget: %d > %d' % (total, PR['triangleBudget']))

SWATCH = PR.get('swatchFrom')
if not SWATCH:
    # ------------------------------------------------------------ shared atlas on UV0 (all parts at once), swatch band kept free on top
    bpy.context.view_layer.update()
    for o in bpy.data.objects: o.select_set(o.name in OBJ)
    bpy.context.view_layer.objects.active = OBJ[IDS[0]][0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(PR['atlas'].get('angleDeg', 45.0)), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=PR['atlas']['islandMargin'])
    bpy.ops.object.mode_set(mode='OBJECT')
    band = PR['atlas']['swatchBand']
    for pid, (o, fa) in OBJ.items():
        uv = o.data.uv_layers['UVMap']; a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a); a = a.reshape(-1, 2)
        a[:, 1] *= (1.0 - band); uv.data.foreach_set('uv', a.ravel())
    # ------------------------------------------------------------ AO bake into the atlas, whole ship as occluder
    S = PR['atlas']['size']; AO = bpy.data.images.new('K1_AO', S, S, alpha=False, float_buffer=False); AO.colorspace_settings.name = 'Non-Color'
    for m in SLOTMAT.values():
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = AO; m.node_tree.nodes.active = n
    SC.world = SC.world or bpy.data.worlds.new('World'); SC.world.light_settings.distance = PR['ao']['distanceM']
    SC.cycles.samples = PR['ao']['samples']; SC.render.bake.margin = PR['ao']['marginPx']; SC.render.bake.use_clear = True
    for o in bpy.data.objects: o.select_set(o.name in OBJ)
    bpy.context.view_layer.objects.active = OBJ[IDS[0]][0]
    t = time.time(); bpy.ops.object.bake(type='AO', target='IMAGE_TEXTURES', use_clear=True, margin=PR['ao']['marginPx']); LOG['aoBakeSeconds'] = round(time.time() - t, 1)
    AO.filepath_raw = os.path.join(OUT, 'textures', 'ao_bake.png'); AO.file_format = 'PNG'; AO.save()
    print('K1_BUILD ao', LOG['aoBakeSeconds'], flush=True)
else:
    # ------------------------------------------------------------ backup parts reuse the main texture set: each face maps into one flat swatch
    # One texel density for every face (the largest face fills swatchFill of the smallest swatch half-size): a face stretched to fill its swatch
    # would put a 1 cm face at ~35 texels/cm, so the GPU would sample mip 4-5, where the 112 x 44 px swatch blends with its neighbours.
    SWD = json.load(open(SWATCH, encoding='utf-8'))['swatches']; SR = PR['swatchRoles']; LOG['swatchUse'] = {}; FACES = []
    for pid, (o, fa) in OBJ.items():
        me = o.data; bvhp = bvh_without(pid); slots = SRCM[pid]['slots']; use = {}
        for i, p in enumerate(me.polygons):
            c = Vector(p.center); n = Vector(p.normal)
            if PR.get('swatchEdge') and fa['bevel'][i] == 1: role = PR['swatchEdge']       # bevelled rim: edge swatch when one is set, else the coat runs over it
            elif pid in PR.get('sealParts', IDS) and p.area < PR['sealFaceMaxCm2'] / 1e4 and bvhp.find_nearest(o.location + c, PR['sealGapCm'] / 100.0)[0] is not None: role = 'seal'
            else: role = SR[pid][slots[p.material_index]]
            use[role] = use.get(role, 0) + 1
            t1 = (Vector(me.vertices[p.vertices[1]].co) - Vector(me.vertices[p.vertices[0]].co)); t1 = t1.normalized() if t1.length > 1e-12 else Vector((1, 0, 0)); t2 = n.cross(t1)
            FACES.append((pid, i, role, [((Vector(me.vertices[v].co) - c).dot(t1), (Vector(me.vertices[v].co) - c).dot(t2)) for v in p.vertices]))
        LOG['swatchUse'][pid] = use
    half = max(max(max(abs(x), abs(y)) for x, y in xy) for _, _, _, xy in FACES)
    k = PR.get('swatchFill', 0.9) * min(min(SWD[r]['uvHalf']) for r in {f[2] for f in FACES}) / max(half, 1e-9)
    for pid, i, role, xy in FACES:
        me = OBJ[pid][0].data; uvl = me.uv_layers['UVMap']; cu, cv = SWD[role]['uvCentre']
        for li, (x, y) in zip(me.polygons[i].loop_indices, xy): uvl.data[li].uv = (cu + x * k, cv + y * k)
    LOG['swatchMapping'] = {'uvPerMetre': k, 'texelsPerMetre': round(k * PR['atlas']['size'], 2), 'largestFaceHalfExtentM': round(half, 4), 'fill': PR.get('swatchFill', 0.9)}
    print('K1_BUILD swatches', json.dumps(LOG['swatchUse']), json.dumps(LOG['swatchMapping']), flush=True)

# ---------------------------------------------------------------- composer data + FBX export
D = {}
for k, pid in enumerate(IDS):
    o, fa = OBJ[pid]; me = o.data; me.calc_loop_triangles()
    nl = len(me.loops); uv = np.zeros(nl * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    li = np.zeros(nl, np.int32); me.loops.foreach_get('vertex_index', li); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); assert all(p.loop_total == 3 for p in me.polygons)
    tri = ls[:, None] + np.arange(3)[None, :]; W = (co[li[tri]] + np.array(o.location)) * np.array([100.0, -100.0, 100.0])
    fn = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3) * np.array([1.0, -1.0, 1.0])
    D[pid] = {'uv': uv[tri], 'pos': W, 'n': fn, 'slot': np.asarray(fa['slot']), 'panel': np.asarray(fa['panel']), 'chamfer': np.asarray(fa['chamfer'])}
    export_part(o, os.path.join(OUT, 'fbx', pid + '.fbx'))
np.savez_compressed(os.path.join(OUT, 'data', 'atlas.npz'), **{'%s__%s' % (pid, k): v for pid, d in D.items() for k, v in d.items()})
LOG['seconds'] = round(time.time() - T0, 1)
json.dump(LOG, open(os.path.join(OUT, 'data', 'build-log.json'), 'w', encoding='utf-8'), indent=1)
json.dump({'parts': {pid: {'fbx': 'fbx/%s.fbx' % pid} for pid in IDS}}, open(os.path.join(OUT, 'data', 'candidate-geo.json'), 'w', encoding='utf-8'), indent=1)
if SWATCH:                                                                         # backup binding: same private material, the main textures by relative path
    json.dump({'attempt': PR.get('attempt'), 'parts': {pid: {'fbx': 'fbx/%s.fbx' % pid, 'slotMaterials': {s: 'K01Ext' for s in SRCM[pid]['slots']}} for pid in IDS},
               'textures': PR['texturesRel'], 'materials': {'K01Ext': {}}, 'swatchesFrom': PR['swatchFromRel']},
              open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8'), indent=1)
print('K1_BUILD_OK', LOG['triangles'], LOG['seconds'], flush=True)

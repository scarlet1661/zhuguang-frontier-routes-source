# ART-K01-01 starboard section (Claude, MAIN412): Hull_PowerShoulder_S (part_02488) rebuilt from its own starboard source.
# Copied from the frozen port build source-port/k2_build.py (candidate-port-section-p0); MAIN412 changes, everything else as the port build:
#  - facing() reads the UE normal mirrored across y = 0 (params mirrorFacing), so the verified port role rules mean the same faces here;
#  - TWIST: a vertex where a source corner normal points against its face is a designed twist (MAIN410): it is frozen, never blended, and its
#    corners keep the source explicit normals; no corner is ever replaced by its face normal (the E409-01 fallbacks are gone);
#  - own 2K atlas page for this part (pack margin as a FRACTION of the page), AO bake margin from params;
#  - candidate.json names the private material K01StarboardShoulder (MI_K01StarboardShoulder) and its own BC / ORM.
# Port header kept below for the shared steps.
# Blender 5.2, CPU only. Source = SourceData/FBX/batch_013.fbx (read-only, float64 via k1_fbx). Per part:
#  - weld equal positions (1e-6 m); REGION = the faces this sample may change (Hull_Main: UE -Y facing faces port of yMaxCm, module glass
#    excluded; shoulder / cowl: every face). Vertices outside the region or on its border are FROZEN, and so are vertices within contactGap of
#    any other ship part (contacts: their positions never move). Coplanar triangle fans of one slot + role merge into panels (same surface).
#  - ROLES (material duties) per region face from params rules: hullPaint, coat (power-unit coat), structure, bare (bare steel), seal.
#  - STEPS: along chosen role borders (proud role / recessed role) the recessed side is split off and moved inward by depthCm along its own
#    normal; a step face (the plate edge) closes the gap. Inward only; a move is undone if it leaves the source surface, turns a face, or comes
#    closer than clearanceCm (or its original distance) to any other part.
#  - SOFT CREASES: long straight source-hard convex creases get a coplanar support cut bandCm inside each neighbouring panel (no vertex moves);
#    the crease is marked soft, so the normals turn evenly from panel to panel across band + edge strip: a formed plate edge, outline unchanged.
#  - NORMALS: source corner normals by default; distinct face directions blended (each counted once) only at soft creases and at source-hard
#    facet lines flatter than softenDeg; step faces flat; a corner never shades against its face; the region border keeps the source normals.
#  - UV0: region faces get one atlas (smart project, average scale, pack) for the private material; other faces keep the source UV0.
#    UV1 'SourceProjection' carried through (interpolated on new faces).
#  - SLOTS: Hull_Main keeps its 3 source slots for the untouched faces and appends 'mat_k01port' for the region; shoulder / cowl keep their
#    source slots (all bound to the private material).
#  - AO baked into the atlas (region faces only; whole ship as occluder); per-triangle composer data; FBX export as the source convention.
# Usage: blender -b --factory-startup --python k2_build.py -- <游戏 root> <source dir> <params json> <out dir> [roles]
import bpy, bmesh, sys, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, PARAMS, OUT = argv[:4]; STAGE = argv[4] if len(argv) > 4 else 'full'
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8'))
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))
PARTS = {p['id']: p for p in MAN['parts']}; IDS = PR['parts']; NEWSLOT = PR['newSlot']
for d in ('fbx', 'data', 'textures'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SC = bpy.context.scene; bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'; SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
SRCM = k1_fbx.batch_models(os.path.join(SD, 'FBX', 'batch_013.fbx'), wanted=set(IDS))
LOG = {'attempt': PR.get('attempt'), 'stage': STAGE, 'parts': {}}
ROLES = ['hullPaint', 'coat', 'structure', 'bare', 'seal']
def ue_pos(pid, co): o = PARTS[pid]['origin']; return Vector((co.x * 100.0 + o[0], -co.y * 100.0 + o[1], co.z * 100.0 + o[2]))
def ue_dir(n): return Vector((n.x, -n.y, n.z))
def Bv(o): return Vector((o[0] / 100.0, -o[1] / 100.0, o[2] / 100.0))
# ---------------------------------------------------------------- whole-ship context: contacts, clearance, AO occluders
CV, CF, base = [], [], 0; OWN = {}; byfbx = {}
for p in MAN['parts']:
    if p.get('fbx') and p.get('slots'): byfbx.setdefault(p['fbx'], []).append(p)
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        W = mm['V'] + np.array([p['origin'][0], -p['origin'][1], p['origin'][2]]) / 100.0; T = mm['corners'][k1_fbx.triangles(mm)]
        if p['id'] in IDS: OWN[p['id']] = (W, T); continue
        CV.append(W); CF.append(T + base); base += len(W)
CV = np.concatenate(CV); CF = np.concatenate(CF)
def bvh_without(pid):
    V = [CV]; F = [CF]; b = len(CV)
    for q, (W, T) in OWN.items():
        if q == pid: continue
        V.append(W); F.append(T + b); b += len(W)
    V = np.concatenate(V); F = np.concatenate(F)
    return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F], all_triangles=True)
print('K2_BUILD context', len(CF), round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- helpers
def to_bm(mm):
    bm = bmesh.new(); L = {}
    L['uv0'] = bm.loops.layers.uv.new('UVMap'); L['uv1'] = bm.loops.layers.uv.new('SourceProjection')
    L['n'] = tuple(bm.loops.layers.float.new('srcN' + c) for c in 'xyz')
    for k in ('origf', 'region', 'role', 'kind'): L[k] = bm.faces.layers.int.new(k)
    vs = [bm.verts.new(tuple(v)) for v in mm['V']]
    C, U0, U1, N = mm['corners'], mm['UV']['UVMap'], mm['UV']['SourceProjection'], mm['N']
    for fi, (s, n) in enumerate(zip(mm['starts'], mm['sizes'])):
        f = bm.faces.new([vs[C[k]] for k in range(s, s + n)]); f.material_index = int(mm['mat'][fi]); f[L['origf']] = fi; f[L['role']] = -1
        for j, lp in enumerate(f.loops):
            k = s + j; lp[L['uv0']].uv = U0[k]; lp[L['uv1']].uv = U1[k]
            for a in range(3): lp[L['n'][a]] = N[k][a]
    return bm, L
def relayer(bm):
    return {'uv0': bm.loops.layers.uv['UVMap'], 'uv1': bm.loops.layers.uv['SourceProjection'], 'n': tuple(bm.loops.layers.float['srcN' + c] for c in 'xyz'),
            'origf': bm.faces.layers.int['origf'], 'region': bm.faces.layers.int['region'], 'role': bm.faces.layers.int['role'], 'kind': bm.faces.layers.int['kind']}
def srcn(lp, L): return Vector((lp[L['n'][0]], lp[L['n'][1]], lp[L['n'][2]]))
def src_hard_edge(e, L):
    """the source corner normals of the two faces differ at an end of the edge: the source draws a crisp line there"""
    if len(e.link_faces) != 2: return True
    f1, f2 = e.link_faces
    for v in e.verts:
        l1 = next((q for q in f1.loops if q.vert == v), None); l2 = next((q for q in f2.loops if q.vert == v), None)
        if l1 is None or l2 is None or srcn(l1, L).angle(srcn(l2, L), 0.0) > math.radians(1.0): return True
    return False
def facing(n):
    x, y, z = n
    if PR.get('mirrorFacing'): y = -y                                                    # starboard: the port rules read the mirrored normal
    if y < -0.85: return 'out'
    if y > 0.6: return 'in'
    if z > 0.85: return 'top'
    if z < -0.85: return 'bottom'
    if z >= 0.3 and y < -0.3: return 'upChamfer'
    if z <= -0.3 and y < -0.3: return 'lowChamfer'
    if x > 0.6: return 'fwd'
    if x < -0.6: return 'aft'
    return 'other'
def rule_role(pid, slot, fc, cu):
    for r in PR['roles']:
        if r['part'] != pid: continue
        if 'slot' in r and r['slot'] != slot: continue
        if 'facing' in r and fc not in r['facing']: continue
        if 'x' in r and not (r['x'][0] <= cu.x <= r['x'][1]): continue
        if 'z' in r and not (r['z'][0] <= cu.z <= r['z'][1]): continue
        return r['role']
    raise SystemExit('no role rule for %s %s %s' % (pid, slot, fc))
def dihedral(e):
    f1, f2 = e.link_faces; return math.degrees(f1.normal.angle(f2.normal, 0.0))
def convex(e):
    f1, f2 = e.link_faces; c2 = f2.calc_center_median(); return (c2 - e.verts[0].co).dot(f1.normal) < -1e-9
# ---------------------------------------------------------------- per part
OBJ = {}; FROZEN = {}; CHANGED = {}
for pid in IDS:
    mm = SRCM[pid]; bm, L = to_bm(mm); origin = Bv(PARTS[pid]['origin']); slots = list(mm['slots']); rp = PR['region'][pid]
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bm.normal_update()
    nsrc = len(bm.faces); bvh = bvh_without(pid); gap = PR['contactGapCm'] / 100.0
    SRCBVH = BVHTree.FromBMesh(bm)                                                       # the source surface: every move must stay on or inside it
    # region and roles
    cnt = {}
    for f in bm.faces:
        cu = ue_pos(pid, f.calc_center_median()); nu = ue_dir(f.normal); slot = slots[f.material_index]
        inr = (cu.y < rp.get('yMaxCm', 1e9)) and (nu.y < rp.get('nyMax', 2.0)) and (slot not in rp.get('excludeSlots', []))
        f[L['region']] = 1 if inr else 0
        if inr:
            ro = rule_role(pid, slot, facing(nu), cu); f[L['role']] = ROLES.index(ro); cnt[ro] = cnt.get(ro, 0) + 1
    frozen = set(); border = set(); nb_border = nb_contact = 0
    for v in bm.verts:
        rf = [f[L['region']] for f in v.link_faces]
        if not all(rf):                                                                  # outside or on the region border
            frozen.add(v)
            if any(rf): border.add(v); nb_border += 1
            continue
        if bvh.find_nearest(origin + v.co, gap)[0] is not None: frozen.add(v); nb_contact += 1   # touches another part
    TWIST = set()                                                                        # designed twists: a source corner normal against its face
    if PR.get('twistKeepSource'):
        for f in bm.faces:
            if not f[L['region']]: continue
            for lp in f.loops:
                if srcn(lp, L).dot(f.normal) < 0.0: TWIST.add(lp.vert)
        frozen |= TWIST
    TWISTPOS = {tuple(round(c, 7) for c in v.co) for v in TWIST}                         # by position: survives merges of a neighbour onto it
    def twisted(v): return tuple(round(c, 7) for c in v.co) in TWISTPOS
    LOG['parts'][pid] = {'sourceTris': nsrc, 'regionFaces': sum(1 for f in bm.faces if f[L['region']]), 'roles': cnt, 'frozenBorderVerts': nb_border, 'frozenContactVerts': nb_contact,
                         'twistVerts': len(TWIST), 'sourceCornersAgainstFace': sum(1 for f in bm.faces for lp in f.loops if srcn(lp, L).dot(f.normal) < 0.0)}
    CHANGED[pid] = {'sourceFaces': nsrc, 'changeableSourceFaces': sorted(int(f[L['origf']]) for f in bm.faces if f[L['region']]),
                    'roleBySourceFace': {int(f[L['origf']]): ROLES[f[L['role']]] for f in bm.faces if f[L['region']]}}
    # ---------------------------------------------------------- merge flat triangle fans of one slot + role into panels (exact same surface)
    if STAGE != 'roles' and PR.get('dissolveDeg', 0) > 0:
        key = bm.faces.layers.int.new('slotkey')
        for f in bm.faces: f[key] = f.material_index; f.material_index = (f[L['role']] + 1) * 16 + f.material_index if f[L['region']] else 1000 + f.material_index
        dv = [v for v in bm.verts if v not in frozen]                                   # an edge at a frozen vertex stays: dissolving every edge
        de = [e for e in bm.edges if len(e.link_faces) == 2 and all(f[L['region']] for f in e.link_faces) and not any(v in frozen for v in e.verts)]   # round a vertex deletes it
        n0 = len(bm.faces)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(PR['dissolveDeg']), use_dissolve_boundaries=False, verts=dv, edges=de, delimit={'MATERIAL'})
        for f in bm.faces: f.material_index = f[key]
        bm.faces.layers.int.remove(key); bm.normal_update()
        LOG['parts'][pid]['dissolve'] = {'facesBefore': n0, 'facesAfter': len(bm.faces)}
        frozen = {v for v in frozen if v.is_valid}; border = {v for v in border if v.is_valid}
    # ---------------------------------------------------------- steps along role borders (recessed side split off and pushed inward)
    slog = {'edges': 0, 'moved': 0, 'reverted': 0, 'faces': 0}
    if STAGE != 'roles':
        for st in PR['steps'].get(pid, []):
            pr_, rc_ = ROLES.index(st['proud']), ROLES.index(st['recess']); d = st['depthCm'] / 100.0
            E = []
            for e in bm.edges:
                if len(e.link_faces) != 2: continue
                f1, f2 = e.link_faces; r1, r2 = f1[L['role']], f2[L['role']]
                if not (f1[L['region']] and f2[L['region']]): continue
                if {r1, r2} != {pr_, rc_}: continue
                if all(v in frozen for v in e.verts): continue
                if e.calc_length() < st.get('minLenCm', 2.0) / 100.0: continue
                E.append(e)
            if not E: continue
            pairs = []                                                                   # proud face, recessed face, proud-loop order positions
            for e in E:
                f1, f2 = e.link_faces; fa, fb = (f1, f2) if f1[L['role']] == pr_ else (f2, f1)
                la = next(lp for lp in fa.loops if lp.edge == e); pairs.append((fa, fb, la.vert.co.copy(), la.link_loop_next.vert.co.copy()))
            fpos = {tuple(round(c, 7) for c in v.co) for v in frozen}
            bmesh.ops.split_edges(bm, edges=E); slog['edges'] += len(E)
            def at(face, p): return next(v for v in face.verts if (v.co - p).length < 1e-9)
            quads = []
            for fa, fb, p1, p2 in pairs: quads.append((fa, fb, at(fa, p1), at(fa, p2), at(fb, p1), at(fb, p2)))
            # the recessed side now owns its own copies of the border verts (chain ends stay shared): move the copies inward
            push = {}
            for fa, fb, a1, a2, b1, b2 in quads:
                for b, a in ((b1, a1), (b2, a2)):
                    if b is a or tuple(round(c, 7) for c in b.co) in fpos: continue
                    push.setdefault(b, []).append(fb.normal.copy())
            clr = max(PR['clearanceCm'] / 100.0, d / 2.0 + 0.001)
            for v, ns in push.items():
                n = sum(ns, Vector((0, 0, 0))).normalized(); old = v.co.copy()
                before = [(f, f.normal.copy()) for f in v.link_faces]
                h0 = bvh.find_nearest(origin + old, clr); d0 = h0[3] if h0[0] is not None else clr
                v.co = old - n * d
                for f, _ in before: f.normal_update()
                h1 = bvh.find_nearest(origin + v.co, clr); d1 = h1[3] if h1[0] is not None else clr
                sl, sn, _, _ = SRCBVH.find_nearest(v.co); outside = (v.co - sl).dot(sn) > 0.0003 if sl is not None else False
                if outside or d1 < min(d0, clr) - 1e-6 or any(f.normal.dot(nb) < 0.3 for f, nb in before if f.calc_area() > 1e-10):
                    v.co = old; slog['reverted'] += 1
                    for f, _ in before: f.normal_update()
                else: slog['moved'] += 1
            bm.normal_update()
            # close each gap with a step face (the proud edge a1->a2 runs the other way in the step)
            for fa, fb, a1, a2, b1, b2 in quads:
                quad = [a2, a1] + ([b1] if b1 is not a1 else []) + ([b2] if b2 is not a2 else [])
                if len(set(quad)) < 3 or (b1.co - a1.co).length + (b2.co - a2.co).length < 1e-6: continue
                try: nf = bm.faces.new(quad)
                except ValueError: continue
                nf.material_index = fa.material_index; nf[L['region']] = 1; nf[L['role']] = fa[L['role']]; nf[L['kind']] = 2; nf[L['origf']] = -1; slog['faces'] += 1
                for lp in nf.loops:
                    src = next((q for q in lp.vert.link_loops if q.face is not nf), None)
                    if src: lp[L['uv0']].uv = src[L['uv0']].uv; lp[L['uv1']].uv = src[L['uv1']].uv
            # copies that did not move (frozen, reverted) join their twins again; a step with one unmoved end collapses to a triangle
            bmesh.ops.remove_doubles(bm, verts=list({v for q in quads for v in q[2:] if v.is_valid}), dist=1e-7)
            bm.normal_update()
    LOG['parts'][pid]['steps'] = slog
    # ---------------------------------------------------------- soft creases: a coplanar support cut bandCm inside each panel + shared normals
    # The convex creases already carry 0.7-2 cm edge strips, too narrow for a geometric round. Each panel next to a chosen crease is cut by a
    # plane parallel to the crease bandCm inside it (same surface, no vertex moves); the crease edges are marked soft, so the normals turn from
    # the panel across band + strip to the next panel: at normal distance it reads as a formed plate edge of that radius, outline unchanged.
    SOFT = bm.edges.layers.int.new('soft'); clog = {'creaseEdges': 0, 'creaseLengthM': 0.0, 'cuts': 0, 'skipped': {}}
    sc = PR['softCreases'].get(pid) if STAGE != 'roles' else None
    if sc:
        okroles = {ROLES.index(r) for r in sc['roles']}; w = sc['bandCm'] / 100.0
        PL = bm.faces.layers.int.new('panelid'); pidn = 0                               # panels: coplanar same-role region faces
        for f in bm.faces:
            if not f[L['region']] or f[PL]: continue
            pidn += 1; f[PL] = pidn; stack = [f]
            while stack:
                g = stack.pop()
                for e in g.edges:
                    for h in e.link_faces:
                        if h[PL] or not h[L['region']] or h[L['role']] != g[L['role']] or h[L['kind']] != g[L['kind']]: continue
                        if h.normal.angle(g.normal, 0.0) > math.radians(0.05): continue
                        h[PL] = pidn; stack.append(h)
        cand = set(); skipped = clog['skipped']
        for e in bm.edges:
            why = None
            if len(e.link_faces) != 2: why = 'boundary'
            else:
                f1, f2 = e.link_faces
                if not (f1[L['region']] and f2[L['region']]): why = 'region'
                elif f1[L['kind']] or f2[L['kind']]: why = 'step'
                elif f1[L['role']] not in okroles or f1[L['role']] != f2[L['role']]: why = 'role'
                elif not (sc['minDihedral'] <= dihedral(e) <= sc['maxDihedral']): why = 'dihedral'
                elif not convex(e): why = 'concave'
                elif any(v in frozen for v in e.verts): why = 'frozen'
                elif not src_hard_edge(e, L): why = 'sourceAlreadySmooth'
            if why: skipped[why] = skipped.get(why, 0) + 1
            else: cand.add(e)
        par = {e: e for e in cand}                                                      # creases are judged as chains
        def root(e):
            while par[e] is not e: par[e] = par[par[e]]; e = par[e]
            return e
        def line_angle(a, b):
            da = (a.verts[1].co - a.verts[0].co).normalized(); db = (b.verts[1].co - b.verts[0].co).normalized()
            return math.degrees(math.acos(min(1.0, abs(da.dot(db)))))
        for v in {v for e in cand for v in e.verts}:                                    # runs break at corners: only near-collinear edges join
            es = [e for e in v.link_edges if e in cand]
            for i in range(len(es)):
                for j in range(i + 1, len(es)):
                    if line_angle(es[i], es[j]) <= sc['maxBendDeg']: par[root(es[j])] = root(es[i])
        chain = {}
        for e in cand: chain.setdefault(root(e), []).append(e)
        sel = []
        for es in chain.values():                                                        # long straight plate edges only: no corner fans
            if sum(e.calc_length() for e in es) < sc['minLenCm'] / 100.0: skipped['chainLength'] = skipped.get('chainLength', 0) + len(es); continue
            sel += es
        planes = {}
        for e in sel:
            e[SOFT] = 1; dvec = (e.verts[1].co - e.verts[0].co).normalized(); mid = (e.verts[0].co + e.verts[1].co) * 0.5
            for g in e.link_faces:
                d_in = g.normal.cross(dvec)
                if d_in.length < 1e-9: continue
                d_in.normalize()
                if (g.calc_center_median() - mid).dot(d_in) < 0: d_in = -d_in
                if max((v.co - mid).dot(d_in) for v in g.verts) < 1.5 * w: continue        # a strip or small face: the band is the face itself
                co = mid + d_in * w
                planes.setdefault((g[PL], round(d_in.x, 2), round(d_in.y, 2), round(d_in.z, 2), round(co.dot(d_in) * 100.0)), [co.copy(), d_in.copy(), g[PL], []])[3].append(e)
        unsupported = set()
        for co, no, pidx, ces in planes.values():
            faces = [f for f in bm.faces if f[PL] == pidx]
            if not faces: continue
            edges = list({e for f in faces for e in f.edges})
            crossed = [e for e in edges if ((e.verts[0].co - co).dot(no)) * ((e.verts[1].co - co).dot(no)) < -1e-14]
            if any(not all(h[L['region']] for h in e.link_faces) for e in crossed):           # never split a face outside the region
                unsupported.update(ces); skipped['cutTouchesBorder'] = skipped.get('cutTouchesBorder', 0) + 1; continue
            bmesh.ops.bisect_plane(bm, geom=faces + edges + list({v for f in faces for v in f.verts}), dist=1e-6, plane_co=co, plane_no=no)
            clog['cuts'] += 1
        for e in unsupported:
            if e.is_valid: e[SOFT] = 0                                                   # no support on one side: keep that crease as the source
        sel = [e for e in sel if e.is_valid and e[SOFT]]
        clog['creaseEdges'] = len(sel); clog['creaseLengthM'] = round(sum(e.calc_length() for e in sel), 2)
        bm.faces.layers.int.remove(PL); bm.normal_update()
    LOG['parts'][pid]['softCreases'] = clog
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.dissolve_degenerate(bm, dist=PR['degenerateCm'] / 100.0, edges=[e for e in bm.edges if all(f[L['region']] for f in e.link_faces) and not any(v in frozen for v in e.verts)])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.normal_update()
    srcmin = min(f.calc_area() for f in bm.faces if not f[L['region']]) if any(not f[L['region']] for f in bm.faces) else 0.0
    for _ in range(4):                                                                   # slivers under 0.01 mm2 (UE drops them): shortest edge
        bad = [f for f in bm.faces if f.is_valid and f[L['region']] and (f.calc_area() < 1e-8 or        # collapses onto a frozen end, else its midpoint;
               f.calc_area() < 1e-5 * max(e.calc_length() for e in f.edges) ** 2)]                     # flatness catches collinear ears float32 lifts over 1e-8
        if not bad: break
        for f in bad:
            if not f.is_valid: continue
            el = max(f.edges, key=lambda x: x.calc_length())                             # a flat ear on collinear points (a, m, b): rebuild it and
            g = next((h for h in el.link_faces if h is not f), None)                     # the face (a, b, c) across its long edge as (a, m, c) +
            if g is not None and len(g.verts) == 3:                                      # (m, b, c) in g's winding, data interpolated from g;
                m = next(v for v in f.verts if v not in el.verts)                         # nothing moves
                order = [lp.vert for lp in g.loops]; k = next(i for i in range(3) if order[i] not in el.verts); c = order[k]
                x, y = order[(k + 1) % 3], order[(k + 2) % 3]
                try:
                    n1 = bm.faces.new((x, m, c), g); n2 = bm.faces.new((m, y, c), g)
                    n1.copy_from_face_interp(g); n2.copy_from_face_interp(g)
                    bmesh.ops.delete(bm, geom=[f, g], context='FACES_ONLY'); continue
                except ValueError: pass
            e = min(f.edges, key=lambda x: x.calc_length()); a, b = e.verts
            if a in frozen and b in frozen: continue
            keep = a if a in frozen else (b if b in frozen else None)
            bmesh.ops.pointmerge(bm, verts=[a, b], merge_co=(keep.co.copy() if keep else (a.co + b.co) * 0.5))
        bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=[e for e in bm.edges if e.is_valid and all(f[L['region']] for f in e.link_faces)])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.normal_update()
    # ---------------------------------------------------------- normals: source corner normals by default; blends only where this sample decides
    # (1) vertices on a chosen soft crease, (2) vertices on a source-hard facet line flatter than softenDeg between faces of one role: the
    # distinct face directions of the fan through those edges and coplanar edges count once each, so the turn is even all along the line;
    # step faces are flat; everything else keeps the designed source shading.
    SOFTL = bm.edges.layers.int.get('soft')
    def src_hard(e): return src_hard_edge(e, L)
    def joins(e):
        if len(e.link_faces) != 2: return False
        f1, f2 = e.link_faces
        if not (f1[L['region']] and f2[L['region']]) or f1[L['role']] != f2[L['role']] or f1[L['kind']] == 2 or f2[L['kind']] == 2: return False
        if SOFTL is not None and e[SOFTL]: return True
        d = math.degrees(f1.normal.angle(f2.normal, 0.0))
        return d < 0.5 or (d < PR['softenDeg'] and src_hard(e))
    JO = {e: joins(e) for e in bm.edges}
    BLEND = {v for e in bm.edges if JO[e] and ((SOFTL is not None and e[SOFTL]) or math.degrees(e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0)) >= 0.5) for v in e.verts}
    normals = []; nblend = 0; nkeep = 0; nfall = 0; ntwist = 0; NSRC = []                  # NSRC per corner: s source, b blend, f blend kept source,
    for f in bm.faces:                                                                   # t twist (source), p step face (flat), o outside the region
        for lp in f.loops:
            if not f[L['region']]: normals.append(srcn(lp, L)); NSRC.append('o'); continue
            if f[L['kind']] == 2: normals.append(f.normal.copy()); NSRC.append('p'); continue
            v = lp.vert; tw = twisted(v); ntwist += int(tw)
            if v not in BLEND or v in border or tw:                                      # the source explicit normal (interpolated on cut corners); never
                normals.append(srcn(lp, L)); nkeep += 1; NSRC.append('t' if tw else 's'); continue   # the face normal, even against the face (twist)
            fan = {f}; stack = [f]
            while stack:
                g = stack.pop()
                for e in g.edges:
                    if v not in e.verts or not JO[e]: continue
                    for h in e.link_faces:
                        if h not in fan: fan.add(h); stack.append(h)
            uniq = []
            for g in fan:
                if not any(g.normal.angle(u, 0.0) < math.radians(0.5) for u in uniq): uniq.append(g.normal.copy())
            if len(uniq) < 2:                                                            # this face meets no other direction here: nothing to blend,
                normals.append(srcn(lp, L)); nkeep += 1; NSRC.append('s'); continue      # keep the source (a lone face normal would flatten it)
            acc = sum(uniq, Vector((0, 0, 0))); nb_ = acc.normalized() if acc.length > 1e-12 else f.normal.copy()
            if nb_.dot(f.normal) < 0.1:                                                  # a blend that would shade against its face: keep the source
                nb_ = srcn(lp, L); nfall += 1; normals.append(nb_); NSRC.append('f'); continue
            normals.append(nb_); nblend += 1; NSRC.append('b')
    LOG['parts'][pid]['blendedCorners'] = nblend
    LOG['parts'][pid]['normals'] = {'sourceKept': nkeep, 'blended': nblend, 'blendAgainstFaceKeptSource': nfall, 'twistCorners': ntwist, 'faceNormalReplacements': 0}
    NORMSRC = globals().setdefault('NORMSRC', {}); NORMSRC[pid] = ''.join(NSRC)
    # ---------------------------------------------------------- slots
    if pid in PR.get('appendSlot', []):
        slots = slots + [NEWSLOT]
        for f in bm.faces:
            if f[L['region']]: f.material_index = len(slots) - 1
    me = bpy.data.meshes.new(pid); bm.to_mesh(me)
    for nm in ('srcNx', 'srcNy', 'srcNz', 'origf', 'region', 'role', 'kind'):
        if nm in me.attributes: me.attributes.remove(me.attributes[nm])
    a = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', np.asarray([tuple(n.normalized()) for n in normals], np.float32).ravel())
    for s in slots:
        m = bpy.data.materials.get(s) or bpy.data.materials.new(s); assert m.name == s, m.name; m.use_nodes = True; me.materials.append(m)
    me.uv_layers.active = me.uv_layers['UVMap']
    fa = {'region': [f[L['region']] for f in bm.faces], 'role': [f[L['role']] for f in bm.faces], 'kind': [f[L['kind']] for f in bm.faces], 'origf': [f[L['origf']] for f in bm.faces]}
    bm.free()
    o = bpy.data.objects.new(pid, me); SC.collection.objects.link(o); o.location = origin; OBJ[pid] = (o, fa, slots)
    LOG['parts'][pid]['tris'] = len(me.polygons)
    print('K2_BUILD part', pid, json.dumps(LOG['parts'][pid]), flush=True)
total = sum(len(o.data.polygons) for o, _, _ in OBJ.values()); LOG['triangles'] = total
print('K2_BUILD triangles', total, flush=True)
json.dump({pid: [ROLES[r] if r >= 0 else 'source' for r in fa['role']] for pid, (o, fa, s) in OBJ.items()}, open(os.path.join(OUT, 'data', 'roles.json'), 'w'))
json.dump({'rule': 'one letter per FBX corner (polygon order, corner order): s = source explicit normal (interpolated on corners a support cut created), '
                   't = source normal at a designed twist vertex, b = blended across a soft crease / soft facet line, f = blend that would face away from its '
                   'triangle, kept the source normal, p = flat step face, o = outside the region; no corner takes its face normal', 'parts': NORMSRC},
          open(os.path.join(OUT, 'data', 'normal-sources.json'), 'w', encoding='utf-8'))
json.dump({'rule': 'source face indices (batch_013.fbx polygon order of each part) this sample may change, with their material role; every other source face is kept '
                   'as is (checked face by face in checks.json)', 'parts': CHANGED}, open(os.path.join(OUT, 'data', 'changed-faces.json'), 'w', encoding='utf-8'), indent=0)
if STAGE == 'full':
    # ------------------------------------------------------------ atlas on UV0 for the region faces only (other Hull_Main faces keep their UV0)
    KEEPUV = {}                                                                          # untouched faces' UV0 moved away first (UV ops treat equal
    def untouched_loops(o, fa):                                                          # UVs at a shared vertex as one point and would drag them),
        ls = np.zeros(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('loop_start', ls); lt = np.zeros(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('loop_total', lt)
        return np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i, r in enumerate(fa['region']) if not r] or [np.zeros(0, np.int64)])
    def park(o, fa):                                                                     # then written back bit for bit
        uv = o.data.uv_layers['UVMap']; a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a); a = a.reshape(-1, 2); k = untouched_loops(o, fa)
        KEEPUV[o.name] = (k, a[k].copy()); a[k] = 16.0; uv.data.foreach_set('uv', a.ravel())
    def unpark(o):
        uv = o.data.uv_layers['UVMap']; a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a); a = a.reshape(-1, 2); k, v = KEEPUV[o.name]
        a[k] = v; uv.data.foreach_set('uv', a.ravel())
    for pid, (o, fa, slots) in OBJ.items(): park(o, fa); o.data.polygons.foreach_set('select', np.asarray(fa['region'], bool))
    for o in bpy.data.objects: o.select_set(o.name in OBJ)
    bpy.context.view_layer.objects.active = OBJ[IDS[0]][0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(PR['atlas']['angleDeg']), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method=PR['atlas'].get('marginMethod', 'SCALED'), margin=PR['atlas']['islandMargin'])
    bpy.ops.object.mode_set(mode='OBJECT')
    for pid, (o, fa, slots) in OBJ.items(): unpark(o)
    # ------------------------------------------------------------ AO bake: region-only copies baked, originals hidden, the rest of the ship occludes
    ctx_me = bpy.data.meshes.new('CTX'); ctx_me.vertices.add(len(CV)); ctx_me.vertices.foreach_set('co', CV.astype(np.float32).ravel())
    ctx_me.loops.add(CF.size); ctx_me.loops.foreach_set('vertex_index', CF.astype(np.int32).ravel())
    ctx_me.polygons.add(len(CF)); ctx_me.polygons.foreach_set('loop_start', np.arange(0, CF.size, 3, dtype=np.int32)); ctx_me.update(calc_edges=True)
    CTXO = bpy.data.objects.new('CTX', ctx_me); SC.collection.objects.link(CTXO); ctx_me.materials.append(bpy.data.materials.new('CTX_occluder'))
    S = PR['atlas']['size']; AO = bpy.data.images.new('K2_AO', S, S, alpha=False, float_buffer=False); AO.colorspace_settings.name = 'Non-Color'
    bmat = bpy.data.materials.new('K2_BAKE'); bmat.use_nodes = True; nimg = bmat.node_tree.nodes.new('ShaderNodeTexImage'); nimg.image = AO; bmat.node_tree.nodes.active = nimg
    BAKE = []
    for pid, (o, fa, slots) in OBJ.items():
        for keep_region, tag in ((1, 'BAKE_'), (0, 'OCC_')):
            c = o.copy(); c.data = o.data.copy(); c.name = tag + pid; SC.collection.objects.link(c)
            bm2 = bmesh.new(); bm2.from_mesh(c.data); bm2.faces.ensure_lookup_table()
            kill = [bm2.faces[i] for i, r in enumerate(fa['region']) if (r == 1) != (keep_region == 1)]
            bmesh.ops.delete(bm2, geom=kill, context='FACES'); bm2.to_mesh(c.data); bm2.free()
            if keep_region:
                c.data.materials.clear(); c.data.materials.append(bmat); c.data.polygons.foreach_set('material_index', np.zeros(len(c.data.polygons), np.int32)); BAKE.append(c)
        o.hide_render = True
    SC.world = SC.world or bpy.data.worlds.new('World'); SC.world.light_settings.distance = PR['ao']['distanceM']
    SC.cycles.samples = PR['ao']['samples']; SC.render.bake.margin = PR['ao']['marginPx']; SC.render.bake.use_clear = True
    for o in bpy.data.objects: o.select_set(o in BAKE)
    bpy.context.view_layer.objects.active = BAKE[0]
    t = time.time(); bpy.ops.object.bake(type='AO', target='IMAGE_TEXTURES', use_clear=True, margin=PR['ao']['marginPx']); LOG['aoBakeSeconds'] = round(time.time() - t, 1)
    AO.filepath_raw = os.path.join(OUT, 'textures', 'ao_bake.png'); AO.file_format = 'PNG'; AO.save()
    for pid, (o, fa, slots) in OBJ.items(): o.hide_render = False
    print('K2_BUILD ao', LOG['aoBakeSeconds'], flush=True)
    # ------------------------------------------------------------ composer data: region triangles (UV0, UE cm positions, UE normals, role, kind)
    D = {}
    for pid, (o, fa, slots) in OBJ.items():
        me = o.data; nl = len(me.loops); uv = np.zeros(nl * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        li = np.zeros(nl, np.int32); me.loops.foreach_get('vertex_index', li); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); keep = np.asarray(fa['region'], bool)
        tri = (ls[:, None] + np.arange(3)[None, :])[keep]; W = (co[li[tri]] + np.array(o.location)) * np.array([100.0, -100.0, 100.0])
        fn = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3)[keep] * np.array([1.0, -1.0, 1.0])
        for k, v in (('uv', uv[tri]), ('pos', W), ('n', fn), ('role', np.asarray(fa['role'])[keep]), ('kind', np.asarray(fa['kind'])[keep])): D['%s__%s' % (pid, k)] = v
    np.savez_compressed(os.path.join(OUT, 'data', 'atlas.npz'), **D)
# ---------------------------------------------------------------- export (roles stage: quick FBX for the role debug frame)
def export_part(obj, path):
    keep = obj.location.copy(); obj.location = (0, 0, 0); bpy.context.view_layer.update()
    for o in bpy.data.objects: o.select_set(o == obj)
    bpy.context.view_layer.objects.active = obj; bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='OFF', use_tspace=True,
                             use_triangles=True, use_mesh_edges=False, use_custom_props=False, add_leaf_bones=False, path_mode='STRIP', embed_textures=False,
                             colors_type='NONE', bake_anim=False, use_subsurf=False)
    obj.location = keep
for pid, (o, fa, slots) in OBJ.items(): export_part(o, os.path.join(OUT, 'fbx', pid + '.fbx'))
MK = PR['material']['key']                                                               # every slot of the rebuilt part binds the private shoulder material;
CJ = {'attempt': PR.get('attempt'), 'parts': {pid: {'fbx': 'fbx/%s.fbx' % pid, 'slotMaterials': {s: MK for s in slots}, 'roles': 'data/roles.json'}   # roles per face
                                              for pid, (o, fa, slots) in OBJ.items()},                                                       # (not per slot)
      'materials': {MK: {'instance': PR['material']['instance'], 'parent': PR['material']['parent'], 'bc': 'textures/' + PR['material']['bc'], 'orm': 'textures/' + PR['material']['orm']}}}
json.dump(CJ, open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8'), indent=1)
LOG['seconds'] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, 'data', 'build-log.json'), 'w'), indent=1)
print('K2_BUILD_OK', STAGE, LOG['seconds'], flush=True)

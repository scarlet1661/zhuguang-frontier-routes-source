# ART-GP-007-P2 interceptor visual v1 (Claude, MAIN222): LOD geometry from a COPY of the frozen P1 source .blend.
# LOD2 = P1 geometry; LOD1 = one-segment chamfer, LOD0 = two-segment round bevel, both only on visible convex hard edges of fixed parts
# (bevels cut inward, so every fixed part stays inside its P1 volume).  Never bevelled: moving parts (barrels, doors: LOD0-2 = P1 mesh),
# edges touching aperture walls (nozzle inner walls / throats, bay cavity, barrel ports), faces hidden inside another shell, concave edges,
# the slide rail.  Each face keeps a 'p2_base' attribute = the P1 polygon it came from (bevel faces take the adjacent original face with
# the closest normal) and 'p2_hidden'; the UV builder (p2_uv.py) charts the P1 polygons and maps every LOD through them.
# Writes <out>/p2_lods.blend and <out>/lods.npz (world Blender-frame vertices, polygons, loop triangles, roles, base ids, hidden flags).
# Usage: blender -b <copy of P1 blend> --python p2_lod.py -- <out dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index("--") + 1:][0]; os.makedirs(OUT, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene
IDS = ["hull", "drive_l", "drive_r", "drive_main", "sensor", "power", "cooling_l", "cooling_r", "weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"]
MOVING = {"weapon_barrels", "weapon_door_l", "weapon_door_r"}
WIDTH = {"hull": 4.0, "drive_l": 4.0, "drive_r": 4.0, "drive_main": 4.0, "sensor": 3.0, "power": 4.0, "cooling_l": 1.5, "cooling_r": 1.5, "weapon_body": 3.0}
SHELL_WIDTH = {("hull", 8): 2.0, ("hull", 16): 3.0}          # hull shells by vertex count: canopy 8 verts, pylons 16 verts (body 40)
SRC = {cid: bpy.data.objects["SM_GP007_" + cid] for cid in IDS}
def shells_of(bm):
    lab, k = {}, 0
    for f in bm.faces:
        if f in lab: continue
        st = [f]; lab[f] = k
        while st:
            g = st.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h not in lab: lab[h] = k; st.append(h)
        k += 1
    return lab, k
# world BVH per shell of every component (closed pose) for the hidden-face test
SH = []                                                          # (cid, shell index, BVH)
for cid, ob in SRC.items():
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world); lab, n = shells_of(bm)
    verts = [v.co.copy() for v in bm.verts]
    for s in range(n):
        polys = [[v.index for v in f.verts] for f in bm.faces if lab[f] == s]
        SH.append((cid, s, BVHTree.FromPolygons(verts, polys)))
    bm.free()
DIR = Vector((0.1233, 0.4571, 0.8805)).normalized()
def inside(bvh, p):
    n, o = 0, p.copy()
    for _ in range(200):
        loc, nor, idx, dist = bvh.ray_cast(o, DIR)
        if loc is None: break
        n += 1; o = loc + DIR * 1e-3
    return n % 2 == 1
REP = {"method": "P1 polygons; bevel only visible convex hard edges (dihedral >= 25 deg) of fixed parts, inward (bmesh.ops.bevel OFFSET, clamp overlap)", "widthCm": WIDTH,
       "shellWidthCm": {"hull canopy": 2.0, "hull pylons": 3.0}, "components": {}}
DATA = {}
LODCOL = {n: (bpy.data.collections.get("GP007_P2_LOD%d" % n) or bpy.data.collections.new("GP007_P2_LOD%d" % n)) for n in range(3)}
for c in LODCOL.values():
    if c.name not in SC.collection.children: SC.collection.children.link(c)
for cid in IDS:
    ob = SRC[cid]; mw = ob.matrix_world.copy(); base = bmesh.new(); base.from_mesh(ob.data); base.faces.ensure_lookup_table(); base.normal_update()
    L_base = base.faces.layers.int.new("p2_base"); L_hid = base.faces.layers.int.new("p2_hidden"); L_shell = base.faces.layers.int.new("p2_shell")   # layers first: they reallocate faces
    base.faces.ensure_lookup_table(); lab, nsh = shells_of(base); svc = {}
    for f in base.faces: svc.setdefault(lab[f], set()).update(v.index for v in f.verts)
    for f in base.faces:
        f[L_base] = f.index; f[L_shell] = lab[f]; cc = f.calc_center_median(); others = [bvh for (c2, s2, bvh) in SH if not (c2 == cid and s2 == lab[f])]
        pts = [cc] + [v.co + (cc - v.co) * 0.1 for v in f.verts]          # hidden only if the centre and every near-corner point lie inside other shells
        f[L_hid] = int(all(any(inside(bvh, mw @ (p + f.normal * 0.05)) for bvh in others) for p in pts))
    hidden = sum(f[L_hid] for f in base.faces)
    def aperture(f): return f.material_index == 2 and cid != "hull"
    short = {f: f.calc_area() / max(e.calc_length() for e in f.edges) for f in base.faces}   # face short dimension (cm)
    def bevel_edges():
        out = {}
        if cid in MOVING: return out
        for e in base.edges:
            if len(e.link_faces) != 2: continue
            f1, f2 = e.link_faces
            if f1[L_hid] or f2[L_hid] or aperture(f1) or aperture(f2): continue
            if cid == "weapon_body" and len(svc[lab[f1]]) == 8: continue          # slide rail shell
            if e.calc_face_angle_signed(0.0) < math.radians(25.0): continue     # convex and sharp enough only
            w = SHELL_WIDTH.get((cid, len(svc[lab[f1]])), WIDTH[cid])
            if min(short[f1], short[f2]) < 2.5 * w: continue                    # narrow faces (nose-tip ring, nozzle lips) keep their P1 edges
            ends = [f for v in e.verts for f in v.link_faces if f not in (f1, f2)]
            if cid == "weapon_body" and any(f.normal.x > .98 for f in ends): continue   # boolean-split barrel-port face: no bevel runs into it
            for f in ends: w = min(w, short[f] / 2.0 - 0.3)                    # bevels entering a narrow ring from both sides never meet
            w = math.floor(w * 10) / 10.0
            if w < 0.8: continue
            out.setdefault(w, []).append(e.index)
        return out
    EDG = bevel_edges(); meshes = {}
    for lod, seg in ((0, 2), (1, 1), (2, 0)):
        bm = base.copy(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); Lb = bm.faces.layers.int["p2_base"]; Lh = bm.faces.layers.int["p2_hidden"]
        Ls = bm.faces.layers.int["p2_shell"]; nb = 0
        if seg and EDG:                                          # moving parts / parts without bevel edges stay byte-for-byte P1 polygons
            for w, idx in sorted(EDG.items()):
                es = [bm.edges[i] for i in idx]; nb += len(es)
                r = bmesh.ops.bevel(bm, geom=es, offset=w, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True, material=-1, loop_slide=True,
                                    mark_seam=False, mark_sharp=False, harden_normals=False)
                for f in r["faces"]: f[Lb] = -1
                bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
            kept = {f[Lb] for f in bm.faces if f[Lb] >= 0}; REP.setdefault("baseFacesKept", {})["%s_L%d" % (cid, lod)] = [len(kept), len(base.faces)]
            bm.normal_update(); todo = [f for f in bm.faces if f[Lb] < 0]; orig = {f for f in bm.faces if f[Lb] >= 0}
            def assign(f, g): f[Lb] = g[Lb]; f[Lh] = g[Lh]; f[Ls] = g[Ls]; f.material_index = g.material_index
            nxt = []
            for f in todo:                                       # bevel strips: the edge-adjacent ORIGINAL face with the closest normal
                cand = [g for e in f.edges for g in e.link_faces if g is not f and g in orig]
                if cand: assign(f, max(cand, key=lambda g: f.normal.dot(g.normal)))
                else: nxt.append(f)
            todo = nxt
            while todo:                                          # corner patches: closest-normal neighbour already assigned
                nxt = []
                for f in todo:
                    nb_ = [g for e in f.edges for g in e.link_faces if g is not f and g[Lb] >= 0]
                    if not nb_: nxt.append(f); continue
                    assign(f, max(nb_, key=lambda g: f.normal.dot(g.normal)))
                assert len(nxt) < len(todo), (cid, lod, len(nxt)); todo = nxt
            bmesh.ops.dissolve_degenerate(bm, dist=0.05, edges=bm.edges[:])      # leftovers where bevels of different widths meet: edges < 0.5 mm
            ng = [f for f in bm.faces if len(f.verts) > 4]
            if ng: bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')   # bevel-split ngons carry collinear points
            bm.normal_update(); bm.faces.ensure_lookup_table()
            amin = min(f.calc_area() for f in bm.faces); assert amin > 1e-3, (cid, lod, amin)
        me = bpy.data.meshes.new("SM_GP007_%s_LOD%d" % (cid, lod)); bm.to_mesh(me); bm.free(); me.update()
        for m in ob.data.materials: me.materials.append(m)
        meshes[lod] = (me, nb)
    if cid in MOVING:                                            # moving parts: one shared P1 mesh for all LODs (explicit reuse)
        for lod in (1, 2): bpy.data.meshes.remove(meshes[lod][0]); meshes[lod] = (meshes[0][0], 0)
    for lod, (me, nb) in meshes.items():
        o2 = bpy.data.objects.new("SM_GP007_%s_LOD%d" % (cid, lod), me); o2.matrix_world = mw; LODCOL[lod].objects.link(o2)
        co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); V = co.reshape(-1, 3).astype(np.float64) + np.array(mw.translation)
        ls = np.zeros(len(me.polygons), np.int64); lt = ls.copy(); mi = ls.copy(); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt)
        me.polygons.foreach_get("material_index", mi); lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv)
        att = {k: np.zeros(len(me.polygons), np.int64) for k in ("p2_base", "p2_hidden", "p2_shell")}
        for k in att: me.attributes[k].data.foreach_get("value", att[k])
        me.calc_loop_triangles(); tl = np.zeros(len(me.loop_triangles) * 3, np.int64); tp = np.zeros(len(me.loop_triangles), np.int64)
        me.loop_triangles.foreach_get("loops", tl); me.loop_triangles.foreach_get("polygon_index", tp)
        key = "%s_L%d" % (cid, lod)
        DATA.update({key + "_V": V, key + "_ls": ls, key + "_lt": lt, key + "_lv": lv, key + "_role": mi, key + "_base": att["p2_base"], key + "_hidden": att["p2_hidden"],
                     key + "_shell": att["p2_shell"], key + "_tri": tl.reshape(-1, 3), key + "_tripoly": tp})
        REP["components"].setdefault(cid, {})["LOD%d" % lod] = {"mesh": me.name, "polygons": len(me.polygons), "triangles": len(me.loop_triangles), "bevelledEdges": nb}
    REP["components"][cid]["hiddenBaseFaces"] = hidden; REP["components"][cid]["moving"] = cid in MOVING
    DATA[cid + "_pivot"] = np.array(mw.translation); base.free(); print("LOD", cid, {k: v["triangles"] for k, v in REP["components"][cid].items() if k.startswith("LOD")}, "hidden", hidden, flush=True)
for cid in IDS: bpy.data.objects.remove(SRC[cid], do_unlink=True)
for c in list(bpy.data.collections):
    if c.name == "GP007_Grey_LOD0" and not c.objects: bpy.data.collections.remove(c)
REP["totals"] = {"LOD%d" % n: sum(REP["components"][c]["LOD%d" % n]["triangles"] for c in IDS) for n in range(3)}
np.savez(os.path.join(OUT, "lods.npz"), **DATA); json.dump(REP, open(os.path.join(OUT, "lod-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "p2_lods.blend"), compress=True)
print("P2_LOD_OK", REP["totals"], flush=True)

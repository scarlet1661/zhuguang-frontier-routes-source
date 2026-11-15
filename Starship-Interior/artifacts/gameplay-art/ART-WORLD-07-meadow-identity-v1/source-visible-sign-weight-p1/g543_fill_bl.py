# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543): Blender (background, via run_bl.ps1) NON-ZERO fill of the instanced glyph contours
# (g543_varfont.py polylines, font units). The variable font draws strokes as separate, overlapping contours, which a plain 2D curve fill gets wrong
# (checked: 6-26 % pixel mismatch). So, per character: contours are grouped (each counter-wise contour joins the smallest opposite-wise contour that
# contains it), every group is filled on its own (no overlaps inside a group) as a thin prism, the prisms are united with the EXACT boolean solver
# (self-intersection on), and only the +Z cap faces are kept, limited-dissolved (coplanar) and re-triangulated: one flat, non-overlapping, conforming
# mesh per line. Characters sit on their hmtx advances, the line is centred, units = em. Output layout = MAIN541 glyphs.json (lines[<tag>][<key>]).
# Usage (after --): <out json> <var json 1> [<var json 2> ...]
import bpy, bmesh, json, sys, math
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, VARS = argv[0], argv[1:]
LINES = {'Title': '三号温室', 'Shortage': '等待泵件', 'Restoring': '配件安装中', 'Recovered': '生产已恢复'}; EXT = 0.01
def area(c): return 0.5 * sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c)))
def inside(p, c):
    x, y = p; w = False
    for i in range(len(c)):
        x1, y1 = c[i]; x2, y2 = c[(i + 1) % len(c)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): w = not w
    return w
def groups(cons):
    A = [area(c) for c in cons]; outer_sign = -1 if sum(1 for a in A if a < 0) >= sum(1 for a in A if a > 0) else 1     # TrueType outers are clockwise (negative, y up)
    outs = [i for i, a in enumerate(A) if a * outer_sign > 0]; G = {i: [i] for i in outs}; orphan = []
    for i, a in enumerate(A):
        if a * outer_sign > 0: continue
        host = [o for o in outs if inside(cons[i][0], cons[o])]
        if host: G[min(host, key=lambda o: abs(A[o]))].append(i)
        else: orphan.append(i)
    return list(G.values()), orphan
out = {'blender': bpy.app.version_string, 'lines': {}, 'sources': {}, 'orphanHoles': 0}
coll = bpy.data.collections.new('ops'); bpy.context.scene.collection.children.link(coll)
for vp in VARS:
    V = json.load(open(vp, encoding='utf-8')); tag = 'wght%d' % int(V['wght']); up = float(V['font']['upem']); out['sources'][tag] = {'json': vp.replace('\\', '/').rsplit('/', 1)[-1], 'wght': V['wght'], 'afterAvar': V['afterAvar']}
    for key, text in LINES.items():
        width = sum(V['glyphs'][ch]['advance'] for ch in text); x0 = -width / 2.0; allv, allt = [], []
        for ch in text:
            cons = [[((x0 + x) / up, y / up) for x, y in c] for c in V['glyphs'][ch]['contours']]; x0 += V['glyphs'][ch]['advance']
            G, orphan = groups(cons); out['orphanHoles'] += len(orphan); objs = []
            for gi, grp in enumerate(G):
                cu = bpy.data.curves.new('g', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = EXT; cu.resolution_u = 1
                for ci in grp:
                    c = cons[ci]; sp = cu.splines.new('POLY'); sp.points.add(len(c) - 1); sp.use_cyclic_u = True
                    for k, (x, y) in enumerate(c): sp.points[k].co = (x, y, 0.0, 1.0)
                ob = bpy.data.objects.new('g', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
                me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); mo = bpy.data.objects.new('m', me); objs.append(mo); bpy.data.objects.remove(ob)
            base = objs[0]; bpy.context.scene.collection.objects.link(base)
            for o in objs[1:]: coll.objects.link(o)
            if len(objs) > 1:
                md = base.modifiers.new('u', 'BOOLEAN'); md.operation = 'UNION'; md.operand_type = 'COLLECTION'; md.collection = coll; md.solver = 'EXACT'; md.use_self = True
            bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(base.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < 0.99 or abs(sum(v.co.z for v in f.verts) / len(f.verts) - EXT) > 1e-5], context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts[:], edges=bm.edges[:], delimit=set())
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); bm.verts.ensure_lookup_table()
            off = len(allv); allv += [[round(v.co.x, 7), round(v.co.y, 7), 0.0] for v in bm.verts]; allt += [[off + v.index for v in f.verts] for f in bm.faces]; bm.free()
            for o in objs: bpy.data.objects.remove(o)
        out['lines'].setdefault(tag, {})[key] = {'text': text, 'verts': allv, 'tris': allt}
print('FILL', {t: {k: len(v['tris']) for k, v in d.items()} for t, d in out['lines'].items()}, 'orphans', out['orphanHoles'])
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)

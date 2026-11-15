# ART-WORLD-07 candidate-visible-sign-p0 (Claude, MAIN541): Blender (background, factory startup, via run_bl.ps1) glyph outline -> filled 2D
# triangles for the four sign lines, in the installed font SourceData/RuntimeWorld/NotoSansSC.ttf. Text size 1 (em units), centred, no extrude /
# bevel (a flat single-sided glyph mesh, like the installed label text_wpart_02322). Writes one JSON with per-line vertices (x right, y up, em
# units), triangles and the curve resolution used, for every resolution in the list. Usage (after --): <ttf> <out json> <resolutions, comma>
import bpy, bmesh, json, sys
argv = sys.argv[sys.argv.index('--') + 1:]; TTF, OUT, RES = argv[0], argv[1], [int(x) for x in argv[2].split(',')]
LINES = {'Title': '三号温室', 'Shortage': '等待泵件', 'Restoring': '配件安装中', 'Recovered': '生产已恢复'}
font = bpy.data.fonts.load(TTF); out = {'font': TTF, 'blender': bpy.app.version_string, 'fontName': font.name, 'lines': {}}
for res in RES:
    for key, text in LINES.items():
        cu = bpy.data.curves.new('t_%s_%d' % (key, res), 'FONT'); cu.body = text; cu.font = font; cu.size = 1.0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        cu.extrude = 0.0; cu.bevel_depth = 0.0; cu.offset = 0.0; cu.fill_mode = 'BOTH'; cu.resolution_u = res
        ob = bpy.data.objects.new(cu.name, cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); bm.verts.ensure_lookup_table()
        V = [[round(v.co.x, 7), round(v.co.y, 7), round(v.co.z, 7)] for v in bm.verts]; T = [[v.index for v in f.verts] for f in bm.faces]
        out['lines'].setdefault(str(res), {})[key] = {'text': text, 'verts': V, 'tris': T}
        bm.free()
print('GLYPHS', {r: {k: len(v['tris']) for k, v in d.items()} for r, d in out['lines'].items()})
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)

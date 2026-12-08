"""Fit the approved low guard to both faces of the maintenance bulkhead."""
import json
from pathlib import Path

import bpy

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence'
source = evidence / 'ServiceGuardPanelFull'
out = evidence / 'ServiceGuardPanelFour'
out.mkdir(exist_ok=True)
design = json.loads((source / 'design.json').read_bytes())
parts = {p['id']: p for p in json.loads((lab / 'SourceData/import-manifest.json').read_bytes())['parts']}
bpy.ops.wm.open_mainfile(filepath=str(source / 'K01_ServiceGuardPanel.blend'))
jamb = bpy.data.objects['Original jamb']
pieces = [obj for obj in bpy.context.scene.objects
          if obj.name.startswith(('Low wall strike plate', 'Flush captive hex'))]
assert len(pieces) == 5
origin_x, origin_y, _ = design['originCm']
start, old_end = design['panelY']
outside = design['wallX']
inside = round(parts['part_01064']['boundsMin'][0], 3)

spans = []
for face, sign, obstruction in [('cargo', 1, None), ('cargo', -1, None),
                                ('service', 1, 'part_00897'), ('service', -1, 'part_00835')]:
    end = old_end
    if obstruction:
        edge = 'boundsMin' if sign == 1 else 'boundsMax'
        end = round(abs(parts[obstruction][edge][1]), 3) - .25
    spans.append(dict(face=face, side=sign, yCm=[sign*start, sign*end], wallX=outside if face=='cargo' else inside))
    if face == 'cargo' and sign == 1:
        continue
    for original in pieces:
        # Transform only the added sheet and its original four fixings.
        mesh = original.data.copy()
        obj = bpy.data.objects.new(f'{face}_{sign}_{original.name}', mesh)
        bpy.context.collection.objects.link(obj)
        for v in mesh.vertices:
            y = origin_y - 100*v.co.y
            if y > (start + old_end)/2:
                y += end - old_end
            v.co.y = (origin_y - sign*y)/100
            if face == 'service':
                x = origin_x + 100*v.co.x
                v.co.x = (inside - (x-outside) - origin_x)/100
        if (face == 'service') != (sign == -1):
            mesh.flip_normals()
        mesh.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_ServiceGuardPanel.blend'))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=jamb
bpy.ops.object.join()
jamb.name='batch_005_part_01067'
jamb.data.calc_loop_triangles()
total=len(jamb.data.loop_triangles)
assert total == design['triangles'] + 3*design['addedPanelTriangles']
bpy.ops.export_scene.fbx(filepath=str(out/(jamb.name+'.fbx')), use_selection=True,object_types={'MESH'},
    axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
    mesh_smooth_type='OFF',bake_anim=False)
design.update(triangles=total, panelSpans=spans)
(out/'design.json').write_text(json.dumps(design,indent=2))

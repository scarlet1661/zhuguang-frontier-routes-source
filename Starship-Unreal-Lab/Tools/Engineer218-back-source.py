"""Read-only source corroboration of the two measured back vertices; no render/export/save."""
from pathlib import Path
import bpy, json, numpy as np
LAB = Path(__file__).resolve().parents[1]
OUT = LAB / 'Automation/Evidence/EngineerCharacterR3-20261028'
SOURCE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3/source/Engineer_source.blend'
assert Path(bpy.data.filepath).resolve() == SOURCE.resolve()
assert not (OUT / 'back-source.json').exists()
probe = json.loads((OUT / 'back-probe.json').read_text(encoding='utf-8'))
arm = bpy.data.objects['Armature']; arm.animation_data_create()
action = bpy.data.actions['engineer_idle']; arm.animation_data.action = action
if action.slots: arm.animation_data.action_slot = action.slots[0]
bpy.context.scene.frame_set(27)
cm = bpy.context.scene.unit_settings.scale_length * 100
rows = []
for row in probe['measurements']:
    obj = bpy.data.objects['SK_Engineer_LOD' + str(row['lod'])]
    obj.hide_set(False); obj.hide_viewport = False
    bind = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * cm * [1,-1,1]
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); mesh = ev.to_mesh()
    pose = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices]) * cm * [1,-1,1]
    points = []
    for v in row['vertices']:
        i = int(np.linalg.norm(bind-np.array(v['bind']), axis=1).argmin())
        points.append(dict(sourceVertex=i, bindCm=bind[i].tolist(), poseCm=pose[i].tolist(),
                           bindMatchErrorCm=float(np.linalg.norm(bind[i]-v['bind'])),
                           nativePoseErrorCm=float(np.linalg.norm(pose[i]-v['pose']))))
    stretch = np.linalg.norm(np.array(points[0]['poseCm'])-points[1]['poseCm']) / row['edgeBeforeCm']
    rows.append(dict(lod=row['lod'], edgeStretch=float(stretch), points=points))
    ev.to_mesh_clear()
result = dict(task='MAIN218', sourceReadOnly=True, gpu=False, frame=27,
              method='Original Blender depsgraph frame 27; source Y reflected into UE convention', measurements=rows)
(OUT / 'back-source.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
assert all(p['bindMatchErrorCm'] < .001 and p['nativePoseErrorCm'] < .01 for r in rows for p in r['points']), rows
print('SOURCE_BACK_DEFORMATION_REPRODUCED', flush=True)

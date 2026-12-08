"""Export all objects of the explicitly repaired existing modules, using their authoritative source map."""
from pathlib import Path
import json
import os
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import export_cabin

manifest=json.loads(Path(os.environ['K01_REPAIR_MANIFEST']).read_bytes())
baseline=json.loads(Path(os.environ['K01_REPAIR_BASEMAP']).read_bytes())
modules={row['module'] for row in manifest['changes']}
selected={row['object']:row['module'] for row in baseline['objects'] if row['module'] in modules}
for row in manifest['changes']:
    name,group,action=row['object'],row['module'],row['action']
    if action=='add':
        if name in selected: raise ValueError('New repair object already exists: '+name)
        selected[name]=group
    elif action=='remove':
        if selected.pop(name)!=group: raise ValueError('Wrong module in repair manifest: '+name)
        removed=bpy.context.scene.objects.get(name)
        if removed and removed.type in export_cabin.GEOMETRY and not removed.hide_render and removed.visible_camera:
            raise ValueError('A part marked removed is still visible in the editable source: '+name)
    elif action!='edit' or selected.get(name)!=group:
        raise ValueError('Wrong action or original module: '+name)
for name in selected:
    obj=bpy.context.scene.objects.get(name)
    if not obj or obj.type not in export_cabin.GEOMETRY or obj.hide_render or not obj.visible_camera:
        raise ValueError('Approved source object is absent or hidden: '+name)
os.environ['K01_DETAIL_EXPORT']='1'
export_cabin.classification=lambda obj:selected.get(obj.name)
export_cabin.main()

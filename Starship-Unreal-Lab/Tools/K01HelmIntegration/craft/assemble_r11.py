"""Append approved cockpit fittings to a frozen source and verify all inherited meshes."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

import bpy
import numpy as np

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
evidence=folder.parents[2]/'Automation/Evidence/K01HelmIntegration'
source=Path(bpy.data.filepath)
scripts=sys.argv[sys.argv.index('--')+1:]
increment={
    'r10':('r11',{'R11 | Wall stowage retention','R11 | Overhead lamp troughs and cabinet returns'}),
    'r11':('r12',{'R12 | Starboard gasper well'}),
    'r12':('r13',{'R13 | Console-to-wall shoulder closures','R13 | Cabin finish interfaces'}),
}
old_revision=source.stem.split('-')[-1]
revision,groups=increment[old_revision]
expected=evidence/f'fit/K01-flightdeck-craft-{old_revision}.blend'
if source.resolve()!=expected or len(scripts)!=len(groups):
    raise ValueError('Open the previous full cockpit source and pass each new component script')


def digest(file):
    with file.open('rb') as reader:
        return hashlib.file_digest(reader,'sha256').hexdigest()


def shape(obj):
    mesh=obj.data
    h=hashlib.sha256(np.asarray(obj.matrix_world,dtype=np.float64).tobytes())
    for elements,field,size,kind in ((mesh.vertices,'co',3,'f'),(mesh.loops,'vertex_index',1,'i'),
                                     (mesh.polygons,'material_index',1,'i')):
        raw=np.empty(len(elements)*size,dtype=kind)
        elements.foreach_get(field,raw)
        h.update(raw.tobytes())
    return h.hexdigest(),tuple(m.name if m else None for m in mesh.materials)


base=digest(source)
if base!=json.loads((evidence/f'craft-{old_revision}/assembly.json').read_bytes())['sha256']:
    raise ValueError('Baseline editable source has changed')
old={obj.name:shape(obj) for obj in bpy.data.objects if obj.type=='MESH'}
supported={'MESH','CURVE','FONT','SURFACE'}
old_geometry={obj.name for obj in bpy.data.objects if obj.type in supported}
old_finishes={m.name for m in bpy.data.materials}
retired=set()
visibility={o.name:(o.hide_render,o.hide_get()) for o in bpy.data.objects if o.type in supported}
for rel in scripts:
    script=Path(rel).resolve(strict=True)
    if script.parent!=folder:raise ValueError('Expected a cockpit source component')
    spec=importlib.util.spec_from_file_location(script.stem,script)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build()
    retired.update(getattr(module,'RETIRED',()))
expected_retire={f'part_{i:05}' for i in (1172,1173,1174,1175,2283,2284,2285,2286)} if revision=='r13' else set()
if retired!=expected_retire:
    raise ValueError('Unexpected retired hull actors: '+str(retired))
for name,prior_visibility in visibility.items():
    ob=bpy.data.objects[name]
    expected_visibility=(True,True) if name in retired else prior_visibility
    if (ob.hide_render,ob.hide_get())!=expected_visibility:
        raise ValueError('Unexpected changed source visibility: '+name)
if groups!={c.name for c in bpy.data.collections if c.name.startswith(revision.upper()+' |')}:
    raise ValueError('Missing or unexpected new cockpit assembly')
new_parts={obj.name for name in groups for obj in bpy.data.collections[name].all_objects if obj.type in supported}
for name,original in old.items():
    if name not in bpy.data.objects or shape(bpy.data.objects[name])!=original:
        raise ValueError('An inherited mesh or transform was changed: '+name)
if {o.name for o in bpy.data.objects if o.type in supported}!=old_geometry|new_parts or new_parts&old_geometry or {m.name for m in bpy.data.materials}!=old_finishes:
    raise ValueError('An untracked mesh, old editable component or new surface was introduced')
dst=evidence/f'fit/K01-flightdeck-craft-{revision}.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
receipt=dict(source=str(dst),sha256=digest(dst),baseSource=str(source),baseSourceSHA256=base,
             collections=sorted(groups),objects=sorted(new_parts),retire=sorted(retired),existingMeshChecks=len(old))
out=evidence/f'craft-{revision}/assembly.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('Verified unchanged original meshes:',len(old),'new components:',len(new_parts))

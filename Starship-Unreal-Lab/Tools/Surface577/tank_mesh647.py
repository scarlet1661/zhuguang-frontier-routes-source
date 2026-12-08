"""Write and read back the fitted display mesh in the isolated UE commandlet."""
import json
import os
from pathlib import Path

import unreal as u

out=Path(os.environ['WF_TANK647'])
host=out.parents[2]/'Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==host and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
spec=json.loads((out/'geometry.json').read_bytes())
path=spec['asset'];lib=u.EditorAssetLibrary
assert not lib.does_asset_exist(path)
source=[u.Vector(*(100*val for val in p)) for p in spec['points']]
v=[];n=[];uv=[];ix=[]
for a,b,c in spec['faces']:
    p,q,r=source[a],source[c],source[b]
    perpendicular=(r-p).cross(q-p)
    normal=perpendicular/perpendicular.length()
    drop=max('xyz',key=lambda k:abs(getattr(normal,k)))
    axes=[k for k in 'xyz' if k!=drop]
    start=len(v)
    for pt in (p,q,r):
        v.append(pt);n.append(normal);uv.append(u.Vector2D(*[getattr(pt,k)/200 for k in axes]))
    ix.append(u.IntVector(start,start+1,start+2))
buf=u.GeometryScriptSimpleMeshBuffers()
buf.vertices,buf.normals,buf.uv0,buf.triangles=v,n,uv,ix
dyn=u.DynamicMesh()
u.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn,buf)
enable,=[k for k in dir(u.GeometryScript_Materials) if k.replace('_','').lower()=='enablematerialids']
getattr(u.GeometryScript_Materials,enable)(dyn)
for i,slot in enumerate(spec['slots']):
    _,ok=u.GeometryScript_Materials.set_triangle_material_id(dyn,i,slot,True);assert ok
lib.make_directory(path.rsplit('/',1)[0])
mesh=lib.duplicate_asset('/Game/World428/RockStation613/SM_W14_MotherRock',path)
opts=u.GeometryScriptCopyMeshToAssetOptions();opts.enable_recompute_tangents=True
_,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opts,u.GeometryScriptMeshWriteLOD())
assert result==u.GeometryScriptOutcomePins.SUCCESS
slots=[];points=[];counts=[]
edit=u.get_default_object(u.StaticMeshEditorSubsystem)
for name,material in zip(('Bearing','Leg'),spec['materials']):
    s=u.StaticMaterial();s.material_slot_name=name;s.material_interface=u.load_asset(material);assert s.material_interface
    slots.append(s)
mesh.set_editor_property('static_materials',slots)
mesh.set_editor_property('allow_cpu_access',True)
edit.remove_collisions(mesh)
mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
for i,m in enumerate(spec['materials']):
    edit.enable_section_collision(mesh,False,0,i)
    vs,ind,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
    counts.append(len(ind)//3);points.extend(vs)
    assert counts[-1]==spec['slots'].count(i) and mesh.get_material(i)==u.load_asset(m)
assert not any(edit.is_section_collision_enabled(mesh,0,i) for i in range(2)) and edit.get_simple_collision_count(mesh)==0
assert lib.save_loaded_asset(mesh,False)
bounds=[[fn(getattr(p,k) for p in points) for k in 'xyz'] for fn in (min,max)]
(out/'asset.json').write_text(json.dumps(dict(asset=path,counts=counts,bounds=bounds,collision=False)),encoding='utf8')
